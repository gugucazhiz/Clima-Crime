"""Análise diária: óbitos por agressão (SIM, microdados) x clima, calendário e lua.

Pré-requisito: SIM_microdados/DORN<ano>.dbc (FTP do DataSUS, ver README).

Passos:
  1. Lê os microdados, filtra óbitos por agressão (CID-10 X85-Y09) ocorridos em
     Natal (CODMUNOCOR 240810) e grava saida/sim_natal_obitos.csv (um por óbito).
  2. Monta a série diária. Desfecho principal: óbitos no local (via pública,
     domicílio, outros; LOCOCOR 3, 4, 5), em que a data do óbito ~ data da
     agressão. Secundário: todos os óbitos. Para a lua: óbitos noturnos no
     local (18h-5h59), atribuídos à noite em que começaram.
  3. Valida as somas mensais contra o painel do SIM (saida/natal_mensal.csv).
  4. Clima horário do Open-Meteo (ERA5) agregado por dia; iluminação da lua à
     meia-noite (Meeus, cap. 48) e "luz da lua" = iluminação x céu limpo à noite.
  5. Case-crossover com estratificação de tempo: Poisson com um efeito fixo por
     estrato (ano x mês x dia da semana), escala quasi-Poisson, controle de
     feriado. Cada dia é comparado só com os mesmos dias da semana do mesmo mês,
     o que remove tendência, sazonalidade e dia da semana.
"""
import glob
import json
import os
import urllib.request
import warnings

import numpy as np
import pandas as pd
import pyreaddbc
import statsmodels.api as sm
from dbfread import DBF

warnings.filterwarnings("ignore")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "saida")
MICRO = os.path.join(RAIZ, "SIM_microdados")
LAT, LON = -5.795, -35.209
INICIO, FIM = "2010-01-01", "2025-12-31"   # 2026 é preliminar e incompleto
PERIODOS = [("2010-2019", "2010-01-01", "2019-12-31"), ("2020-2025", "2020-01-01", "2025-12-31"),
            ("2010-2025", INICIO, FIM)]
NOITE = (18, 6)                             # 18h00 até 5h59


# ------------------------------------------------------------ 1. microdados
def ler_microdados():
    cache = os.path.join(SAIDA, "sim_natal_obitos.csv")
    arqs = sorted(glob.glob(os.path.join(MICRO, "DORN*.dbc")))
    if os.path.exists(cache) and all(os.path.getmtime(cache) > os.path.getmtime(a) for a in arqs):
        o = pd.read_csv(cache, dtype=str, keep_default_na=False)
        if "grupo" in o.columns:
            return o
    tmp = os.path.join(SAIDA, "_tmp.dbf")
    partes = []
    for a in arqs:
        pyreaddbc.dbc2dbf(a, tmp)
        d = pd.DataFrame(iter(DBF(tmp, encoding="iso-8859-1", char_decode_errors="replace")))
        d = d[d["CODMUNOCOR"].astype(str).str[:6] == "240810"]
        cid = d["CAUSABAS"].astype(str).str[:3]
        d = d[cid.between("X85", "Y09") | cid.between("Y10", "Y34")]   # agressão + intenção indeterminada
        d = d.assign(grupo=np.where(d["CAUSABAS"].astype(str).str[:3] <= "Y09", "agressao", "indeterminada"))
        partes.append(d[["DTOBITO", "HORAOBITO", "CAUSABAS", "LOCOCOR", "SEXO", "IDADE", "grupo"]]
                      .assign(arquivo=os.path.basename(a)))
        print(f"{os.path.basename(a)}: {(d.grupo == 'agressao').sum()} por agressão, "
              f"{(d.grupo == 'indeterminada').sum()} de intenção indeterminada em Natal")
    os.remove(tmp)
    o = pd.concat(partes).astype(str)
    o["data"] = pd.to_datetime(o["DTOBITO"], format="%d%m%Y", errors="coerce").dt.strftime("%Y-%m-%d")
    h = pd.to_numeric(o["HORAOBITO"].str[:2], errors="coerce")
    o["hora"] = h.where(h.between(0, 23)).astype("Int64").astype(str).replace("<NA>", "")
    o = o.drop(columns=["DTOBITO", "HORAOBITO"]).sort_values("data")
    o.to_csv(cache, index=False)
    return o


