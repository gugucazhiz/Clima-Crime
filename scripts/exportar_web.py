"""Exporta web/data.json para a página (estimador + gráficos).

Modelo do estimador (um por base): Poisson
    y ~ C(ano) + C(mês) + covid + carnaval + temp_media, offset log(dias do mês)
treinado em todos os meses disponíveis (2020 até o último mês publicado).
Exporta coeficientes, matriz de covariância HAC (para o IC da média) e o alpha
de uma binomial negativa com a mesma fórmula (para a faixa provável de contagens).
"""
import json
import os
import sys
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

warnings.filterwarnings("ignore")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "saida")
WEB = os.path.join(RAIZ, "web")
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
from juntar_bases import CARNAVAL  # noqa: E402

YS = ["sinesp_cvli", "sim_agressoes"]


def r(x, n=4):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)


def modelo(df, y):
    d = df.dropna(subset=[y, "temp_media"]).copy()
    d["ano"] = d["mes"].str[:4]
    d["m"] = d["mes"].str[5:7]
    d["log_dias"] = np.log(pd.PeriodIndex(d["mes"], freq="M").days_in_month)
    f = f"{y} ~ C(ano) + C(m) + covid + carnaval + temp_media"
    m = smf.glm(f, d, family=sm.families.Poisson(), offset=d["log_dias"]).fit(
        cov_type="HAC", cov_kwds={"maxlags": 3})
    nb = smf.negativebinomial(f, d, offset=d["log_dias"]).fit(disp=0, maxiter=300)
    b, se = m.params["temp_media"], m.bse["temp_media"]
    return dict(
        nomes=list(m.params.index), coef=[r(v, 6) for v in m.params],
        cov=[[r(v, 9) for v in row] for row in m.cov_params().values],
        alpha=r(nb.params["alpha"], 4), n=int(m.nobs),
        inicio=d["mes"].min(), fim=d["mes"].max(),
        anos=sorted(d["ano"].unique().tolist()),
        rr_temp=r(np.exp(b)), ic=[r(np.exp(b - 1.96 * se)), r(np.exp(b + 1.96 * se))],
        p=r(m.pvalues["temp_media"], 5))


