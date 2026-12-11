"""API do projeto Calor, chuva e mortes.

Serve os resultados do estudo e as previsões do modelo de machine learning.
Documentação interativa em /docs.

Rodar localmente:  uvicorn main:app --reload   (dentro da pasta api/)
"""
import os

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from modelo import Modelo

M = Modelo()
D = M.dados

app = FastAPI(
    title="Calor, chuva e mortes — API",
    description=(
        "Mortes por agressão e clima nos 167 municípios do Rio Grande do Norte, 2010–2025 "
        "(SIM/DataSUS, NASA POWER, Open-Meteo, IBGE). Trabalho de Fundamentos e Técnicas em "
        "Ciência de Dados: Gustavo Martins, Kayron e Gustavo Guedes; professor Josenalde."
    ),
    version="1.0.0",
)

origens = [o.strip() for o in os.environ.get("ORIGENS_PERMITIDAS", "*").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origens, allow_methods=["GET"], allow_headers=["*"])
app.add_middleware(GZipMiddleware, minimum_size=1000)

CACHE = "public, max-age=3600"


@app.get("/", include_in_schema=False)
def raiz():
    return {
        "api": app.title,
        "documentacao": "/docs",
        "rotas": ["/api/cidades", "/api/cidades/{cidade}", "/api/previsao", "/api/resultados/resumo",
                  "/api/resultados/efeitos", "/api/resultados/municipios", "/api/resultados/natal",
                  "/api/modelo/validacao", "/api/el-nino"],
    }


@app.get("/saude", include_in_schema=False)
def saude():
    return {"ok": True}


# ---------------- cidades e previsão ----------------

@app.get("/api/cidades", tags=["simulador"], summary="Municípios do RN com população e clima normal")
def cidades(response: Response):
    """Para cada município: população média, óbitos e taxa por 100 mil hab./ano em 2010–2025,
    tipo de clima, e por mês a temperatura máxima normal e a faixa observada (°C, corrigidas pela altitude)."""
    response.headers["Cache-Control"] = CACHE
    return [{k: c[k] for k in ("cod", "nome", "pop", "obitos", "taxa", "clima", "tamanho",
                               "altitude", "media_dia", "media_ref", "normal", "tmin", "tmax",
                               "umid_normal", "umid_min", "umid_max") if k in c}
            for c in sorted(M.cidades, key=lambda c: c["nome"])]


@app.get("/api/cidades/{cidade}", tags=["simulador"], summary="Um município, pelo código IBGE ou pelo nome")
def cidade(cidade: str, response: Response):
    i = M.achar_cidade(cidade)
    if i is None:
        raise HTTPException(404, f"cidade não encontrada: {cidade}")
    response.headers["Cache-Control"] = CACHE
    return M.cidades[i]


@app.get("/api/previsao", tags=["simulador"], summary="Mortes esperadas e perfil mais provável num dia")
def previsao(
    cidade: str = Query("Natal", description="Nome (Natal, Mossoró…) ou código IBGE (240810)"),
    mes: int = Query(..., ge=1, le=12, description="Mês, 1 a 12"),
    temperatura: float | None = Query(None, ge=10, le=50, description="Temperatura máxima do dia em °C. Vazio = normal do mês na cidade"),
    chuva: float = Query(0, ge=0, le=300, description="Chuva no dia, em mm"),
    lua: str = Query("cheia", description="nova, crescente, cheia, minguante, ou iluminação de 0 a 1"),
    dia: str = Query("seg", description="seg, ter, qua, qui, sex, sab, dom, ou 0 (segunda) a 6 (domingo)"),
    feriado: bool = Query(False, description="O dia é feriado?"),
):
    """Usa o modelo de gradient boosting treinado com 2010–2025. Retorna as mortes esperadas no dia,
    a chance de ao menos uma morte, o total em 30 dias, a contribuição de cada fator em relação a
    um dia típico da cidade no mês e as probabilidades de meio, local, horário, sexo e idade da vítima."""
    try:
        return M.prever(cidade, mes, temperatura, chuva, lua, dia, feriado)
    except LookupError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(422, str(e))


PAINEL = "https://www.gov.br/inpe/pt-br/assuntos/ultimas-noticias/painel-el-nino-2026-2027-sexto-boletim-sobre-o-monitoramento-do-fenomeno-no-brasil-e-publicado/painel-el-nino-6-edicao.pdf"
# conferido no 6º boletim do Painel El Niño (nov/2026) em 10/12/2026; as linhas não verificadas
# vieram de notícias que não conseguimos ler (paywall/bloqueio) e ficam marcadas como tal
FONTES_EL_NINO = [
    {"fonte": "Painel El Niño, 6º boletim (INMET, INPE, ANA, Cemaden, SGB, Sedec, Censipam), nov/2026",
     "horizonte": "dez/2026–fev/2027",
     "previsao": "Alta probabilidade de chuva abaixo da média em áreas do Nordeste e temperatura acima "
                 "da média em grande parte do país. Seca deve se agravar no Nordeste. El Niño deve "
                 "persistir pelo menos até mar–mai/2027.",
     "verificado": True, "link": PAINEL},
    {"fonte": "CPC/NOAA, citado no mesmo boletim", "horizonte": "dez/2026–fev/2027",
     "previsao": "79% de probabilidade de El Niño muito forte; somando os centros mundiais, 79% muito "
                 "forte e 19% forte (98% forte ou muito forte) e 100% de haver El Niño.",
     "verificado": True, "link": PAINEL},
    {"fonte": "INMET, alerta vermelho de onda de calor (via O Globo)", "horizonte": "dez/2026",
     "previsao": "Segundo o título da reportagem, temperaturas de até 41 °C. Regiões e período não "
                 "verificados; o número “+2 °C acima da média no PI, MA e BA” não foi confirmado.",
     "verificado": False, "link": "https://oglobo.globo.com/blogs/clima-extremo/post/2026/12/inmet-emite-alerta-vermelho-de-onda-de-calor-saiba-onde-as-temperaturas-podem-chegar-a-41c.ghtml"},
    {"fonte": "Emparn, meteorologista Gilmar Bistrot (Novo Notícias, 16/11/2026)", "horizonte": "dez/2026–mar/2027",
     "previsao": "Calor acima da média no RN de dezembro a março. No interior (Seridó, Vale do Açu, Alto Oeste, "
                 "Chapada do Apodi), possíveis recordes de 39 a 41 °C e até 42 °C em alguns pontos, sem vários "
                 "dias seguidos de calor extremo. No litoral e em Natal, calor acima da média com alívio das chuvas. "
                 "Menos umidade no interior e risco de seca na estação chuvosa de fev–mai/2027. Sem números de chuva.",
     "verificado": True, "link": "https://novonoticias.com.br/el-nino-deve-intensificar-calor-no-rn-e-temperaturas-podem-chegar-a-42c-no-interior/"},
]


