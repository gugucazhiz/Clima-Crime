"""Une Sinesp (CVLI), SIM (agressões X85-Y09, por ocorrência) e clima em
saida/natal_mensal.csv, valida Sinesp x SIM e dispara clima_crime.py.

Pré-requisito: rodar extrair_natal.py (gera saida/sinesp_natal_bruto.csv).

Uso: python juntar_bases.py [--atualizar-clima]

Meses ainda não publicados ou incompletos são cortados automaticamente:
  - Sinesp: último mês com alguma vítima registrada (qualquer evento) em Natal.
  - SIM: o painel é preliminar no ano corrente. Usa a linha "Brasil" de cada
    arquivo: o mês é considerado completo se a razão (mês / mesmo mês do ano
    anterior) for pelo menos LIMIAR_SIM x a mediana dessas razões no ano.
    Meses com atraso de registro ficam bem abaixo da mediana.
  - Clima: só meses com todos os dias. O cache saida/clima_diario.csv é baixado
    de novo se faltar mais de uma semana de dados ou com --atualizar-clima.
"""
import csv
import glob
import json
import os
import subprocess
import sys
import unicodedata
import urllib.request

import numpy as np
import pandas as pd
from scipy import stats

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "saida")
LAT, LON = -5.795, -35.209  # Natal
LIMIAR_CHUVA_FORTE = 20.0    # mm/dia
FIM_TREINO = "2025-12"
LIMIAR_SIM = 0.85

# Eventos do Sinesp que compõem o CVLI (comparados sem acento, em minúsculas).
CVLI = ["homicidio doloso", "feminicidio", "lesao corporal seguida de morte",
        "roubo seguido de morte (latrocinio)"]

# Mês que contém o Carnaval (terça-feira).
CARNAVAL = {"2020-02", "2021-02", "2022-03", "2023-02", "2024-02", "2025-03", "2026-02"}

MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho",
         "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]


def sem_acento(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return s.strip().lower()


def num_painel(s):
    """'1.044' -> 1044 (ponto é separador de milhar no painel)."""
    s = str(s).strip()
    return int(s.replace(".", "")) if s not in ("", "-") else np.nan


# ---------------------------------------------------------------- Sinesp
def ler_sinesp():
    d = pd.read_csv(os.path.join(SAIDA, "sinesp_natal_bruto.csv"), dtype=str)
    d["total_vitima"] = pd.to_numeric(d["total_vitima"], errors="coerce")
    d["mes"] = d["data_referencia"].str[:7]
    # último mês publicado: algum evento com vítima > 0
    tot = d.groupby("mes")["total_vitima"].sum()
    ultimo = tot[tot > 0].index.max()
    print(f"Sinesp: dados até {ultimo}")
    d["ev"] = d["evento"].map(sem_acento)
    achados = set(d["ev"])
    faltam = [e for e in CVLI if e not in achados]
    if faltam:
        sys.exit(f"eventos CVLI não encontrados no Sinesp: {faltam}\n"
                 f"eventos existentes: {sorted(achados)}")
    d = d[d["ev"].isin(CVLI) & (d["mes"] <= ultimo)].copy()
    por_ev = d.pivot_table(index="mes", columns="ev", values="total_vitima", aggfunc="sum")
    por_ev.to_csv(os.path.join(SAIDA, "sinesp_natal_por_evento.csv"))
    return d.groupby("mes")["total_vitima"].sum().rename("sinesp_cvli")


# ---------------------------------------------------------------- SIM
def ler_sim():
    linhas, brasil = [], {}
    for arq in sorted(glob.glob(os.path.join(RAIZ, "SIM", "*.csv"))):
        with open(arq, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f, delimiter=";"))
        cab = rows[0]
        natal = [r for r in rows[1:] if len(r) == len(cab)
                 and r[cab.index("localidade (uid)")] == "240810"]
        br = [r for r in rows[1:] if len(r) == len(cab)
              and r[cab.index("abrangencia (nome)")] == "País"]
        if len(br) == 1:
            rb = dict(zip(cab, br[0]))
            for i, m in enumerate(MESES, 1):
                brasil[f"{rb['ano (uid)']}-{i:02d}"] = num_painel(rb[m])
        if len(natal) != 1:
            sys.exit(f"{arq}: esperava 1 linha de Natal, achei {len(natal)}")
        r = dict(zip(cab, natal[0]))
        if "ocorr" not in r["local (nome)"].lower():
            sys.exit(f"{arq}: local de registro é '{r['local (nome)']}', não ocorrência")
        if "X85-Y09" not in r["indicador (nome)"]:
            sys.exit(f"{arq}: indicador é '{r['indicador (nome)']}'")
        ano = r["ano (uid)"]
        vals = [num_painel(r[m]) for m in MESES]
        total = num_painel(r["Ano"])
        if sum(v for v in vals if v == v) != total:
            sys.exit(f"{arq}: soma dos meses != total do ano")
        for i, v in enumerate(vals, 1):
            linhas.append((f"{ano}-{i:02d}", v))
    s = pd.Series(dict(linhas), name="sim_agressoes").sort_index()
    incompletos = meses_incompletos_sim(pd.Series(brasil).sort_index())
    if incompletos:
        print(f"SIM: meses incompletos descartados: {', '.join(incompletos)}")
    s[s.index.isin(incompletos)] = np.nan
    return s


