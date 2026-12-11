"""Previsões do modelo de machine learning a partir de dados/modelo.json.

O gradient boosting foi treinado com o clima aditivo (scripts/ml_modelo.py), então
a previsão é uma soma exata de tabelas e curvas:

  log(mortes esperadas) = base[cidade][mês] + dia da semana + feriado
                          + f(anomalia de temperatura) + f(chuva) + f(lua)

e o perfil de cada morte é um softmax da mesma soma, por categoria.
"""
import json
import math
import os
import unicodedata

DADOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados")

FASES = {"nova": 0.0, "crescente": 0.5, "cheia": 1.0, "minguante": 0.5}
DIAS = ["seg", "ter", "qua", "qui", "sex", "sab", "dom"]
DIAS_NOME = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
             "sexta-feira", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]


def sem_acento(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return s.strip().lower()


def interp(xs, ys, v):
    """Interpolação linear, constante fora da grade (como numpy.interp)."""
    if v <= xs[0]:
        return ys[0]
    if v >= xs[-1]:
        return ys[-1]
    i = 1
    while xs[i] < v:
        i += 1
    t = (v - xs[i - 1]) / (xs[i] - xs[i - 1])
    return ys[i - 1] + t * (ys[i] - ys[i - 1])


class Modelo:
    def __init__(self, pasta=DADOS):
        with open(os.path.join(pasta, "modelo.json"), encoding="utf-8") as f:
            self.m = json.load(f)
        with open(os.path.join(pasta, "data.json"), encoding="utf-8") as f:
            self.dados = json.load(f)
        self.cidades = self.m["cidades"]
        self.K = self.m["contagem"]
        self.P = self.m["perfil"]
        self.por_cod = {c["cod"]: i for i, c in enumerate(self.cidades)}
        self.por_nome = {sem_acento(c["nome"]): i for i, c in enumerate(self.cidades)}
        # médias usadas para definir um "dia típico" da cidade no mês
        self.media_dow = sum(math.exp(v) for v in self.K["dow"]) / 7
        self.media_lua = sum(self._f_lua(x) for x in (0.0, 0.5, 1.0, 0.5)) / 4

    # ---------- entradas ----------
    def achar_cidade(self, cidade):
        c = str(cidade).strip()
        if c in self.por_cod:
            return self.por_cod[c]
        if len(c) == 7 and c[:6] in self.por_cod:  # código IBGE com dígito verificador
            return self.por_cod[c[:6]]
        return self.por_nome.get(sem_acento(c))

    @staticmethod
    def ler_lua(lua):
        s = sem_acento(lua)
        if s in FASES:
            return s, FASES[s]
        x = float(s)
        if not 0 <= x <= 1:
            raise ValueError("lua deve ser nova, crescente, cheia, minguante ou um número de 0 a 1")
        return None, x

    @staticmethod
    def ler_dia(dia):
        s = sem_acento(dia)[:3]
        if s in DIAS:
            return DIAS.index(s)
        n = int(s)
        if not 0 <= n <= 6:
            raise ValueError("dia deve ser seg, ter, qua, qui, sex, sab, dom ou 0 (segunda) a 6 (domingo)")
        return n

    # ---------- partes do modelo ----------
    def _f_lua(self, x):
        return math.exp(interp(self.K["lua"]["x"], self.K["lua"]["f"], x))

    def _perfil(self, i, mes, dow, fer, anom, chuva, lua):
        out = {}
        for chave, p in self.P.items():
            k = len(p["rotulos"])
            lg = []
            for j in range(k):
                col = lambda tab: [linha[j] for linha in tab]
                lg.append(p["intercepto"][j] + p["cidade"][i][j] + p["mes"][mes][j]
                          + p["dow"][dow][j] + p["feriado"][fer][j]
                          + interp(p["anom"]["x"], col(p["anom"]["f"]), anom)
                          + interp(p["chuva_mm"]["x"], col(p["chuva_mm"]["f"]), chuva)
                          + interp(p["lua"]["x"], col(p["lua"]["f"]), lua))
            mx = max(lg)
            e = [math.exp(v - mx) for v in lg]
            t = sum(e)
            probs = [{"rotulo": r, "probabilidade": round(v / t, 4)} for r, v in zip(p["rotulos"], e)]
            out[chave] = {
                "titulo": p["titulo"],
                "mais_provavel": max(probs, key=lambda d: d["probabilidade"])["rotulo"],
                "probabilidades": probs,
            }
        return out

    # ---------- previsão ----------
    def prever(self, cidade, mes, temperatura=None, chuva_mm=0.0, lua="cheia", dia="seg", feriado=False):
        i = self.achar_cidade(cidade)
        if i is None:
            raise LookupError(f"cidade não encontrada: {cidade}")
        if not 1 <= int(mes) <= 12:
            raise ValueError("mes deve ser de 1 a 12")
        m0 = int(mes) - 1
        c = self.cidades[i]
        normal = c["normal"][m0]
        temp = normal if temperatura is None else float(temperatura)
        anom = temp - normal
        chuva = max(0.0, float(chuva_mm))
        fase, ilum = self.ler_lua(lua)
        dow = self.ler_dia(dia)
        fer = 1 if feriado else 0
        K = self.K

        f_dia = math.exp(K["dow"][dow])
        f_fer = math.exp(K["feriado"][fer])
        f_temp = math.exp(interp(K["anom"]["x"], K["anom"]["f"], anom))
        f_chuva = math.exp(interp(K["chuva_mm"]["x"], K["chuva_mm"]["f"], chuva))
        f_lua = self._f_lua(ilum)
        base = math.exp(K["base"][i][m0])
        lam = base * f_dia * f_fer * f_temp * f_chuva * f_lua
        tipico = base * self.media_dow * self.media_lua

        def sinal(v, casas=1, un=" °C"):
            return "normal" if abs(v) < 0.25 else f"{'+' if v > 0 else '−'}{abs(v):.{casas}f}{un}".replace(".", ",")

        fatores = [
            {"fator": "dia", "descricao": "Dia: " + DIAS_NOME[dow], "multiplicador": round(f_dia / self.media_dow, 4)},
            {"fator": "temperatura", "descricao": "Temperatura: " + sinal(anom), "multiplicador": round(f_temp, 4)},
            {"fator": "chuva", "descricao": "Chuva: " + (f"{chuva:.0f} mm" if chuva else "nenhuma"), "multiplicador": round(f_chuva, 4)},
            {"fator": "lua", "descricao": "Lua " + (fase or f"{ilum:.0%} iluminada"), "multiplicador": round(f_lua / self.media_lua, 4)},
            {"fator": "feriado", "descricao": "Feriado: " + ("sim" if fer else "não"), "multiplicador": round(f_fer, 4)},
        ]
        return {
            "cidade": {k: c[k] for k in ("cod", "nome", "pop", "clima", "tamanho")},
            "entrada": {
                "mes": m0 + 1, "mes_nome": MESES[m0], "temperatura": round(temp, 2),
                "temperatura_normal": normal, "anomalia": round(anom, 2),
                "faixa_temperatura": [c["tmin"][m0], c["tmax"][m0]],
                "chuva_mm": chuva, "lua": fase, "iluminacao_lua": ilum,
                "dia": DIAS[dow], "dia_nome": DIAS_NOME[dow], "feriado": bool(fer),
            },
            "mortes_esperadas": round(lam, 4),
            "chance_ao_menos_uma": round(1 - math.exp(-lam), 4),
            "mortes_30_dias": round(lam * 30, 2),
            "dia_tipico": round(tipico, 4),
            "variacao_vs_tipico": round(lam / tipico - 1, 4),
            "media_real_dia": {"ano_ref": self.m["ano_ref"], "valor": c.get("media_ref"), "periodo_todo": c["media_dia"]},
            "fatores": fatores,
            "perfil": self._perfil(i, m0, dow, fer, anom, chuva, ilum),
            "aviso": "Risco médio de um dia com essas condições, não a previsão de um dia específico. "
                     "O clima muda o resultado em poucos por cento; cidade e dia da semana pesam muito mais.",
        }

    # ---------- modo El Niño ----------
    CENARIOS = ("normal", "2015-16", "2023-24", "ambos", "previsao")

    def el_nino(self, cidade, cenario="previsao", delta_t=1.0, fator_chuva=0.7):
        """Mortes esperadas na temporada dez/2026-mar/2027 com o clima de um cenário, contra um verão normal.

        normal: clima de 2010-2025.  2015-16 / 2023-24 / ambos: repete os dias reais (temperatura, chuva
        e umidade) dessas temporadas de El Niño na cidade.  previsao: todos os dias do verão normal com
        +delta_t °C na máxima e a chuva multiplicada por fator_chuva. O Painel El Niño (nov/2026) só diz
        "temperatura acima da média" e "chuva abaixo da média em áreas do Nordeste", sem números; os
        padrões (+1 °C, perto do que 2023-24 trouxe a Natal, e 30% menos chuva) são suposições."""
        E = self.m.get("el_nino")
        if not E:
            raise LookupError("o modelo publicado não tem o modo El Niño")
        i = self.achar_cidade(cidade)
        if i is None:
            raise LookupError(f"cidade não encontrada: {cidade}")
        if cenario not in self.CENARIOS:
            raise ValueError("cenario deve ser " + ", ".join(self.CENARIOS))
        c, G, ce = self.cidades[i], E["grades"], E["cidades"][i]
        nor = ce["normal"]
        dt = 1.0 if delta_t is None else float(delta_t)
        fc = 0.7 if fator_chuva is None else float(fator_chuva)
        if not G["delta_t"][0] <= dt <= G["delta_t"][-1]:
            raise ValueError(f"delta_t deve ficar entre {G['delta_t'][0]} e {G['delta_t'][-1]} °C")
        if not G["fator_chuva"][0] <= fc <= G["fator_chuva"][-1]:
            raise ValueError(f"fator_chuva deve ficar entre {G['fator_chuva'][0]} e {G['fator_chuva'][-1]}")

        def w_desloc(j, dt_, fc_):
            return interp(G["delta_t"], nor["W_t"][j], dt_) * interp(G["fator_chuva"], nor["W_c"][j], fc_)

        meses = []
        for j, m in enumerate(E["meses"]):
            w0 = w_desloc(j, 0.0, 1.0)
            clima0 = dict(tmax=nor["tmax"][j], tmax_quente=nor["tmax_quente"][j], chuva_mm=nor["chuva"][j], umidade=nor["umid"][j])
            if cenario in ("2015-16", "2023-24", "ambos"):
                h = ce[cenario]
                w = h["W"][j][0] * h["W"][j][1]
                clima1 = dict(tmax=h["tmax"][j], tmax_quente=h["tmax_quente"][j], chuva_mm=h["chuva"][j], umidade=h["umid"][j])
            elif cenario == "normal":
                w, clima1 = w0, dict(clima0)
            else:
                w = w_desloc(j, dt, fc)
                clima1 = dict(tmax=round(nor["tmax"][j] + dt, 1), tmax_quente=round(nor["tmax_quente"][j] + dt, 1),
                              chuva_mm=round(nor["chuva"][j] * fc), umidade=None)
            base = 0.0
            dias = 0
            for mes, dow, fer, lua in E["calendario"]:
                if mes != m:
                    continue
                dias += 1
                base += math.exp(self.K["base"][i][m - 1] + self.K["dow"][dow] + self.K["feriado"][fer]) * self._f_lua(lua)
            meses.append(dict(mes=m, mes_nome=MESES[m - 1], dias=dias, clima_normal=clima0, clima_cenario=clima1,
                              mortes_normal=round(base * w0, 2), mortes_cenario=round(base * w, 2)))
        t0 = sum(x["mortes_normal"] for x in meses)
        t1 = sum(x["mortes_cenario"] for x in meses)
        # segunda estimativa: os RR do case-crossover do RN (calor por °C e chuva por 10 mm/dia)
        ef = {e["variavel"]: e for e in self.dados["rn"]["efeitos"] if e["analise"] == "RN inteiro" and e["grupo"] == "todos"}
        rr_t, rr_c = ef["tmax"]["rr"], ef["chuva_mm"]["rr"]
        t_cc = 0.0
        for x in meses:
            a, b = x["clima_normal"], x["clima_cenario"]
            d_chuva_dia = (b["chuva_mm"] - a["chuva_mm"]) / x["dias"]
            t_cc += x["mortes_normal"] * rr_t ** (b["tmax"] - a["tmax"]) * rr_c ** (d_chuva_dia / 10)
        return {
            "cidade": {k: c[k] for k in ("cod", "nome", "pop", "clima", "tamanho")},
            "cenario": cenario,
            "temporada": E["temporada"],
            "parametros": {"delta_t": dt, "fator_chuva": fc} if cenario == "previsao" else None,
            "mortes_verao_normal": round(t0, 1),
            "mortes_cenario": round(t1, 1),
            "diferenca": round(t1 - t0, 1),
            "variacao": round(t1 / t0 - 1, 4) if t0 else 0.0,
            "pelo_case_crossover": {"rr_tmax_por_grau": rr_t, "rr_chuva_por_10mm": rr_c,
                                    "mortes_cenario": round(t_cc, 1), "diferenca": round(t_cc - t0, 1),
                                    "variacao": round(t_cc / t0 - 1, 4) if t0 else 0.0},
            "meses": meses,
            "el_ninos_anteriores": {h: {"rotulo": E["temporadas"][h]["rotulo"] if h in E["temporadas"] else "média das duas",
                                        "delta_t": ce[h]["delta_t"], "fator_chuva": ce[h]["fator_chuva"],
                                        "delta_umidade": ce[h]["delta_umid"]}
                                    for h in ("2015-16", "2023-24", "ambos")},
            "aviso": "Projeção do risco médio com o modelo treinado em 2010-2025, mantendo o nível de violência de 2025. "
                     "O clima explica uma parte pequena das mortes; mudanças sociais e na segurança pública pesam mais. "
                     "A umidade é mostrada, mas não muda a previsão: no RN o dia seco é o dia quente e sem chuva, "
                     "e testada à parte ela não melhorou o modelo.",
        }
