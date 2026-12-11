"""Temperatura e óbitos por agressão nos municípios do RN, 2010-2025.

Pergunta: o efeito do calor muda conforme o tamanho da cidade e o clima local
(litoral ameno, semiárido quente, serra mais fria)?

Pré-requisitos: SIM_microdados/DORN<ano>.dbc (estado inteiro) e internet para
baixar, uma única vez, coordenadas, população (IBGE), clima diário (NASA POWER)
e altitude (OpenTopoData).

Passos:
  1. Óbitos por agressão (X85-Y09) ocorridos em cada município do RN, no local
     da agressão (via pública, domicílio, outros), um registro por óbito.
  2. População anual do IBGE (estimativas; anos sem estimativa interpolados).
  3. Clima diário de cada sede municipal (NASA POWER, MERRA-2): temperatura
     máxima e chuva; altitude da sede (SRTM) para corrigir a média na serra.
  4. Case-crossover com estratos município x ano x mês x dia da semana, ajustado
     por Poisson condicional (verossimilhança multinomial dentro do estrato),
     erros padrão robustos agrupados por município. A população de um município
     é constante dentro do estrato, então se cancela; ela entra na definição dos
     grupos de tamanho, nas taxas e na interação com log(população).
"""
import glob
import json
import os
import time
import urllib.request

import numpy as np
import pandas as pd
import pyreaddbc
from dbfread import DBF

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "saida")
MICRO = os.path.join(RAIZ, "SIM_microdados")
INICIO, FIM = "2010-01-01", "2025-12-31"
URL_COORD = "https://raw.githubusercontent.com/kelvins/municipios-brasileiros/main/csv/municipios.csv"
URL_POP = "https://apisidra.ibge.gov.br/values/t/6579/n6/in%20n3%2024/v/all/p/all"


def baixar(url, timeout=300):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.read()


# ------------------------------------------------------------ 1. municípios e população
def municipios():
    cache = os.path.join(SAIDA, "rn_municipios_coord.csv")
    if not os.path.exists(cache):
        c = pd.read_csv(pd.io.common.BytesIO(baixar(URL_COORD)), dtype={"codigo_ibge": str})
        c = c[c["codigo_uf"] == 24][["codigo_ibge", "nome", "latitude", "longitude"]]
        c["cod"] = c["codigo_ibge"].str[:6]
        c.to_csv(cache, index=False)
    return pd.read_csv(cache, dtype={"codigo_ibge": str, "cod": str})


def populacao():
    cache = os.path.join(SAIDA, "rn_populacao.csv")
    if not os.path.exists(cache):
        d = json.loads(baixar(URL_POP))[1:]
        p = pd.DataFrame({"cod": [x["D1C"][:6] for x in d], "ano": [int(x["D3N"]) for x in d],
                          "pop": pd.to_numeric([x["V"] for x in d], errors="coerce")})
        p = p.pivot(index="cod", columns="ano", values="pop")
        p = p.reindex(columns=range(2001, 2027)).T.interpolate(limit_area="inside").T  # 2007, 2010, 2022, 2023
        p = p.loc[:, 2010:2025].reset_index().melt(id_vars="cod", var_name="ano", value_name="pop")
        p.to_csv(cache, index=False)
    return pd.read_csv(cache, dtype={"cod": str})


