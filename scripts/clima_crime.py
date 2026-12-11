"""Clima x mortes violentas em Natal: análise para uma ou mais colunas de desfecho.

Uso: python clima_crime.py saida/natal_mensal.csv sinesp_cvli [sim_agressoes ...]

Para cada desfecho (amostra de estimação: 2020-01 a FIM_TREINO):
  1. Spearman bruto e sem tendência/sazonalidade (resíduos de mês + tendência linear).
  2. Poisson com efeito fixo de ano e de mês, offset log(dias do mês) e controles
     de Covid (mar/2020-dez/2021) e Carnaval. Erros HAC (Newey-West, 3 lags),
     porque os resíduos mensais têm autocorrelação leve.
     Especificações: uma variável climática por modelo (principais, com p de
     Bonferroni), chuva + temperatura juntas, e cada variável com defasagem de
     1 mês. Sensibilidade: binomial negativa.
     Efeitos em unidades físicas (ver UNIDADE) e também por +1 DP da anomalia,
     isto é, da variação que sobra depois dos efeitos fixos de ano e mês, que é
     a variação que identifica o coeficiente.
  3. Previsão: treina em 2020-2024 e estima 2025 (12 meses); depois treina em
     2020-2025 e estima os meses de 2026. Com e sem clima. Usa o clima observado
     no próprio mês, então é uma estimativa contemporânea (nowcast), não uma
     previsão antecipada. Como efeito fixo de ano não extrapola, usa tendência
     linear no lugar dele.
"""
import sys
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

warnings.filterwarnings("ignore")

CLIMA = ["chuva_mm", "temp_media", "dias_chuva_forte"]
# Escala de cada variável no modelo: o RR reportado é por este incremento.
UNIDADE = {"chuva_mm": (100.0, "+100 mm"), "temp_media": (1.0, "+1 °C"),
           "dias_chuva_forte": (1.0, "+1 dia")}
FIM_TREINO = "2025-12"
HAC = dict(cov_type="HAC", cov_kwds={"maxlags": 3})


def preparar(df, y):
    d = df.sort_values("mes").copy()
    for c in CLIMA:
        d[c + "_u"] = d[c] / UNIDADE[c][0]
        d[c + "_u_lag1"] = d[c + "_u"].shift(1)
    d = d.dropna(subset=[y] + CLIMA).copy()
    d["ano"] = d["mes"].str[:4]
    d["m"] = d["mes"].str[5:7]
    p = pd.PeriodIndex(d["mes"], freq="M")
    d["t"] = (p.year - 2020) + (p.month - 1) / 12.0
    d["log_dias"] = np.log(p.days_in_month)
    return d


def sd_anomalia(d, col):
    """DP de col depois de retirar efeitos fixos de ano e de mês."""
    X = pd.get_dummies(d[["ano", "m"]], drop_first=True, dtype=float)
    X = sm.add_constant(X)
    return sm.OLS(d[col].values, X.values).fit().resid.std(ddof=1)


def spearman(d, y):
    out = []

    # Resíduos de mês (FE) + tendência linear, em log(y+1) para o desfecho.
    def resid(col, log=False):
        v = np.log1p(d[col]) if log else d[col]
        X = pd.get_dummies(d["m"], drop_first=True, dtype=float)
        X["t"] = d["t"].values
        X = sm.add_constant(X)
        return sm.OLS(v.values, X.values).fit().resid

    ry = resid(y, log=True)
    for c in CLIMA:
        rho, p = stats.spearmanr(d[y], d[c])
        rho2, p2 = stats.spearmanr(ry, resid(c))
        out.append(dict(desfecho=y, clima=c, rho_bruto=rho, p_bruto=p,
                        rho_sem_saz=rho2, p_sem_saz=p2, n=len(d)))
    return pd.DataFrame(out)


def especificacoes():
    specs = [("principal", [c + "_u"]) for c in CLIMA]
    specs.append(("conjunto", [c + "_u" for c in CLIMA[:2]]))
    specs += [("defasagem", [c + "_u", c + "_u_lag1"]) for c in CLIMA]
    return specs


