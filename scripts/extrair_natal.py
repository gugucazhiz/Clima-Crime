"""Extrai as linhas de Natal/RN de todos os BancoVDE*.xlsx do Sinesp.

Lê em streaming (openpyxl read_only), porque cada planilha tem ~700 mil linhas.
Guarda todos os eventos (sem filtrar o tipo) em saida/sinesp_natal_bruto.csv;
a escolha dos eventos que compõem o CVLI é feita em juntar_bases.py.
"""
import csv
import glob
import os
import sys

import openpyxl

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "SINEP")
SAIDA = os.path.join(RAIZ, "saida", "sinesp_natal_bruto.csv")


def main():
    os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
    arquivos = sorted(glob.glob(os.path.join(PASTA, "*.xlsx")))
    if not arquivos:
        sys.exit(f"nenhum .xlsx em {PASTA}")
    with open(SAIDA, "w", newline="", encoding="utf-8") as fo:
        w = None
        for arq in arquivos:
            wb = openpyxl.load_workbook(arq, read_only=True)
            n = 0
            for ws in wb.worksheets:
                linhas = ws.iter_rows(values_only=True)
                cab = [str(c).strip().lower() for c in next(linhas)]
                iuf, imun = cab.index("uf"), cab.index("municipio")
                if w is None:
                    w = csv.writer(fo)
                    w.writerow(["arquivo"] + cab)
                for r in linhas:
                    if r[iuf] == "RN" and str(r[imun]).strip().upper() == "NATAL":
                        r = list(r)
                        d = r[cab.index("data_referencia")]
                        if hasattr(d, "strftime"):
                            r[cab.index("data_referencia")] = d.strftime("%Y-%m-%d")
                        w.writerow([os.path.basename(arq)] + r)
                        n += 1
            wb.close()
            print(f"{os.path.basename(arq)}: {n} linhas de Natal", flush=True)


if __name__ == "__main__":
    main()
