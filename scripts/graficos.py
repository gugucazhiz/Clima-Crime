"""Gráficos a partir dos CSVs de saida/ (rodar depois de juntar_bases.py).

Gera em saida/figuras/:
  1_serie_mensal.png        mortes por mês (Sinesp e SIM) e temperatura média
  2_rr_forest.png           RR por +1 DP de anomalia climática, com IC95%
  3_estimado_observado.png  observado x estimado com e sem clima, 2025-2026
"""
import os

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

matplotlib.use("Agg")

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "saida")
FIG = os.path.join(SAIDA, "figuras")

AZUL, LARANJA, VERDE_AGUA = "#257de0", "#f47230", "#00b894"
TXT, TXT2, GRADE = "#191919", "#666666", "#e6e6e6"
NOME = {"sinesp_cvli": "Sinesp (CVLI)", "sim_agressoes": "SIM (agressões X85-Y09)"}
COR = {"sinesp_cvli": AZUL, "sim_agressoes": LARANJA}
VAR = {"chuva_mm": "Chuva do mês", "chuva_mm_lag1": "Chuva do mês anterior",
       "temp_media": "Temperatura do mês", "temp_media_lag1": "Temperatura do mês anterior",
       "dias_chuva_forte": "Dias de chuva forte (≥20 mm)",
       "dias_chuva_forte_lag1": "Dias de chuva forte, mês anterior"}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "text.color": TXT,
    "axes.edgecolor": GRADE, "axes.labelcolor": TXT2, "axes.grid": True,
    "grid.color": GRADE, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "xtick.color": TXT2, "ytick.color": TXT2, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False, "figure.dpi": 150,
    "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlelocation": "left",
})


def nota(fig, texto):
    fig.text(0.01, 0.01, texto, fontsize=7, color=TXT2, ha="left", va="bottom", wrap=True)


def serie():
    d = pd.read_csv(os.path.join(SAIDA, "natal_mensal.csv"), dtype={"mes": str})
    d["data"] = pd.PeriodIndex(d["mes"], freq="M").to_timestamp()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 5.2), sharex=True,
                                 gridspec_kw={"height_ratios": [3, 2]})
    for y in ["sim_agressoes", "sinesp_cvli"]:
        a1.plot(d["data"], d[y], color=COR[y], lw=2, label=NOME[y])
    a1.set_title("Mortes violentas por mês em Natal, 2020–2026")
    a1.set_ylabel("vítimas / óbitos")
    a1.set_ylim(bottom=0)
    a1.legend(loc="upper right", ncols=2)
    a2.plot(d["data"], d["temp_media"], color=VERDE_AGUA, lw=2)
    a2.set_title("Temperatura média mensal (°C)")
    for a in (a1, a2):
        a.axvspan(pd.Timestamp("2026-01-01"), d["data"].max() + pd.Timedelta(days=31),
                  color="#f2f2f2", zorder=0, lw=0)
    a1.text(pd.Timestamp("2026-01-15"), a1.get_ylim()[1] * 0.04, "2026: preliminar",
            fontsize=7, color=TXT2)
    nota(fig, "Fontes: Sinesp/MJSP (vítimas de CVLI), SIM/DataSUS (óbitos por agressão, local de "
              "ocorrência), Open-Meteo/ERA5 (ponto -5,795; -35,209).")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(os.path.join(FIG, "1_serie_mensal.png"))
    plt.close(fig)