def main():
    os.makedirs(WEB, exist_ok=True)
    df = pd.read_csv(os.path.join(SAIDA, "natal_mensal.csv"), dtype={"mes": str})
    df = df[df["mes"] <= max(df.dropna(subset=["temp_media"])["mes"])]

    serie = [dict(mes=x.mes, sinesp=r(x.sinesp_cvli, 0), sim=r(x.sim_agressoes, 0),
                  temp=r(x.temp_media, 2), chuva=r(x.chuva_mm, 1))
             for x in df.itertuples()]

    c = df.dropna(subset=["temp_media"]).assign(m=lambda t: t["mes"].str[5:7])
    clima = {m: dict(media=r(g["temp_media"].mean(), 2), min=r(g["temp_media"].min(), 2),
                     max=r(g["temp_media"].max(), 2))
             for m, g in c.groupby("m")}

    t = pd.read_csv(os.path.join(SAIDA, "resultado_poisson.csv"))
    t = t[(t["modelo"] == "poisson") & t["tipo"].isin(["principal", "defasagem"])]
    t = t[~((t["tipo"] == "defasagem") & ~t["variavel"].str.endswith("_lag1"))]
    k = np.log(t["rr_por_dp_anomalia"]) / np.log(t["rr"])
    efeitos = [dict(base=x.desfecho, var=x.variavel, unidade=x.unidade, rr=r(x.rr),
                    lo=r(x.ic95_inf), hi=r(x.ic95_sup), p=r(x.p, 5),
                    p_bonf=r(x.p_bonferroni, 5), rr_dp=r(x.rr_por_dp_anomalia),
                    lo_dp=r(x.ic95_inf ** kk), hi_dp=r(x.ic95_sup ** kk),
                    dp=r(x.dp_anomalia, 3))
               for x, kk in zip(t.itertuples(), k)]

    pm = pd.read_csv(os.path.join(SAIDA, "resultado_previsao_mensal.csv"), dtype={"mes": str})
    prev = [dict(base=x.desfecho, janela=x.janela, mes=x.mes, obs=r(x.observado, 0),
                 sem=r(x.prev_sem_clima, 2), com=r(x.prev_com_clima, 2)) for x in pm.itertuples()]
    pr = pd.read_csv(os.path.join(SAIDA, "resultado_previsao.csv"))
    prev_res = [dict(base=x.desfecho, janela=x.janela, meses=int(x.meses),
                     sem=r(x.mae_sem_clima, 3), com=r(x.mae_com_clima, 3),
                     ganho=r(x.ganho_pct, 2)) for x in pr.itertuples()]
    v = pd.read_csv(os.path.join(SAIDA, "validacao_anual.csv"), dtype={"ano": str})
    valid = [dict(ano=x.ano, sinesp=int(x.sinesp_cvli), sim=int(x.sim_agressoes),
                  razao=r(x.razao_sim_sinesp, 3)) for x in v.itertuples()]

    diario = None
    if os.path.exists(os.path.join(SAIDA, "resultado_diario.csv")):
        rd = pd.read_csv(os.path.join(SAIDA, "resultado_diario.csv"))
        dd = pd.read_csv(os.path.join(SAIDA, "natal_diario.csv"))
        res = (dd["tmax"] - dd.groupby("estrato")["tmax"].transform("mean")).std()
        diario = dict(
            efeitos=[dict(nome=x.exposicao, var=x.variavel, unidade=x.unidade, desfecho=x.desfecho,
                          rr=r(x.rr), lo=r(x.ic95_inf), hi=r(x.ic95_sup), p=r(x.p, 4))
                     for x in rd.itertuples()],
            hora=pd.read_csv(os.path.join(SAIDA, "diario_hora.csv"))["obitos"].astype(int).tolist(),
            semana=pd.read_csv(os.path.join(SAIDA, "diario_dia_semana.csv"))["obitos"].astype(int).tolist(),
            dias=len(dd), inicio=dd["data"].min(), fim=dd["data"].max(),
            todos=int(dd["todos"].sum()), no_local=int(dd["no_local"].sum()),
            noite=int(dd["noite_no_local"].sum()), dp_tmax_estrato=r(res, 2))
    def tabela(nome, cols):
        f = os.path.join(SAIDA, nome)
        if not os.path.exists(f):
            return None
        t = pd.read_csv(f, dtype={"cod": str})
        t = t[[c for c in cols if c in t.columns]]
        return json.loads(t.round(4).to_json(orient="records", force_ascii=False))

    efc = ["analise", "periodo", "grupo", "desfecho", "variavel", "unidade", "rr", "ic95_inf", "ic95_sup", "p", "obitos", "municipios"]
    rn = dict(efeitos=tabela("resultado_rn_municipios.csv", efc),
              municipios=tabela("rn_municipios_resumo.csv", ["cod", "nome", "pop_media", "obitos", "taxa_100mil_ano",
                                                             "clima", "tamanho", "tmax_media", "altitude"]))
    extra = dict(diario_periodos=tabela("resultado_diario_periodos.csv", efc),
                 diario_tipos=tabela("resultado_diario_tipos.csv", efc), rn=rn)
    out = dict(**extra, diario=diario, serie=serie, clima=clima, carnaval=sorted(CARNAVAL),
               modelos={y: modelo(df, y) for y in YS}, efeitos=efeitos,
               previsao=prev, previsao_resumo=prev_res, validacao=valid)
    with open(os.path.join(WEB, "data.json"), "w", encoding="utf-8") as fo:
        json.dump(out, fo, ensure_ascii=False, separators=(",", ":"))
    for y in YS:
        mo = out["modelos"][y]
        print(f"{y}: n={mo['n']} {mo['inicio']}..{mo['fim']} RR/°C={mo['rr_temp']} "
              f"IC={mo['ic']} p={mo['p']} alpha={mo['alpha']}")
    print(f"web/data.json: {os.path.getsize(os.path.join(WEB, 'data.json')) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