def poisson_fe(d, y):
    base = f"{y} ~ C(ano) + C(m) + covid + carnaval"
    out = []
    for tipo, vars_ in especificacoes():
        dd = d.dropna(subset=vars_)
        f = base + " + " + " + ".join(vars_)
        for nome in ["poisson", "negbin"]:
            if nome == "negbin":
                # estima alpha por ML e reajusta como GLM
                nb = smf.negativebinomial(f, dd, offset=dd["log_dias"]).fit(disp=0, maxiter=200)
                fam = sm.families.NegativeBinomial(alpha=nb.params["alpha"])
            else:
                fam = sm.families.Poisson()
            m = smf.glm(f, dd, family=fam, offset=dd["log_dias"]).fit(**HAC)
            disp = m.pearson_chi2 / m.df_resid
            for v in vars_:
                c = v.replace("_u_lag1", "").replace("_u", "")
                b, se = m.params[v], m.bse[v]
                # converte o coeficiente (por unidade) para "por +1 DP da anomalia"
                k = sd_anomalia(dd, v)
                out.append(dict(desfecho=y, modelo=nome, tipo=tipo,
                                especificacao="+".join(vars_), variavel=v.replace("_u", ""),
                                unidade=UNIDADE[c][1],
                                rr=np.exp(b), ic95_inf=np.exp(b - 1.96 * se),
                                ic95_sup=np.exp(b + 1.96 * se), p=m.pvalues[v],
                                dp_anomalia=k * UNIDADE[c][0], rr_por_dp_anomalia=np.exp(b * k),
                                dispersao=disp, n=int(m.nobs)))
    return pd.DataFrame(out)


def prever(dtreino, dteste, y, com_clima):
    f = f"{y} ~ t + C(m) + covid + carnaval"
    if com_clima:
        f += " + " + " + ".join(c + "_u" for c in CLIMA[:2])
    m = smf.glm(f, dtreino, family=sm.families.Poisson(), offset=dtreino["log_dias"]).fit()
    return m.predict(dteste, offset=dteste["log_dias"])


def avaliar_previsao(d_all, y):
    out, linhas = [], []
    janelas = [("2025 (treino 2020-24)", d_all["mes"] <= "2024-12",
                (d_all["mes"] >= "2025-01") & (d_all["mes"] <= FIM_TREINO)),
               ("2026 fora da amostra", d_all["mes"] <= FIM_TREINO, d_all["mes"] > FIM_TREINO)]
    for nome, mtr, mte in janelas:
        tr, te = d_all[mtr].copy(), d_all[mte].copy()
        if te.empty:
            continue
        p0 = prever(tr, te, y, False)
        p1 = prever(tr, te, y, True)
        mae0 = np.mean(np.abs(te[y] - p0))
        mae1 = np.mean(np.abs(te[y] - p1))
        out.append(dict(desfecho=y, janela=nome, meses=len(te),
                        mae_sem_clima=mae0, mae_com_clima=mae1,
                        ganho_pct=100 * (mae0 - mae1) / mae0))
        linhas.append(pd.DataFrame(dict(desfecho=y, janela=nome, mes=te["mes"],
                                        observado=te[y], prev_sem_clima=p0,
                                        prev_com_clima=p1)))
    return pd.DataFrame(out), pd.concat(linhas) if linhas else pd.DataFrame()


def bonferroni(t):
    """p ajustado para os testes principais: 3 variáveis x n desfechos, por modelo."""
    t["p_bonferroni"] = np.nan
    for nome in t["modelo"].unique():
        sel = (t["tipo"] == "principal") & (t["modelo"] == nome)
        t.loc[sel, "p_bonferroni"] = np.minimum(1.0, t.loc[sel, "p"] * sel.sum())
    return t


def main():
    arq, ys = sys.argv[1], sys.argv[2:]
    df = pd.read_csv(arq, dtype={"mes": str})
    res_s, res_p, res_f, res_fl = [], [], [], []
    for y in ys:
        d_all = preparar(df, y)
        d = d_all[d_all["mes"] <= FIM_TREINO].copy()
        res_s.append(spearman(d, y))
        res_p.append(poisson_fe(d, y))
        f, fl = avaliar_previsao(d_all, y)
        res_f.append(f)
        res_fl.append(fl)
    base = arq.rsplit("/", 1)[0]
    pd.set_option("display.width", 250)
    pd.set_option("display.float_format", "{:.3f}".format)
    for nome, lst in [("spearman", res_s), ("poisson", res_p),
                      ("previsao", res_f), ("previsao_mensal", res_fl)]:
        t = pd.concat(lst, ignore_index=True)
        if nome == "poisson":
            t = bonferroni(t)
        t.to_csv(f"{base}/resultado_{nome}.csv", index=False)
        if nome == "poisson":
            t = t[t["modelo"] == "poisson"].drop(columns=["modelo", "especificacao"])
            print("\n=== poisson (negbin em resultado_poisson.csv) ===")
        elif nome != "previsao_mensal":
            print(f"\n=== {nome} ===")
        if nome != "previsao_mensal":
            print(t.to_string(index=False))


if __name__ == "__main__":
    main()