def forest():
    t = pd.read_csv(os.path.join(SAIDA, "resultado_poisson.csv"))
    t = t[(t["modelo"] == "poisson") & (t["tipo"].isin(["principal", "defasagem"]))]
    t = t[~((t["tipo"] == "defasagem") & ~t["variavel"].str.endswith("_lag1"))]
    # converte IC de "por unidade" para "por +1 DP de anomalia": mesmo expoente
    k = np.log(t["rr_por_dp_anomalia"]) / np.log(t["rr"])
    t = t.assign(lo=t["ic95_inf"] ** k, hi=t["ic95_sup"] ** k, rrd=t["rr_por_dp_anomalia"])
    ordem = ["temp_media", "temp_media_lag1", "chuva_mm", "chuva_mm_lag1",
             "dias_chuva_forte", "dias_chuva_forte_lag1"]
    fig, ax = plt.subplots(figsize=(8, 4.4))
    passo = 0.18
    for j, y in enumerate(["sinesp_cvli", "sim_agressoes"]):
        s = t[t["desfecho"] == y].set_index("variavel").loc[ordem]
        pos = np.arange(len(ordem)) + (-passo if j == 0 else passo)
        ax.hlines(pos, s["lo"], s["hi"], color=COR[y], lw=2)
        ax.plot(s["rrd"], pos, "o", ms=6, color=COR[y], mec="white", mew=1.2, label=NOME[y])
    ax.axvline(1, color=TXT2, lw=1)
    ax.set_yticks(np.arange(len(ordem)), [VAR[v] for v in ordem])
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Razão de taxas por +1 DP da anomalia (IC 95%)")
    ax.set_title("Clima e mortes violentas: razão de taxas por variável climática")
    ax.legend(loc="lower right")
    nota(fig, "Poisson com efeitos fixos de ano e mês, Covid, Carnaval; erros HAC; 2020–2025, n = 72."
              "\nVariáveis do mês anterior estimadas junto com a do mês. 1 DP de anomalia ≈ 0,23 °C, 44 mm, 1 dia.")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(os.path.join(FIG, "2_rr_forest.png"))
    plt.close(fig)


def estimado():
    p = pd.read_csv(os.path.join(SAIDA, "resultado_previsao_mensal.csv"), dtype={"mes": str})
    r = pd.read_csv(os.path.join(SAIDA, "resultado_previsao.csv"))
    p["data"] = pd.PeriodIndex(p["mes"], freq="M").to_timestamp()
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True)
    for ax, y in zip(axs, ["sinesp_cvli", "sim_agressoes"]):
        s = p[p["desfecho"] == y]
        ax.plot(s["data"], s["prev_sem_clima"], color=TXT2, lw=2, ls="--", label="Estimado sem clima")
        ax.plot(s["data"], s["prev_com_clima"], color=COR[y], lw=2, label="Estimado com clima")
        ax.plot(s["data"], s["observado"], "o", ms=5, color=TXT, mec="white", mew=1, label="Observado")
        ax.axvline(pd.Timestamp("2025-12-16"), color=GRADE, lw=1)
        rr = r[r["desfecho"] == y].set_index("janela")
        txt = " · ".join(f"{j[:4]}: EMA {v.mae_sem_clima:.1f} → {v.mae_com_clima:.1f}"
                         for j, v in rr.iterrows())
        ax.set_title(NOME[y], pad=16)
        ax.text(0, 1.005, txt, transform=ax.transAxes, va="bottom", fontsize=7.5, color=TXT2)
        ax.set_ylim(bottom=0)
        ax.tick_params(axis="x", labelrotation=0)
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%m/%y"))
    axs[0].set_ylabel("vítimas / óbitos por mês")
    axs[1].legend(loc="lower right", fontsize=7.5)
    fig.suptitle("Observado e estimado por mês, 2025–2026", x=0.01, ha="left",
                 fontweight="bold", fontsize=10)
    nota(fig, "2025: modelo treinado em 2020–2024. 2026: treinado em 2020–2025. Usa o clima observado "
              "no mês\n(estimativa contemporânea). EMA = erro médio absoluto, sem clima → com clima.")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(os.path.join(FIG, "3_estimado_observado.png"))
    plt.close(fig)


def main():
    os.makedirs(FIG, exist_ok=True)
    serie()
    forest()
    estimado()
    print(f"figuras em {FIG}")


if __name__ == "__main__":
    main()