def meses_incompletos_sim(br):
    """Meses cujo total nacional está muito abaixo do padrão do ano (atraso de registro)."""
    if br.empty:
        sys.exit("SIM: linha 'Brasil' não encontrada; não dá para checar meses incompletos")
    anterior = br.copy()
    anterior.index = [f"{int(m[:4]) + 1}{m[4:]}" for m in br.index]
    razao = br / anterior.reindex(br.index)
    fora = []
    for ano in sorted({m[:4] for m in br.index}):
        r = razao[razao.index.str.startswith(ano)]
        if r.isna().all():
            continue
        med = r[r > 0].median()
        fora += [m for m, v in r.items() if not v >= LIMIAR_SIM * med]
    return fora


# ---------------------------------------------------------------- Clima
def ler_clima(atualizar=False):
    cache = os.path.join(SAIDA, "clima_diario.csv")
    fim = pd.Timestamp.today().normalize() - pd.Timedelta(days=7)
    if os.path.exists(cache) and not atualizar:
        ult = pd.Timestamp(pd.read_csv(cache)["time"].max())
        atualizar = (fim - ult).days > 7
    if not os.path.exists(cache) or atualizar:
        print("Clima: baixando do Open-Meteo")
        url = ("https://archive-api.open-meteo.com/v1/archive"
               f"?latitude={LAT}&longitude={LON}&start_date=2020-01-01"
               f"&end_date={fim.date()}"
               "&daily=precipitation_sum,temperature_2m_mean"
               "&timezone=America%2FFortaleza")
        with urllib.request.urlopen(url, timeout=120) as r:
            j = json.load(r)["daily"]
        pd.DataFrame(j).to_csv(cache, index=False)
    c = pd.read_csv(cache)
    c["mes"] = c["time"].str[:7]
    g = c.groupby("mes")
    m = pd.DataFrame({
        "chuva_mm": g["precipitation_sum"].sum(min_count=1),
        "temp_media": g["temperature_2m_mean"].mean(),
        "dias_chuva_forte": g["precipitation_sum"].apply(lambda x: (x >= LIMIAR_CHUVA_FORTE).sum()),
        "dias_com_dado": g["precipitation_sum"].count(),
    })
    dias = pd.PeriodIndex(m.index, freq="M").days_in_month
    m = m[m["dias_com_dado"] == dias]  # descarta mês incompleto
    return m.drop(columns="dias_com_dado")


def validar(df):
    v = df[df["mes"] <= FIM_TREINO].dropna(subset=["sinesp_cvli", "sim_agressoes"])
    rho, p = stats.spearmanr(v["sinesp_cvli"], v["sim_agressoes"])
    r, _ = stats.pearsonr(v["sinesp_cvli"], v["sim_agressoes"])
    v = v.assign(ano=v["mes"].str[:4])
    anual = v.groupby("ano")[["sinesp_cvli", "sim_agressoes"]].sum()
    anual["razao_sim_sinesp"] = anual["sim_agressoes"] / anual["sinesp_cvli"]
    print("\n=== Validação Sinesp x SIM (2020-2025, mensal) ===")
    print(f"Pearson r = {r:.3f}   Spearman rho = {rho:.3f} (p = {p:.2g})   n = {len(v)}")
    print(f"Razão SIM/Sinesp no período: {v['sim_agressoes'].sum() / v['sinesp_cvli'].sum():.3f}")
    print(anual.to_string())
    anual.to_csv(os.path.join(SAIDA, "validacao_anual.csv"))


def main():
    os.makedirs(SAIDA, exist_ok=True)
    df = pd.concat([ler_sinesp(), ler_sim(),
                    ler_clima("--atualizar-clima" in sys.argv)], axis=1)
    df.index.name = "mes"
    df = df[(df.index >= "2020-01") & (df.index <= "2026-12")].reset_index()
    # Covid: período de restrições, mar/2020 a dez/2021.
    df["covid"] = ((df["mes"] >= "2020-03") & (df["mes"] <= "2021-12")).astype(int)
    df["carnaval"] = df["mes"].isin(CARNAVAL).astype(int)
    df.to_csv(os.path.join(SAIDA, "natal_mensal.csv"), index=False)
    print(df.to_string(index=False))
    validar(df)
    subprocess.run([sys.executable, os.path.join(RAIZ, "scripts", "clima_crime.py"),
                    os.path.join(SAIDA, "natal_mensal.csv"),
                    "sinesp_cvli", "sim_agressoes"], check=True)
    subprocess.run([sys.executable, os.path.join(RAIZ, "scripts", "graficos.py")], check=True)
    if glob.glob(os.path.join(RAIZ, "SIM_microdados", "DORN*.dbc")):
        subprocess.run([sys.executable, os.path.join(RAIZ, "scripts", "sim_diario.py")], check=True)
        # RN inteiro (baixa clima e população na primeira vez; depois usa o cache em saida/)
        subprocess.run([sys.executable, os.path.join(RAIZ, "scripts", "rn_municipios.py")], check=True)
        subprocess.run([sys.executable, os.path.join(RAIZ, "scripts", "ml_modelo.py")], check=True)
    subprocess.run([sys.executable, os.path.join(RAIZ, "scripts", "exportar_web.py")], check=True)
    # a API (api/, publicada no Render) serve os mesmos dados
    import shutil
    for nome in ("data.json", "modelo.json"):
        origem = os.path.join(RAIZ, "web", nome)
        if os.path.exists(origem):
            shutil.copy(origem, os.path.join(RAIZ, "api", "dados", nome))


if __name__ == "__main__":
    main()