# ------------------------------------------------------------ 2. série diária
def serie_diaria(o):
    o = o[o["data"].notna() & (o["data"] != "")].reset_index(drop=True)
    o["no_local"] = o["LOCOCOR"].isin(["3", "4", "5"])
    cid = o["CAUSABAS"].str[:3]
    ind = o[o["grupo"] == "indeterminada"]
    o = o[o["grupo"] == "agressao"]
    cid = cid[o.index]
    h = pd.to_numeric(o["hora"], errors="coerce")
    o["noturno"] = (h >= NOITE[0]) | (h < NOITE[1])
    # noite começa no dia anterior se o óbito foi de madrugada
    dt = pd.to_datetime(o["data"])
    o["noite_de"] = np.where(h < NOITE[1], (dt - pd.Timedelta(days=1)).dt.strftime("%Y-%m-%d"), o["data"])
    dias = pd.DataFrame(index=pd.date_range(INICIO, FIM, freq="D").strftime("%Y-%m-%d"))
    dias["todos"] = o.groupby("data").size()
    dias["no_local"] = o[o["no_local"]].groupby("data").size()
    dias["noite_no_local"] = o[o["no_local"] & o["noturno"]].groupby("noite_de").size()
    # tipos de agressão (todos ocorridos no local, para a data valer como data da agressão)
    nl = o[o["no_local"]]
    c = cid[nl.index]
    dias["arma_fogo"] = nl[c.between("X93", "X95")].groupby("data").size()
    dias["arma_branca"] = nl[c == "X99"].groupby("data").size()
    dias["outros_meios"] = nl[~c.between("X93", "X95") & (c != "X99")].groupby("data").size()
    dias["via_publica"] = nl[nl["LOCOCOR"] == "4"].groupby("data").size()
    dias["domicilio"] = nl[nl["LOCOCOR"] == "3"].groupby("data").size()
    dias["vitima_mulher"] = nl[nl["SEXO"] == "2"].groupby("data").size()
    dias["vitima_homem"] = nl[nl["SEXO"] == "1"].groupby("data").size()
    # sensibilidade: soma os óbitos de intenção indeterminada
    dias["no_local_indet"] = dias["no_local"].add(
        ind[ind["no_local"]].groupby("data").size(), fill_value=0)
    return dias.fillna(0).astype(int)


def validar(o):
    o = o[(o["grupo"] == "agressao") & (o["data"] != "")]
    m = o.assign(mes=lambda x: x["data"].str[:7]).groupby("mes").size()
    p = pd.read_csv(os.path.join(SAIDA, "natal_mensal.csv"), dtype={"mes": str}).set_index("mes")["sim_agressoes"]
    v = pd.concat([m.rename("micro"), p.rename("painel")], axis=1).dropna()
    v = v[v.index <= FIM[:7]]
    print(f"\n=== Validação microdados x painel ({len(v)} meses) ===")
    print(f"total: micro {int(v.micro.sum())}, painel {int(v.painel.sum())}; "
          f"r mensal = {v.corr().iloc[0, 1]:.3f}; maior diferença num mês = {int((v.micro - v.painel).abs().max())}")


# ------------------------------------------------------------ 3. clima e lua
def clima_diario():
    cache = os.path.join(SAIDA, "clima_horario.csv")
    if not os.path.exists(cache):
        print("baixando clima horário do Open-Meteo")
        url = ("https://archive-api.open-meteo.com/v1/archive"
               f"?latitude={LAT}&longitude={LON}&start_date={INICIO}&end_date={FIM}"
               "&hourly=temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,cloud_cover"
               "&timezone=America%2FFortaleza")
        with urllib.request.urlopen(url, timeout=300) as r:
            pd.DataFrame(json.load(r)["hourly"]).to_csv(cache, index=False)
    c = pd.read_csv(cache)
    t = pd.to_datetime(c["time"])
    c["data"] = t.dt.strftime("%Y-%m-%d")
    # noite que começa no dia D: 18h de D até 5h59 de D+1
    c["noite_de"] = np.where(t.dt.hour < NOITE[1], (t - pd.Timedelta(days=1)).dt.strftime("%Y-%m-%d"), c["data"])
    c["e_noite"] = (t.dt.hour >= NOITE[0]) | (t.dt.hour < NOITE[1])
    g = c.groupby("data")
    d = pd.DataFrame({"tmax": g["temperature_2m"].max(), "tmin": g["temperature_2m"].min(),
                      "tmedia": g["temperature_2m"].mean(), "sensacao_max": g["apparent_temperature"].max(),
                      "umidade": g["relative_humidity_2m"].mean(), "chuva_mm": g["precipitation"].sum()})
    d["nuvem_noite"] = c[c["e_noite"]].groupby("noite_de")["cloud_cover"].mean()
    return d