# ------------------------------------------------------------ 2. óbitos
def obitos(cods):
    cache = os.path.join(SAIDA, "rn_agressoes.csv")
    arqs = sorted(glob.glob(os.path.join(MICRO, "DORN20[12]*.dbc")))
    if os.path.exists(cache) and all(os.path.getmtime(cache) > os.path.getmtime(a) for a in arqs):
        o = pd.read_csv(cache, dtype=str, keep_default_na=False)
        if "CAUSABAS" in o.columns:
            return o
    tmp = os.path.join(SAIDA, "_tmp_rn.dbf")
    partes = []
    for a in arqs:
        pyreaddbc.dbc2dbf(a, tmp)
        d = pd.DataFrame(iter(DBF(tmp, encoding="iso-8859-1", char_decode_errors="replace")))
        d = d[d["CAUSABAS"].astype(str).str[:3].between("X85", "Y09")]
        d = d.assign(cod=d["CODMUNOCOR"].astype(str).str[:6])
        partes.append(d[d["cod"].isin(cods)][["cod", "DTOBITO", "HORAOBITO", "CAUSABAS", "LOCOCOR", "SEXO", "IDADE"]])
    os.remove(tmp)
    o = pd.concat(partes).astype(str)
    o["data"] = pd.to_datetime(o["DTOBITO"], format="%d%m%Y", errors="coerce").dt.strftime("%Y-%m-%d")
    o = o.dropna(subset=["data"])
    h = pd.to_numeric(o["HORAOBITO"].str[:2], errors="coerce")
    o["hora"] = h.where(h.between(0, 23)).astype("Int64").astype(str).replace("<NA>", "")
    # IDADE do SIM: 1º dígito = unidade (4 = anos, 5 = 100+ anos); 3 dígitos seguintes = valor
    i = pd.to_numeric(o["IDADE"], errors="coerce")
    o["idade"] = np.where(i // 100 == 4, i % 100, np.where(i // 100 == 5, 100 + i % 100, np.where(i < 400, 0, np.nan)))
    o = o.drop(columns=["HORAOBITO", "IDADE"])
    o = o[(o["data"] >= INICIO) & (o["data"] <= FIM)].drop(columns="DTOBITO")
    o.to_csv(cache, index=False)
    return o


# ------------------------------------------------------------ 3. clima
def umidade(m):
    """Umidade relativa média diária a 2 m (NASA POWER, RH2M), em %, por sede municipal.
    Baixada à parte do clima para não refazer o cache antigo; retomável."""
    cache = os.path.join(SAIDA, "rn_umidade_diario.csv")
    feitos = set(pd.read_csv(cache, dtype={"cod": str}, usecols=["cod"])["cod"]) if os.path.exists(cache) else set()
    for i, x in enumerate(m.itertuples()):
        if x.cod in feitos:
            continue
        url = ("https://power.larc.nasa.gov/api/temporal/daily/point?parameters=RH2M&community=RE"
               f"&longitude={x.longitude}&latitude={x.latitude}&start={INICIO.replace('-', '')}"
               f"&end={FIM.replace('-', '')}&format=JSON")
        for tentativa in range(6):
            try:
                r = json.loads(baixar(url))
                break
            except Exception as e:
                print(f"  {x.nome}: {e}; esperando 30 s")
                time.sleep(30)
        else:
            raise RuntimeError("NASA POWER não respondeu")
        t = pd.Series(r["properties"]["parameter"]["RH2M"], name="umidade").replace(-999.0, np.nan)
        t.index = pd.to_datetime(t.index, format="%Y%m%d").strftime("%Y-%m-%d")
        t.rename_axis("data").reset_index().assign(cod=x.cod).to_csv(
            cache, mode="a", header=not os.path.exists(cache), index=False)
        if (i + 1) % 20 == 0:
            print(f"  umidade: {i + 1}/{len(m)} municípios", flush=True)
    return pd.read_csv(cache, dtype={"cod": str})


def clima(m):
    """Clima diário da NASA POWER (MERRA-2, ~0,5°) por sede municipal e altitude da sede (SRTM 90 m).
    O Open-Meteo (ERA5) seria mais fino, mas o limite gratuito não comporta 167 pontos x 16 anos."""
    cache = os.path.join(SAIDA, "rn_clima_diario.csv")
    cache_alt = os.path.join(SAIDA, "rn_clima_diario_altitude.csv")
    feitos = set(pd.read_csv(cache, dtype={"cod": str}, usecols=["cod"])["cod"]) if os.path.exists(cache) else set()
    for i, x in enumerate(m.itertuples()):
        if x.cod in feitos:
            continue
        url = ("https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M_MAX,PRECTOTCORR&community=RE"
               f"&longitude={x.longitude}&latitude={x.latitude}&start={INICIO.replace('-', '')}"
               f"&end={FIM.replace('-', '')}&format=JSON")
        for tentativa in range(6):
            try:
                r = json.loads(baixar(url))
                break
            except Exception as e:
                print(f"  {x.nome}: {e}; esperando 30 s")
                time.sleep(30)
        else:
            raise RuntimeError("NASA POWER não respondeu")
        par = r["properties"]["parameter"]
        t = pd.DataFrame({"tmax": par["T2M_MAX"], "chuva_mm": par["PRECTOTCORR"]}).replace(-999.0, np.nan)
        t.index = pd.to_datetime(t.index, format="%Y%m%d").strftime("%Y-%m-%d")
        t = t.rename_axis("data").reset_index().assign(cod=x.cod, alt_celula=r["geometry"]["coordinates"][2])
        t.to_csv(cache, mode="a", header=not os.path.exists(cache), index=False)
        if (i + 1) % 20 == 0:
            print(f"  clima: {i + 1}/{len(m)} municípios")
    if not os.path.exists(cache_alt):
        alt = []
        for i in range(0, len(m), 100):
            b = m.iloc[i:i + 100]
            locs = "|".join(f"{a},{o}" for a, o in zip(b.latitude, b.longitude))
            r = json.loads(baixar(f"https://api.opentopodata.org/v1/srtm90m?locations={locs}"))
            alt += [dict(cod=c, altitude=z["elevation"]) for c, z in zip(b.cod, r["results"])]
            time.sleep(2)
        pd.DataFrame(alt).to_csv(cache_alt, index=False)
    c = pd.read_csv(cache, dtype={"cod": str})
    a = pd.read_csv(cache_alt, dtype={"cod": str}).join(
        c.groupby("cod")["alt_celula"].first(), on="cod")
    return c.drop(columns="alt_celula"), a


# ------------------------------------------------------------ 4. Poisson condicional
def poisson_condicional(y, X, estrato, cluster, iters=50):
    """Máxima verossimilhança da Poisson com efeito fixo por estrato (forma multinomial).
    Retorna coeficientes e erros padrão robustos agrupados por `cluster`."""
    X = np.asarray(X, float)
    y = np.asarray(y, float)
    g = pd.factorize(estrato)[0]
    ng = g.max() + 1
    n_s = np.bincount(g, weights=y, minlength=ng)
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        eta = X @ b
        eta -= pd.Series(eta).groupby(g).transform("max").values
        w = np.exp(eta)
        p = w / np.bincount(g, weights=w, minlength=ng)[g]
        mu = n_s[g] * p
        # média ponderada de X dentro do estrato
        xbar = np.column_stack([np.bincount(g, weights=p * X[:, k], minlength=ng) for k in range(X.shape[1])])[g]
        Xc = X - xbar
        score = Xc.T @ (y - mu)
        H = (Xc * mu[:, None]).T @ Xc
        passo = np.linalg.solve(H, score)
        b += passo
        if np.max(np.abs(passo)) < 1e-9:
            break
    u = Xc * (y - mu)[:, None]
    uc = pd.DataFrame(u).groupby(np.asarray(cluster)).sum().values
    Hinv = np.linalg.inv(H)
    V = Hinv @ (uc.T @ uc) @ Hinv
    return b, np.sqrt(np.diag(V))


def efeito(b, se, k=0, esc=1):
    return dict(rr=np.exp(b[k] * esc), ic95_inf=np.exp((b[k] - 1.96 * se[k]) * esc),
                ic95_sup=np.exp((b[k] + 1.96 * se[k]) * esc), p=float(2 * (1 - _phi(abs(b[k] / se[k])))))


def _phi(z):
    from math import erf, sqrt
    return 0.5 * (1 + erf(z / sqrt(2)))


# ------------------------------------------------------------ main
def main():
    m = municipios()
    pop = populacao()
    print(f"{len(m)} municípios")
    o = obitos(set(m.cod))
    o["no_local"] = o["LOCOCOR"].isin(["3", "4", "5"])
    c, alt = clima(m)
    c = c.merge(umidade(m), on=["cod", "data"], how="left")

    # painel município x dia (só óbitos no local da agressão)
    y = o[o["no_local"]].groupby(["cod", "data"]).size().rename("obitos")
    d = c.set_index(["cod", "data"]).join(y).fillna({"obitos": 0}).reset_index()
    dt = pd.to_datetime(d["data"])
    d["estrato"] = d["cod"] + "-" + dt.dt.strftime("%Y-%m") + "-" + dt.dt.day_of_week.astype(str)
    p90 = d.groupby(["cod", dt.dt.month])["tmax"].transform(lambda x: x.quantile(0.9))
    d["dia_quente"] = (d["tmax"] >= p90).astype(int)

    # características dos municípios
    popm = pop.groupby("cod")["pop"].mean()
    tot = o.groupby("cod").size()
    loc = o[o["no_local"]].groupby("cod").size()
    r = (m.set_index("cod")[["nome", "latitude", "longitude"]]
         .join(alt.set_index("cod"))
         .join(c.groupby("cod")["tmax"].mean().rename("tmax_media"))
         .assign(tmax_celula=lambda x: x["tmax_media"])
         .join(c.groupby("cod")["chuva_mm"].sum().div(16).rename("chuva_ano_mm"))
         .join(popm.rename("pop_media"))
         .join(tot.rename("obitos")).join(loc.rename("obitos_no_local")).fillna({"obitos": 0, "obitos_no_local": 0}))
    # a grade de ~50 km suaviza a serra: corrige a média pela altitude da sede (-6,5 °C/km)
    r["tmax_media"] = r["tmax_celula"] - 0.0065 * (r["altitude"] - r["alt_celula"])
    r["taxa_100mil_ano"] = r["obitos"] / 16 / r["pop_media"] * 1e5
    r["tamanho"] = pd.cut(r["pop_media"], [0, 20e3, 100e3, 1e7],
                          labels=["pequena (< 20 mil)", "média (20–100 mil)", "grande (> 100 mil)"])
    q = r["tmax_media"].quantile([1 / 3, 2 / 3]).values
    r["clima"] = np.select([r["altitude"] >= 500, r["tmax_media"] <= q[0], r["tmax_media"] <= q[1]],
                           ["serra (≥ 500 m)", "mais amena", "intermediária"], "mais quente")
    r.round(2).to_csv(os.path.join(SAIDA, "rn_municipios_resumo.csv"), index_label="cod")

    # só estratos com óbito informam
    d = d.dropna(subset=["tmax"])
    d = d[d.groupby("estrato")["obitos"].transform("sum") > 0].copy()
    d = d.join(r[["tamanho", "clima", "pop_media", "tmax_media"]], on="cod")
    print(f"estratos com óbito: {d['estrato'].nunique()}, dias-município: {len(d)}, óbitos: {int(d['obitos'].sum())}")

    res = []

    def roda(rotulo, grupo, sub, cols=("tmax",), esc=(1,), unid=("+1 °C",)):
        if sub["obitos"].sum() < 30:
            res.append(dict(analise=rotulo, grupo=grupo, obitos=int(sub["obitos"].sum()), rr=np.nan))
            return
        # com poucos municípios o erro agrupado por município não é confiável: agrupa pelo estrato
        grupo_ep = sub["cod"] if sub["cod"].nunique() >= 20 else sub["estrato"]
        b, se = poisson_condicional(sub["obitos"], sub[list(cols)], sub["estrato"], grupo_ep)
        for k, (col, e, u) in enumerate(zip(cols, esc, unid)):
            res.append(dict(analise=rotulo, grupo=grupo, variavel=col, unidade=u, obitos=int(sub["obitos"].sum()),
                            municipios=sub["cod"].nunique(), **efeito(b, se, k, e)))

    roda("RN inteiro", "todos", d)
    roda("RN inteiro", "todos", d, cols=("chuva_mm",), esc=(10,), unid=("+10 mm",))
    roda("RN inteiro", "todos", d, cols=("dia_quente",), unid=("sim vs não",))
    # umidade: sozinha e junto com temperatura e chuva (o ar seco do El Niño vem com calor e sem chuva)
    du = d.dropna(subset=["umidade"])
    roda("Umidade", "sozinha", du, cols=("umidade",), esc=(10,), unid=("+10 pontos %",))
    roda("Umidade", "com temperatura e chuva", du, cols=("tmax", "chuva_mm", "umidade"), esc=(1, 10, 10),
         unid=("+1 °C", "+10 mm", "+10 pontos %"))
    for nome in ["Natal", "Mossoró", "Parnamirim", "Caicó"]:
        cod = r.index[r["nome"] == nome][0]
        roda("Cidade", nome, d[d["cod"] == cod])
    for g in r["tamanho"].cat.categories:
        roda("Tamanho", g, d[d["tamanho"] == g])
    for g in ["mais amena", "intermediária", "mais quente", "serra (≥ 500 m)"]:
        roda("Clima local", g, d[d["clima"] == g])
        roda("Clima local, dia muito quente", g, d[d["clima"] == g], cols=("dia_quente",), unid=("sim vs não",))
    # interações contínuas: o efeito do calor muda com o tamanho e com o clima médio?
    d["tmax_x_logpop"] = d["tmax"] * (np.log(d["pop_media"]) - np.log(d["pop_media"]).mean())
    d["tmax_x_clima"] = d["tmax"] * (d["tmax_media"] - d["tmax_media"].mean())
    b, se = poisson_condicional(d["obitos"], d[["tmax", "tmax_x_logpop", "tmax_x_clima"]], d["estrato"], d["cod"])
    for k, (v, u) in enumerate([("tmax", "+1 °C (cidade média)"),
                                ("tmax_x_logpop", "mudança do RR por população 10× maior"),
                                ("tmax_x_clima", "mudança do RR por +1 °C de clima médio")]):
        esc = np.log(10) if v == "tmax_x_logpop" else 1
        res.append(dict(analise="Interação", grupo=v, variavel=v, unidade=u, obitos=int(d["obitos"].sum()),
                        municipios=d["cod"].nunique(), **efeito(b, se, k, esc)))

    res = pd.DataFrame(res)
    res.to_csv(os.path.join(SAIDA, "resultado_rn_municipios.csv"), index=False)
    pd.set_option("display.width", 220)
    pd.set_option("display.float_format", "{:.3f}".format)
    print(res.to_string(index=False))
    print("\n=== grupos ===")
    print(r.groupby("clima").agg(municipios=("nome", "size"), pop=("pop_media", "sum"), obitos=("obitos", "sum"),
                                 tmax=("tmax_media", "mean"), alt=("altitude", "mean")).round(1).to_string())
    print(r.groupby("tamanho", observed=True).agg(municipios=("nome", "size"), pop=("pop_media", "sum"),
                                                  obitos=("obitos", "sum")).round(0).to_string())


if __name__ == "__main__":
    main()