@app.get("/api/el-nino", tags=["el niño"], summary="Temporada dez/2026–mar/2027 num cenário de El Niño")
def el_nino(
    cidade: str = Query("Natal", description="Nome ou código IBGE"),
    cenario: str = Query("previsao", description="normal, 2015-16, 2023-24, ambos (os dois El Niños juntos) ou previsao"),
    delta_t: float = Query(1.0, ge=0, le=4, description="previsao: °C acima do normal na máxima (padrão +1, perto do que 2023-24 trouxe a Natal; o Painel El Niño só diz \"acima da média\")"),
    fator_chuva: float = Query(0.7, ge=0, le=1.5, description="previsao: chuva x fator (0,7 = 30% abaixo do normal, uma suposição)"),
):
    """Mortes esperadas na temporada com o clima do cenário, contra o mesmo período com clima normal.
    Os cenários 2015-16 e 2023-24 repetem os dias reais (temperatura, chuva e umidade) dessas temporadas
    de El Niño em cada cidade. O cenário previsao usa o verão normal com +delta_t °C e a chuva x fator_chuva."""
    try:
        r = M.el_nino(cidade, cenario, delta_t, fator_chuva)
    except LookupError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(422, str(e))
    r["fontes_previsao"] = FONTES_EL_NINO
    return r


# ---------------- resultados do estudo ----------------

def _rn(grupo="todos", variavel="tmax", analise="RN inteiro"):
    return next(e for e in D["rn"]["efeitos"]
                if e["analise"] == analise and e["grupo"] == grupo and e["variavel"] == variavel)


@app.get("/api/resultados/resumo", tags=["resultados"], summary="Os números principais do estudo")
def resumo(response: Response):
    response.headers["Cache-Control"] = CACHE
    lua = next(e for e in D["diario"]["efeitos"] if e["var"] == "lua")
    return {
        "calor_rn": _rn(),
        "chuva_rn": _rn(variavel="chuva_mm"),
        "lua_natal": lua,
        "ml_ganho_clima_pct": M.m["validacao"]["ganho_clima_pct"],
        "obitos_total": M.m["obitos_total"],
        "periodo": M.m["periodo"],
    }


@app.get("/api/resultados/efeitos", tags=["resultados"], summary="Razões de taxas (RR) com IC 95%")
def efeitos(response: Response):
    """Case-crossover estratificado no tempo.
    rn: 167 municípios, por tamanho e clima local. natal: temperatura, chuva, lua e feriado em Natal.
    periodos: efeito do calor em Natal por período. tipos: por meio, local e sexo da vítima."""
    response.headers["Cache-Control"] = CACHE
    return {"rn": D["rn"]["efeitos"], "natal": D["diario"]["efeitos"],
            "periodos": D["diario_periodos"], "tipos": D["diario_tipos"], "mensal": D["efeitos"]}


@app.get("/api/resultados/municipios", tags=["resultados"], summary="Taxas por município")
def municipios(response: Response):
    """Óbitos por agressão no local, 2010–2025, população média, taxa por 100 mil hab./ano,
    temperatura máxima média e grupo de clima de cada município."""
    response.headers["Cache-Control"] = CACHE
    return D["rn"]["municipios"]


@app.get("/api/resultados/natal", tags=["resultados"], summary="Séries de Natal")
def natal(response: Response):
    """serie_mensal: mortes violentas por mês no Sinesp e no SIM (2020–2026), com clima.
    hora e semana: óbitos por hora do dia e por dia da semana (seg a dom), 2010–2025."""
    response.headers["Cache-Control"] = CACHE
    d = D["diario"]
    return {"serie_mensal": D["serie"], "hora": d["hora"], "semana": d["semana"],
            "inicio": d["inicio"], "fim": d["fim"], "obitos_no_local": d["no_local"]}


@app.get("/api/modelo/validacao", tags=["modelo"], summary="Desempenho do modelo fora da amostra")
def validacao(response: Response):
    """Treino em 2010–2022, teste em 2023–2025. Desvio de Poisson para a contagem e log-loss
    para o perfil, com e sem clima, contra uma referência simples."""
    response.headers["Cache-Control"] = CACHE
    return M.m["validacao"]