def iluminacao_lua(datas):
    """Fração iluminada da Lua à meia-noite local (UTC-3), Meeus cap. 48 (erro < 1%)."""
    jd = pd.to_datetime(datas).to_julian_date().values + 1 + 3 / 24  # meia-noite seguinte, em UT
    T = (jd - 2451545.0) / 36525
    rad = np.radians
    D = rad((297.8501921 + 445267.1114034 * T) % 360)
    M = rad((357.5291092 + 35999.0502909 * T) % 360)
    Mp = rad((134.9633964 + 477198.8675055 * T) % 360)
    i = (180 - np.degrees(D) - 6.289 * np.sin(Mp) + 2.100 * np.sin(M) - 1.274 * np.sin(2 * D - Mp)
         - 0.658 * np.sin(2 * D) - 0.214 * np.sin(2 * Mp) - 0.110 * np.sin(D))
    return (1 + np.cos(rad(i))) / 2


def pascoa(a):
    b, c = divmod(a, 100)
    d = (19 * (a % 19) + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    e = (32 + 2 * (b % 4) + 2 * (c // 4) - d - c % 4) % 7
    f = d + e - 7 * ((a % 19 + 11 * d + 22 * e) // 451) + 114
    return pd.Timestamp(a, f // 31, f % 31 + 1)


def feriados():
    fixos = ["01-01", "04-21", "05-01", "09-07", "10-12", "11-02", "11-15", "12-25",
             "01-06", "10-03", "11-21"]          # nacionais + Natal/RN (Santos Reis, Mártires, N. Sra. Apresentação)
    out = set()
    for a in range(int(INICIO[:4]), 2029):
        out |= {f"{a}-{d}" for d in fixos}
        if a >= 2024:
            out.add(f"{a}-11-20")                # Consciência Negra, nacional desde 2024
        p = pascoa(a)
        for k in (-48, -47, -2, 60):             # Carnaval (seg, ter), Sexta-feira Santa, Corpus Christi
            out.add((p + pd.Timedelta(days=k)).strftime("%Y-%m-%d"))
    return out


# ------------------------------------------------------------ 4. case-crossover
def case_crossover(d, y, expos):
    """Poisson condicional (efeito fixo por estrato), escala quasi-Poisson."""
    dd = d.dropna(subset=[y] + expos).copy()
    dd = dd[dd.groupby("estrato")[y].transform("sum") > 0]   # estratos sem óbito não informam
    X = pd.get_dummies(dd["estrato"], dtype=float)
    X[expos + ["feriado"]] = dd[expos + ["feriado"]].astype(float)
    m = sm.GLM(dd[y].values, X, family=sm.families.Poisson()).fit(scale="X2")
    return m, len(dd), int(dd[y].sum())


EXPOS = [  # (nome, coluna, escala, unidade, desfecho)
    ("Temperatura máxima do dia", "tmax", 1, "+1 °C", "no_local"),
    ("Temperatura máxima, média de 0 a 2 dias", "tmax_0a2", 1, "+1 °C", "no_local"),
    ("Sensação térmica máxima", "sensacao_max", 1, "+1 °C", "no_local"),
    ("Dia muito quente (máxima ≥ percentil 90 do mês)", "dia_quente", 1, "sim vs não", "no_local"),
    ("Chuva no dia", "chuva_mm", 10, "+10 mm", "no_local"),
    ("Dia de chuva forte (≥ 20 mm)", "chuva_forte", 1, "sim vs não", "no_local"),
    ("Iluminação da lua (noite)", "lua", 1, "cheia vs nova", "noite_no_local"),
    ("Luz da lua com céu limpo (noite)", "luz_lua", 1, "máx. vs nenhuma", "noite_no_local"),
    ("Temperatura máxima do dia (todos os óbitos)", "tmax", 1, "+1 °C", "todos"),
]


def main():
    o = ler_microdados()
    validar(o)
    d = serie_diaria(o).join(clima_diario())
    d["tmax_0a2"] = d["tmax"].rolling(3).mean()
    dt = pd.to_datetime(d.index)
    p90 = d.groupby(dt.month)["tmax"].transform(lambda x: x.quantile(0.9))
    d["dia_quente"] = (d["tmax"] >= p90).astype(int)
    d["chuva_forte"] = (d["chuva_mm"] >= 20).astype(int)
    d["lua"] = iluminacao_lua(d.index)
    d["luz_lua"] = d["lua"] * (1 - d["nuvem_noite"] / 100)
    d["feriado"] = d.index.isin(feriados()).astype(int)
    d["estrato"] = dt.strftime("%Y-%m") + "-" + dt.dayofweek.astype(str)
    d.to_csv(os.path.join(SAIDA, "natal_diario.csv"), index_label="data")

    print(f"\n=== Série diária {INICIO}..{FIM}: {len(d)} dias ===")
    print(d[["todos", "no_local", "noite_no_local"]].agg(["sum", "mean"]).round(3).to_string())

    res = []
    for nome, col, esc, uni, y in EXPOS:
        m, n, ev = case_crossover(d, y, [col])
        b, se = m.params[col] * esc, m.bse[col] * esc
        res.append(dict(exposicao=nome, variavel=col, unidade=uni, desfecho=y, rr=np.exp(b),
                        ic95_inf=np.exp(b - 1.96 * se), ic95_sup=np.exp(b + 1.96 * se),
                        p=m.pvalues[col], dias=n, obitos=ev, escala_quasi=m.scale))
    m, _, _ = case_crossover(d, "no_local", ["tmax"])
    res.append(dict(exposicao="Feriado", variavel="feriado", unidade="sim vs não", desfecho="no_local",
                    rr=np.exp(m.params["feriado"]), ic95_inf=np.exp(m.params["feriado"] - 1.96 * m.bse["feriado"]),
                    ic95_sup=np.exp(m.params["feriado"] + 1.96 * m.bse["feriado"]), p=m.pvalues["feriado"],
                    dias=None, obitos=None, escala_quasi=m.scale))
    r = pd.DataFrame(res)
    r.to_csv(os.path.join(SAIDA, "resultado_diario.csv"), index=False)

    def rr(dd, y, col, esc=1):
        m, n, ev = case_crossover(dd, y, [col])
        b, se = m.params[col] * esc, m.bse[col] * esc
        return dict(rr=np.exp(b), ic95_inf=np.exp(b - 1.96 * se), ic95_sup=np.exp(b + 1.96 * se),
                    p=m.pvalues[col], dias=n, obitos=ev)

    # replicação: o mesmo modelo em cada período
    chave = [("tmax", 1, "+1 °C", "no_local"), ("tmax", 1, "+1 °C", "todos"),
             ("tmax", 1, "+1 °C", "no_local_indet"), ("chuva_mm", 10, "+10 mm", "no_local"),
             ("lua", 1, "cheia vs nova", "noite_no_local")]
    per = []
    for nome, ini, fim in PERIODOS:
        dd = d[(d.index >= ini) & (d.index <= fim)]
        for col, esc, uni, y in chave:
            per.append(dict(periodo=nome, variavel=col, unidade=uni, desfecho=y, **rr(dd, y, col, esc)))
    per = pd.DataFrame(per)
    per.to_csv(os.path.join(SAIDA, "resultado_diario_periodos.csv"), index=False)

    # tipo de agressão: temperatura e chuva, período inteiro
    tipos = ["no_local", "arma_fogo", "arma_branca", "outros_meios", "via_publica", "domicilio",
             "vitima_homem", "vitima_mulher"]
    tp = []
    for y in tipos:
        for col, esc, uni in (("tmax", 1, "+1 °C"), ("chuva_mm", 10, "+10 mm")):
            tp.append(dict(desfecho=y, variavel=col, unidade=uni, **rr(d, y, col, esc)))
    tp = pd.DataFrame(tp)
    tp.to_csv(os.path.join(SAIDA, "resultado_diario_tipos.csv"), index=False)

    # descritivos: dia da semana e hora
    ok = o[(o["grupo"] == "agressao") & (o["data"] != "")]
    ok = ok[(ok["data"] >= INICIO) & (ok["data"] <= FIM)]
    sem = pd.to_datetime(ok["data"]).dt.dayofweek.value_counts().sort_index()
    hora = pd.to_numeric(ok["hora"], errors="coerce").value_counts().sort_index()
    pd.DataFrame({"obitos": sem}).to_csv(os.path.join(SAIDA, "diario_dia_semana.csv"), index_label="dia_semana")
    pd.DataFrame({"obitos": hora}).to_csv(os.path.join(SAIDA, "diario_hora.csv"), index_label="hora")

    pd.set_option("display.width", 220)
    pd.set_option("display.float_format", "{:.3f}".format)
    print("\n=== Case-crossover ===")
    print(r.drop(columns=["variavel"]).to_string(index=False))
    print("\nóbitos por dia da semana (seg=0):", sem.to_dict())
    print("\n=== Replicação por período ===")
    print(per.to_string(index=False))
    print("\n=== Por tipo de agressão (2010-2025) ===")
    print(tp.to_string(index=False))


if __name__ == "__main__":
    main()
