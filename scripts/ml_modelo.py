"""Modelos de machine learning para o simulador da página web.

Pré-requisito: rodar antes scripts/rn_municipios.py (óbitos, clima e população
dos municípios do RN em saida/rn_*.csv).

Dois tipos de modelo, ambos HistGradientBoosting (scikit-learn):
  1. Contagem: óbitos por agressão por município e dia (perda de Poisson).
  2. Perfil: para cada óbito, a probabilidade do meio (arma de fogo, arma
     branca, outros), do local, da faixa de horário, do sexo e da idade da
     vítima (classificação multiclasse).

Restrição de interações: o clima (anomalia de temperatura, chuva, lua) entra
sem interagir com a cidade e o calendário. Assim log(previsão) é uma soma de
funções de cada grupo de variáveis, e o modelo pode ser exportado exatamente
como tabelas e curvas que a página soma no navegador. A restrição segue o
resultado de rn_municipios.py: o efeito do calor não muda com o tamanho nem
com o clima médio da cidade.

Validação: treino 2010-2022, teste 2023-2025, comparando com e sem clima.
O modelo final, exportado para web/modelo.json, é treinado em 2010-2025.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import log_loss, mean_poisson_deviance

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim_diario import feriados, iluminacao_lua  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "saida")
WEB = os.path.join(RAIZ, "web")
ANO_REF = 2025
CORTE = "2022-12-31"
CLIMA = ["anom", "chuva_mm", "lua"]
# a umidade foi testada (ver validar): fora da amostra ela não melhora a previsão, porque no RN o dia
# seco é o dia quente e sem chuva. Fica fora do modelo exportado e entra só no modo El Niño, como clima.
GRADE = {"anom": np.round(np.arange(-6, 6.01, 0.25), 2), "chuva_mm": np.arange(0, 81, 2.0),
         "umid": np.round(np.arange(-30, 30.01, 2.5), 2), "lua": np.round(np.arange(0, 1.01, 0.1), 2)}

# El Niño: temporadas fortes dentro dos dados (ONI de pico ~2,6 em 2015-16 e ~2,0 em 2023-24)
# e a temporada que o simulador projeta (dez/2026 a mar/2027)
EL_NINO = {"2015-16": ("2015-12-01", "2016-03-31", "El Niño muito forte"),
           "2023-24": ("2023-12-01", "2024-03-31", "El Niño forte")}
TEMPORADA = ("2026-12-01", "2027-03-31")
MESES_T = [12, 1, 2, 3]
GRADE_T = np.round(np.arange(0, 4.01, 0.5), 2)        # °C acima do normal
GRADE_C = np.round(np.arange(0, 1.51, 0.1), 2)        # chuva x fator

CLASSES = {
    "meio": ("Meio", ["Arma de fogo", "Arma branca", "Outros meios"]),
    "local": ("Local do óbito", ["Via pública", "Domicílio", "Hospital", "Outro local"]),
    "horario": ("Horário", ["Madrugada (0h–5h)", "Manhã (6h–11h)", "Tarde (12h–17h)", "Noite (18h–23h)"]),
    "sexo": ("Sexo da vítima", ["Homem", "Mulher"]),
    "idade": ("Idade da vítima", ["Até 17 anos", "18 a 29", "30 a 44", "45 ou mais"]),
}


def rotular(o):
    c = o["CAUSABAS"].str[:3]
    o["meio"] = np.select([c.between("X93", "X95"), c == "X99"], [0, 1], 2)
    o["local"] = np.select([o["LOCOCOR"] == "4", o["LOCOCOR"] == "3", o["LOCOCOR"].isin(["1", "2"])], [0, 1, 2], 3)
    h = pd.to_numeric(o["hora"], errors="coerce")
    o["horario"] = np.where(h.isna(), np.nan, h // 6)
    o["sexo"] = np.select([o["SEXO"] == "1", o["SEXO"] == "2"], [0, 1], -1).astype(float)
    o.loc[o["sexo"] < 0, "sexo"] = np.nan
    i = pd.to_numeric(o["idade"], errors="coerce")
    o["idade_f"] = pd.cut(i, [-1, 17, 29, 44, 200], labels=False)
    return o


def base():
    m = pd.read_csv(os.path.join(SAIDA, "rn_municipios_resumo.csv"), dtype={"cod": str})
    c = pd.read_csv(os.path.join(SAIDA, "rn_clima_diario.csv"), dtype={"cod": str}).dropna(subset=["tmax"])
    o = pd.read_csv(os.path.join(SAIDA, "rn_agressoes.csv"), dtype=str, keep_default_na=False)
    cods = sorted(m["cod"])
    idx = {k: i for i, k in enumerate(cods)}
    dt = pd.to_datetime(c["data"])
    c["mes"] = dt.dt.month
    c["ano"] = dt.dt.year
    c["dow"] = dt.dt.day_of_week
    normal = c.groupby(["cod", "mes"])["tmax"].mean().rename("normal")
    c = c.join(normal, on=["cod", "mes"])
    c["anom"] = c["tmax"] - c["normal"]
    # umidade relativa (NASA POWER, RH2M): entra como desvio do normal da cidade no mês
    u = pd.read_csv(os.path.join(SAIDA, "rn_umidade_diario.csv"), dtype={"cod": str})
    c = c.merge(u, on=["cod", "data"], how="left")
    c["umid_normal"] = c.groupby(["cod", "mes"])["umidade"].transform("mean")
    c["umid"] = (c["umidade"] - c["umid_normal"]).fillna(0.0)
    datas = c["data"].unique()
    c["lua"] = c["data"].map(dict(zip(datas, iluminacao_lua(datas))))
    c["feriado"] = c["data"].isin(feriados()).astype(int)
    c["cidade"] = c["cod"].map(idx)
    y = o.groupby(["cod", "data"]).size().rename("obitos")
    c = c.join(y, on=["cod", "data"]).fillna({"obitos": 0})
    o = rotular(o).merge(c.drop(columns="obitos"), on=["cod", "data"], how="inner")
    return m, c, o, cods, normal


def hgb_contagem(feats, grupos, **kw):
    cst = [[feats.index(f) for f in g] for g in grupos if all(f in feats for f in g)]
    # restrição monotônica: o calor só pode aumentar e a chuva só pode reduzir a contagem
    # (direções do case-crossover; com ela o desvio fora da amostra também melhora)
    mono = [1 if f == "anom" else -1 if f == "chuva_mm" else 0 for f in feats]
    return HistGradientBoostingRegressor(monotonic_cst=mono, loss="poisson", max_iter=400, learning_rate=0.05, max_leaf_nodes=15,
                                         min_samples_leaf=200, l2_regularization=1.0,
                                         categorical_features=[feats.index("cidade")],
                                         interaction_cst=cst, random_state=0, **kw)


def hgb_classe(feats):
    cst = [[i] for i in range(len(feats))]   # totalmente aditivo: uma curva por variável
    return HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_leaf_nodes=8,
                                          min_samples_leaf=150, l2_regularization=1.0,
                                          categorical_features=[feats.index("cidade")],
                                          interaction_cst=cst, random_state=0)


F_CONT = ["cidade", "mes", "ano", "dow", "feriado"] + CLIMA
G_CONT = [["cidade", "mes", "ano"], ["dow"], ["feriado"]] + [[f] for f in CLIMA]
F_CLAS = ["cidade", "mes", "dow", "feriado"] + CLIMA


def validar(c, o):
    tr, te = c[c["data"] <= CORTE], c[c["data"] > CORTE]
    out = {}
    pred = {}
    for nome, feats in (("com_clima", F_CONT), ("com_umidade", F_CONT + ["umid"]),
                        ("sem_clima", [f for f in F_CONT if f not in CLIMA])):
        mdl = hgb_contagem(feats, G_CONT + [["umid"]]).fit(tr[feats], tr["obitos"])
        pred[nome] = mdl.predict(te[feats])
    # referência ingênua: média diária da cidade nos 3 últimos anos do treino
    ref = tr[tr["data"] > "2019-12-31"].groupby("cod")["obitos"].mean()
    pred["media_cidade"] = te["cod"].map(ref).fillna(tr["obitos"].mean()).clip(lower=1e-6).values
    for k, p in pred.items():
        mm = te.assign(p=p).groupby(["cod", te["data"].str[:7]])[["obitos", "p"]].sum()
        out[k] = dict(desvio_poisson=round(float(mean_poisson_deviance(te["obitos"], np.clip(p, 1e-6, None))), 5),
                      ema_mensal_cidade=round(float((mm["obitos"] - mm["p"]).abs().mean()), 3),
                      corr_mensal=round(float(np.corrcoef(mm["obitos"], mm["p"])[0, 1]), 3))
    out["ganho_clima_pct"] = round(100 * (1 - out["com_clima"]["desvio_poisson"] / out["sem_clima"]["desvio_poisson"]), 2)
    out["ganho_umidade_pct"] = round(100 * (1 - out["com_umidade"]["desvio_poisson"] / out["com_clima"]["desvio_poisson"]), 3)
    out["teste"] = dict(inicio="2023-01-01", fim=te["data"].max(), obitos=int(te["obitos"].sum()))

    ot, oe = o[o["data"] <= CORTE], o[o["data"] > CORTE]
    cl = {}
    for alvo, (titulo, rot) in CLASSES.items():
        col = "idade_f" if alvo == "idade" else alvo
        a, b = ot.dropna(subset=[col]), oe.dropna(subset=[col])
        k = len(rot)
        prior = np.bincount(a[col].astype(int), minlength=k) / len(a)
        res = dict(base=round(float(log_loss(b[col].astype(int), np.tile(prior, (len(b), 1)), labels=range(k))), 4))
        for nome, feats in (("com_clima", F_CLAS), ("sem_clima", [f for f in F_CLAS if f not in CLIMA])):
            mdl = hgb_classe(feats).fit(a[feats], a[col].astype(int))
            res[nome] = round(float(log_loss(b[col].astype(int), mdl.predict_proba(b[feats]), labels=range(k))), 4)
        cl[alvo] = res
    out["perfil_logloss"] = cl
    return out


def curva(mdl, ref, feat, xs, raw):
    X = pd.DataFrame([ref] * len(xs))
    X[feat] = xs
    return raw(X) - raw(pd.DataFrame([ref]))


def exportar(m, c, o, cods, normal, val):
    # ---- contagem
    mdl = hgb_contagem(F_CONT, G_CONT).fit(c[F_CONT], c["obitos"])
    raw = lambda X: np.log(mdl.predict(X[F_CONT]))          # noqa: E731
    ref = dict(cidade=0, mes=1, ano=ANO_REF, dow=0, feriado=0, anom=0.0, chuva_mm=0.0, lua=0.0)
    basecm = []
    for i in range(len(cods)):
        X = pd.DataFrame([{**ref, "cidade": i, "mes": mm} for mm in range(1, 13)])
        basecm.append(np.round(raw(X), 4).tolist())
    cont = dict(base=basecm,
                dow=np.round(curva(mdl, ref, "dow", np.arange(7), raw), 4).tolist(),
                feriado=np.round(curva(mdl, ref, "feriado", [0, 1], raw), 4).tolist(),
                **{f: dict(x=GRADE[f].tolist(), f=np.round(curva(mdl, ref, f, GRADE[f], raw), 4).tolist())
                   for f in CLIMA})
    # confere a decomposição aditiva num ponto qualquer
    t = dict(cidade=cods.index("240810"), mes=12, ano=ANO_REF, dow=5, feriado=1, anom=2.0, chuva_mm=10.0, lua=1.0)
    soma = (basecm[t["cidade"]][11] + cont["dow"][5] + cont["feriado"][1] + cont["anom"]["f"][GRADE["anom"].tolist().index(2.0)]
            + cont["chuva_mm"]["f"][5] + cont["lua"]["f"][10])
    direto = float(raw(pd.DataFrame([t]))[0])
    assert abs(soma - direto) < 1e-3, (soma, direto)   # tabelas arredondadas a 4 casas
    print(f"decomposição aditiva conferida: {soma:.6f} = {direto:.6f}")
    # calibração do nível de 2025: o boosting suaviza o repique de 2025. Para cada cidade, razão
    # observado/previsto em 2025, encolhida para a razão estadual com 10 óbitos de peso
    # (cidades pequenas têm poucos casos por ano). Não afeta a validação, feita antes, em 2023-2025.
    r25 = c[c["ano"] == ANO_REF].assign(p=mdl.predict(c.loc[c["ano"] == ANO_REF, F_CONT]))
    g = r25.groupby("cidade")[["obitos", "p"]].sum()
    glob = g["obitos"].sum() / g["p"].sum()
    k = 10.0
    razao = (g["obitos"] + k * glob) / (g["p"] + k)
    for i in range(len(cods)):
        basecm[i] = np.round(np.array(basecm[i]) + np.log(razao.get(i, glob)), 4).tolist()
    cont["base"] = basecm
    print(f"calibração 2025: razão estadual {glob:.3f}; Natal {razao.get(cods.index('240810')):.3f}")

    # ---- perfil
    perfil = {}
    for alvo, (titulo, rot) in CLASSES.items():
        col = "idade_f" if alvo == "idade" else alvo
        a = o.dropna(subset=[col])
        mdl = hgb_classe(F_CLAS).fit(a[F_CLAS], a[col].astype(int))
        k = len(rot)

        def rawc(X, mdl=mdl, k=k):
            d = mdl.decision_function(X[F_CLAS])
            return np.column_stack([-d, d]) / 2 if k == 2 else d   # binário: dois logits simétricos
        r0 = dict(cidade=0, mes=1, dow=0, feriado=0, anom=0.0, chuva_mm=0.0, lua=0.0)
        X0 = pd.DataFrame([r0])

        def cur(feat, xs):
            X = pd.DataFrame([r0] * len(xs))
            X[feat] = xs
            return np.round(rawc(X) - rawc(X0), 4).tolist()
        perfil[alvo] = dict(titulo=titulo, rotulos=rot, n=int(len(a)),
                            intercepto=np.round(rawc(X0)[0], 4).tolist(),
                            cidade=cur("cidade", np.arange(len(cods))), mes=cur("mes", np.arange(1, 13)),
                            dow=cur("dow", np.arange(7)), feriado=cur("feriado", [0, 1]),
                            **{f: dict(x=GRADE[f].tolist(), f=cur(f, GRADE[f])) for f in CLIMA})
        X = a[F_CLAS].iloc[:500]
        p_dir = mdl.predict_proba(X)
        lg = rawc(X0)[0] + sum(np.array(perfil[alvo][f])[X[f].values] for f in ["cidade", "dow", "feriado"]) \
            + np.array(perfil[alvo]["mes"])[X["mes"].values - 1]
        lg = lg + sum(np.array([np.interp(v, GRADE[f], np.array(perfil[alvo][f]["f"])[:, j]) for j in range(k)]).T
                      for f, v in ((f, X[f].values) for f in CLIMA))
        p_dec = np.exp(lg - lg.max(1, keepdims=True))
        p_dec /= p_dec.sum(1, keepdims=True)
        print(f"{alvo}: maior diferença entre previsão direta e decomposta = {np.abs(p_dir - p_dec).max():.4f}")

    # ---- cidades
    mm = m.set_index("cod")
    nm = normal.unstack()
    # a grade da NASA POWER (~50 km) suaviza a serra: desloca as temperaturas exibidas pela altitude
    ajuste = (mm["tmax_media"] - mm["tmax_celula"]) if "tmax_celula" in mm else 0 * mm["tmax_media"]
    nm = nm.add(ajuste, axis=0)
    p5 = c.groupby(["cod", "mes"])["tmax"].quantile(0.02).unstack().add(ajuste, axis=0)
    p95 = c.groupby(["cod", "mes"])["tmax"].quantile(0.98).unstack().add(ajuste, axis=0)
    un = c.groupby(["cod", "mes"])["umidade"].mean().unstack()
    u2 = c.groupby(["cod", "mes"])["umidade"].quantile(0.02).unstack()
    u98 = c.groupby(["cod", "mes"])["umidade"].quantile(0.98).unstack()
    hist = c.groupby("cod")["obitos"].mean()
    rec = c[c["ano"] == ANO_REF].groupby("cod")["obitos"].mean()
    cidades = [dict(cod=k, nome=mm.loc[k, "nome"], pop=int(round(mm.loc[k, "pop_media"])),
                    obitos=int(mm.loc[k, "obitos"]), taxa=round(float(mm.loc[k, "taxa_100mil_ano"]), 1),
                    clima=mm.loc[k, "clima"], tamanho=mm.loc[k, "tamanho"], altitude=int(mm.loc[k, "altitude"]),
                    media_dia=round(float(hist[k]), 4),
                    media_ref=round(float(rec.get(k, np.nan)), 4),
                    normal=np.round(nm.loc[k].values, 1).tolist(),
                    tmin=np.floor(p5.loc[k].values).tolist(), tmax=np.ceil(p95.loc[k].values).tolist(),
                    umid_normal=np.round(un.loc[k].values, 0).tolist(),
                    umid_min=(np.floor(u2.loc[k].values / 5) * 5).tolist(),
                    umid_max=np.minimum(100, np.ceil(u98.loc[k].values / 5) * 5).tolist())
               for k in cods]
    out = dict(gerado=pd.Timestamp.now().strftime("%Y-%m-%d"), ano_ref=ANO_REF, periodo=["2010-01-01", "2025-12-31"],
               cidades=cidades, contagem=cont, perfil=perfil, validacao=val,
               el_nino=cenarios(c, cods, cont, ajuste),
               obitos_total=int(c["obitos"].sum()))
    with open(os.path.join(WEB, "modelo.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"web/modelo.json: {os.path.getsize(os.path.join(WEB, 'modelo.json')) / 1024:.0f} KB")


def cenarios(c, cods, cont, ajuste):
    """Modo El Niño. Para cada cidade e mês da temporada (dez-mar), multiplicadores do clima:
    média de exp(f_temp + f_chuva) sobre os dias reais, com cada variável tratada à parte
    (produto das médias; os efeitos são de poucos por cento, então a aproximação é desprezível).
      normal: todos os dias do mês em 2010-2025, deslocados por +dT e chuva x fator;
      a umidade é só descrita (temperatura, chuva e umidade médias de cada cenário);
      2015-16, 2023-24, ambos: os dias reais dessas temporadas de El Niño, repetidos."""
    f = {k: (np.array(cont[k]["x"]), np.array(cont[k]["f"])) for k in ("anom", "chuva_mm")}
    W = lambda k, v: float(np.mean(np.exp(np.interp(v, *f[k]))))   # noqa: E731
    ini, fim = TEMPORADA
    datas = pd.date_range(ini, fim)
    fer = feriados()
    cal = [[int(d.month), int(d.day_of_week), int(d.strftime("%Y-%m-%d") in fer), round(float(l), 3)]
           for d, l in zip(datas, iluminacao_lua(datas.strftime("%Y-%m-%d")))]
    temporadas = {k: dict(inicio=a, fim=b, rotulo=r) for k, (a, b, r) in EL_NINO.items()}
    anos = c["ano"].nunique()
    cid = []
    g = c.groupby(["cod", "mes"])
    for k in cods:
        aj = float(ajuste.get(k, 0.0))
        nor = dict(W_t=[], W_c=[], tmax=[], tmax_quente=[], chuva=[], umid=[])
        hist = {h: dict(W=[], tmax=[], tmax_quente=[], chuva=[], umid=[], delta_t=[], fator_chuva=[], delta_umid=[])
                for h in list(EL_NINO) + ["ambos"]}
        for m in MESES_T:
            s = g.get_group((k, m))
            nor["W_t"].append([round(W("anom", s["anom"] + d), 4) for d in GRADE_T])
            nor["W_c"].append([round(W("chuva_mm", s["chuva_mm"] * x), 4) for x in GRADE_C])
            chuva_mes = s["chuva_mm"].sum() / anos
            nor["tmax"].append(round(s["tmax"].mean() + aj, 1))
            nor["tmax_quente"].append(round(s["tmax"].quantile(0.98) + aj, 1))
            nor["chuva"].append(round(chuva_mes, 0))
            nor["umid"].append(round(s["umidade"].mean(), 0))
            for h in hist:
                sel = [EL_NINO[h]] if h in EL_NINO else list(EL_NINO.values())
                mask = np.zeros(len(s), bool)
                for a, b, _ in sel:
                    mask |= ((s["data"] >= a) & (s["data"] <= b)).values
                e = s[mask]
                n_t = len(sel)
                hh = hist[h]
                hh["W"].append([round(W("anom", e["anom"]), 4), round(W("chuva_mm", e["chuva_mm"]), 4)])
                hh["tmax"].append(round(e["tmax"].mean() + aj, 1))
                hh["tmax_quente"].append(round(e["tmax"].quantile(0.98) + aj, 1))
                hh["chuva"].append(round(e["chuva_mm"].sum() / n_t, 0))
                hh["umid"].append(round(e["umidade"].mean(), 0))
                hh["delta_t"].append(round(e["tmax"].mean() - s["tmax"].mean(), 2))
                hh["fator_chuva"].append(round(e["chuva_mm"].sum() / n_t / chuva_mes, 2) if chuva_mes > 0 else 1.0)
                hh["delta_umid"].append(round(e["umidade"].mean() - s["umidade"].mean(), 1))
        cid.append(dict(normal=nor, **hist))
    return dict(temporada=dict(inicio=ini, fim=fim), meses=MESES_T, calendario=cal, temporadas=temporadas,
                grades=dict(delta_t=GRADE_T.tolist(), fator_chuva=GRADE_C.tolist()),
                cidades=cid)


def main():
    m, c, o, cods, normal = base()
    print(f"painel: {len(c)} município-dias, {int(c['obitos'].sum())} óbitos; perfis: {len(o)} óbitos")
    arq = os.path.join(SAIDA, "ml_validacao.json")
    if os.path.exists(arq) and "--validar" not in sys.argv:   # a validação é lenta; refaça com --validar
        val = json.load(open(arq, encoding="utf-8"))
    else:
        val = validar(c, o)
        with open(arq, "w", encoding="utf-8") as f:
            json.dump(val, f, ensure_ascii=False, indent=1)
    print(json.dumps(val, ensure_ascii=False, indent=1))
    exportar(m, c, o, cods, normal, val)


if __name__ == "__main__":
    main()
