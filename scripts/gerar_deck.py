"""Gera os arquivos do deck de slides (project/...) a partir de web/data.json e web/modelo.json.

Uso: python scripts/gerar_deck.py <pasta de saída>
Depois publique project/deck.json, project/deck.css e project/slides/*.html no artifact do deck.
"""
import json, math, os, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = sys.argv[1]
DATA = json.load(open(os.path.join(RAIZ, "web", "data.json")))
MODELO = json.load(open(os.path.join(RAIZ, "web", "modelo.json")))
URL_PAGINA = "https://claude.ai/artifact/3Qe6vN5gquzMixeSHggSxs"
sys.path.insert(0, os.path.join(RAIZ, "api"))
from modelo import Modelo  # noqa: E402  (mesma conta da API, para o slide do El Niño)
MO = Modelo(os.path.join(RAIZ, "web"))
URL_PAINEL = ("https://www.gov.br/inpe/pt-br/assuntos/ultimas-noticias/painel-el-nino-2026-2027-sexto-boletim-"
              "sobre-o-monitoramento-do-fenomeno-no-brasil-e-publicado/painel-el-nino-6-edicao.pdf")
URL_NN = "https://novonoticias.com.br/el-nino-deve-intensificar-calor-no-rn-e-temperaturas-podem-chegar-a-42c-no-interior/"


def milhar(n):
    return f"{int(round(n)):,}".replace(",", ".")
P = os.path.join(ROOT, "project")
os.makedirs(os.path.join(P, "slides"), exist_ok=True)

RED, RED_D, INK, MID, PALE = "#FF4545", "#D42F2F", "#141414", "#4A4A4A", "#BDBDBD"
LIGHT = "#F4F4F2"

def br(x, nd=2):
    return f"{x:.{nd}f}".replace(".", ",")

def pfmt(p):
    return "p < 0,001" if p < 0.001 else f"p = {br(p, 3 if p < 0.01 else 2)}"

def w(name, html):
    open(os.path.join(P, "slides", name + ".html"), "w").write(html.strip() + "\n")

def pnum(n, light=False):
    return f'<p class="pnum{" pnum-l" if light else ""}">{n}</p>'

# ---------------------------------------------------------------- index + css
# "serie" e "previsao" foram tirados do deck pelo grupo em 10/12/2026 (ainda são gerados, mas não entram)
order = ["capa", "pergunta", "dados", "fontes", "metodos", "mensal",
         "diario", "periodos", "horario", "rn", "destaque", "taxas", "ml", "elnino", "limites", "referencias", "conclusao"]
deck = {
    "v": 5,
    "attachments": {},
    "createdOnFiles": {"v": 1, "at": "2026-12-10T22:50:07Z"},
    "lists": "css",
    "format": {"v": 1, "shared": ["project/deck.css"]},
    "title": "Clima e mortes violentas em Natal",
    "cover": "capa",
    "order": order,
    "sections": {
        "s1": {"description": "Abertura: a pergunta e os autores.", "start": "capa"},
        "s2": {"description": "Dados: três fontes de mortes e uma de clima, e como elas se comparam.", "start": "dados"},
        "s3": {"description": "Métodos: Poisson mensal, previsão fora da amostra, case-crossover diário e machine learning.", "start": "metodos"},
        "s4": {"description": "Resultados em Natal: efeito do calor pequeno e instável entre períodos; chuva e lua sem efeito.", "start": "mensal"},
        "s6": {"description": "RN inteiro: +3% por grau, igual em cidades grandes e pequenas; o nível de violência vem do tamanho da cidade.", "start": "rn"},
        "s7": {"description": "Machine learning: o simulador da página web.", "start": "ml"},
        "s8": {"description": "El Niño 2026–27: o que dizem as previsões e o que o modelo projeta.", "start": "elnino"},
        "s5": {"description": "Limitações, fontes e conclusões.", "start": "limites"},
    },
    "faces": {
        "anton": {"family": "Anton", "href": "https://fonts.googleapis.com/css2?family=Anton&display=swap"},
        "saira": {"family": "Saira", "href": "https://fonts.googleapis.com/css2?family=Saira:wght@300..700&display=swap"},
    },
    "designSystems": [],
}
# mesmo formato que o editor de slides grava ("v" primeiro, o resto em ordem alfabética), para
# que republicar não pareça desfazer edições feitas na página
_d = json.loads(json.dumps(deck, sort_keys=True))
open(os.path.join(P, "deck.json"), "w").write(
    json.dumps({"v": _d.pop("v"), **_d}, indent=2, ensure_ascii=False) + "\n")

css = f"""
section {{ padding:128px; font-family:'Saira', Arial, sans-serif; font-weight:300; color:#D6D6D6; }}
.bg-dark {{ background:radial-gradient(ellipse 90% 80% at 60% 35%, #3A3A3A 0%, #262626 55%, #1A1A1A 100%); }}
.bg-black {{ background:#0E0E0E; }}
.bg-light {{ background:{LIGHT}; color:#3A3A3A; }}
.bg-red {{ background:{RED}; color:{INK}; }}
h1, h2 {{ font-family:'Anton', Impact, sans-serif; font-weight:400; text-transform:uppercase; color:{RED}; margin:0; line-height:0.98; letter-spacing:0.5px; }}
h1 {{ font-size:220px; }}
h2 {{ font-size:150px; }}
h3 {{ font-family:'Saira', Arial, sans-serif; font-weight:700; font-size:36px; margin:0; color:#EDEDED; }}
.bg-light h3 {{ color:{INK}; }}
p {{ font-size:30px; line-height:1.45; margin:0; }}
.lead {{ font-size:36px; line-height:1.4; }}
.small {{ font-size:24px; line-height:1.4; }}
.muted {{ color:#9A9A9A; }}
.bg-light .muted {{ color:#666666; }}
.eyebrow {{ font-size:30px; letter-spacing:2px; text-transform:uppercase; color:#E6E6E6; }}
.pnum {{ position:absolute; right:72px; bottom:64px; width:80px; text-align:right; font-family:'Saira', Arial, sans-serif; font-weight:700; font-size:24px; color:{RED}; }}
.bg-light .pnum, .pnum-l {{ color:{RED_D}; }}
.note {{ position:absolute; left:128px; bottom:64px; width:1500px; font-size:24px; color:#8C8C8C; }}
.bg-light .note {{ color:#666666; }}
.split {{ display:flex; gap:96px; align-items:center; }}
.num-big {{ font-family:'Anton', Impact, sans-serif; font-size:120px; line-height:1; color:{RED}; }}
.num-lbl {{ margin-top:12px; font-size:26px; line-height:1.35; color:#CFCFCF; }}
.rows {{ display:flex; flex-direction:column; gap:44px; }}
.row {{ display:flex; gap:40px; align-items:flex-start; }}
.idx {{ font-family:'Saira', Arial, sans-serif; font-weight:400; font-size:36px; color:#E6E6E6; width:60px; flex:none; }}
.tag {{ width:330px; flex:none; border:2px solid #3A3A3A; padding:14px 20px; font-weight:700; font-size:26px; color:{RED}; letter-spacing:1px; text-transform:uppercase; }}
.row p {{ font-size:28px; line-height:1.45; color:#D6D6D6; }}
.row b {{ color:#F2F2F2; font-weight:700; }}
table {{ border-collapse:collapse; width:100%; }}
th {{ font-weight:700; font-size:26px; text-align:left; padding:18px 20px; border-bottom:3px solid {INK}; color:{INK}; }}
td {{ font-size:28px; padding:18px 20px; border-bottom:1px solid #CFCFCF; color:#3A3A3A; }}
td.n, th.n {{ text-align:right; }}
.ml-num .num-big {{ font-size:88px; }}
.rise {{ animation:rise 0.7s ease-out both; }}
.d1 {{ animation-delay:0.15s; }}
.d2 {{ animation-delay:0.3s; }}
.d3 {{ animation-delay:0.45s; }}
@keyframes rise {{ from {{ opacity:0; transform:translateY(24px); }} }}
"""
open(os.path.join(P, "deck.css"), "w").write(css.strip() + "\n")

# ---------------------------------------------------------------- 1 capa
serie = DATA["serie"]
def poly(vals, x0, x1, y0, y1, vmax):
    pts = []
    n = len(vals)
    for i, v in enumerate(vals):
        if v is None:
            continue
        x = x0 + (x1 - x0) * i / (n - 1)
        y = y0 - (y0 - y1) * v / vmax
        pts.append(f"{x:.1f},{y:.1f}")
    return " ".join(pts)

bg = poly([s["sim"] for s in serie], 0, 1920, 1070, 860, 40)
bg2 = poly([s["sinesp"] for s in serie], 0, 1920, 1070, 860, 40)
w("capa", f"""
<section id="capa" class="bg-dark" data-transition="fade" style="padding:0">
<svg aria-label="Linhas decorativas: mortes violentas por mês em Natal, 2020 a 2026" width="1920" height="1080" viewBox="0 0 1920 1080" style="position:absolute;left:0;top:0;width:1920px;height:1080px">
<polyline points="{bg2}" fill="none" stroke="#5A5A5A" stroke-width="3" stroke-linejoin="round"/>
<polyline points="{bg}" fill="none" stroke="#7A2B2B" stroke-width="3" stroke-linejoin="round"/>
</svg>
<p class="eyebrow rise" style="position:absolute;left:128px;top:120px;width:1664px">Fundamentos e Técnicas em Ciência de Dados</p>
<h1 class="rise d1" style="position:absolute;left:128px;top:250px;width:1500px">Calor, chuva<br>e mortes</h1>
<p class="lead rise d2" style="position:absolute;left:128px;top:690px;width:1500px;color:#E6E6E6;text-transform:uppercase;letter-spacing:1px">O clima se associa às mortes violentas em Natal/RN? 2020–2026</p>
<p class="small rise d3" style="position:absolute;left:128px;top:770px;width:1100px;color:#CFCFCF">Gustavo Martins · Kayron · Gustavo Guedes<br><span class="muted">Professor: Josenalde</span></p>
<aside>Apresentação: Gustavo Martins, Kayron e Gustavo Guedes. Disciplina de Fundamentos e Técnicas em Ciência de Dados, professor Josenalde. As linhas ao fundo são a própria série mensal de mortes violentas em Natal.</aside>
</section>""")

# ---------------------------------------------------------------- 2 pergunta
dd = DATA["diario"]
w("pergunta", f"""
<section id="pergunta" class="bg-light" style="padding:0">
<div style="position:absolute;left:112px;top:110px;width:1060px">
<h2 class="rise">A pergunta</h2>
<p class="lead rise d1" style="margin-top:56px;color:{INK};font-weight:400">Dias mais quentes ou mais chuvosos têm mais mortes violentas em Natal e no Rio Grande do Norte?</p>
<p class="rise d2" style="margin-top:40px">A ideia vem de estudos que ligam calor a agressividade e a mais tempo de gente na rua. Testamos isso com dados públicos: mortes registradas pela segurança pública e pela saúde, cruzadas com chuva, temperatura e lua.</p>
<p class="rise d3" style="margin-top:32px">Depois, comparamos cidades grandes e pequenas, quentes e amenas, e treinamos um modelo de previsão.</p>
</div>
<div style="position:absolute;left:1276px;top:0;width:644px;height:1080px;background:#0E0E0E"></div>
<div style="position:absolute;left:1376px;top:200px;width:460px;display:flex;flex-direction:column;gap:64px">
<div class="rise d1"><p class="num-big">{milhar(dd['todos'])}</p><p class="num-lbl">óbitos por agressão em Natal, 2010–2025 (SIM)</p></div>
<div class="rise d2"><p class="num-big">{milhar(MODELO['obitos_total'])}</p><p class="num-lbl">óbitos no RN inteiro, 167 municípios</p></div>
<div class="rise d3"><p class="num-big">16 anos</p><p class="num-lbl">de dados diários, cruzados com o clima de cada dia</p></div>
</div>
{pnum(2)}
<aside>A pergunta central e o tamanho dos dados: {milhar(dd['todos'])} óbitos por agressão em Natal e {milhar(MODELO['obitos_total'])} no estado, de 2010 a 2025, segundo os microdados do SIM.</aside>
</section>""")

# ---------------------------------------------------------------- 3 dados
w("dados", f"""
<section id="dados" class="bg-black" style="padding:0">
<div style="position:absolute;left:0;top:0;width:316px;height:1080px;background:{LIGHT}"></div>
<h2 style="position:absolute;left:-232px;top:470px;width:780px;height:150px;text-align:center;transform:rotate(-90deg)">Os dados</h2>
<div class="rows" style="position:absolute;left:400px;top:120px;width:1440px;gap:36px">
<div class="row rise"><p class="idx">01</p><p class="tag">Sinesp</p><p><b>Vítimas de CVLI</b>, Ministério da Justiça: homicídio, feminicídio, latrocínio e lesão seguida de morte. Mensal, jan/2020–out/2026.</p></div>
<div class="row rise d1"><p class="idx">02</p><p class="tag">SIM · painel</p><p><b>Óbitos por agressão</b> (CID-10 X85–Y09), DataSUS, pelo local de ocorrência. Mensal, jan/2020–jun/2026.</p></div>
<div class="row rise d2"><p class="idx">03</p><p class="tag">SIM · microdados</p><p><b>Um registro por óbito</b>, com data, hora, local, meio e vítima. Todos os municípios do RN, 2010–2025.</p></div>
<div class="row rise d3"><p class="idx">04</p><p class="tag">Clima</p><p><b>Open-Meteo (ERA5)</b> por hora em Natal; <b>NASA POWER</b> por dia nos 167 municípios (máxima, chuva e umidade), com a altitude de cada sede.</p></div>
<div class="row rise d3"><p class="idx">05</p><p class="tag">IBGE</p><p><b>População estimada</b> de cada município por ano, para as taxas por 100 mil habitantes.</p></div>
</div>
{pnum(3)}
<aside>Duas fontes independentes de mortes (segurança pública e saúde), duas de clima e a população do IBGE. Os microdados do SIM permitem descer ao nível do dia e do município.</aside>
</section>""")

# ---------------------------------------------------------------- 4 fontes (barras anuais)
val = DATA["validacao"]
cw, chh = 960, 560
x0, base, top = 40, 620, 120
vmax = 320
gw = (cw - x0) / len(val)
bw = 50
bars = []
for i, r in enumerate(val):
    cx = x0 + gw * i + gw / 2
    for j, (k, col) in enumerate((("sinesp", PALE), ("sim", RED))):
        v = r[k]
        h = (base - top) * v / vmax
        x = cx - bw - 1 + j * (bw + 2)
        y = base - h
        bars.append(f'<path d="M{x:.1f},{base} V{y+4:.1f} Q{x:.1f},{y:.1f} {x+4:.1f},{y:.1f} H{x+bw-4:.1f} Q{x+bw:.1f},{y:.1f} {x+bw:.1f},{y+4:.1f} V{base} Z" fill="{col}"/>')
        bars.append(f'<text x="{x+bw/2:.1f}" y="{y-12:.1f}" text-anchor="middle" font-size="22" fill="#CFCFCF" font-family="Saira">{v}</text>')
    bars.append(f'<text x="{cx:.1f}" y="{base+44}" text-anchor="middle" font-size="24" fill="#B0B0B0" font-family="Saira">{r["ano"]}</text>')
grid = "".join(f'<line x1="{x0}" x2="{cw}" y1="{base-(base-top)*g/vmax:.1f}" y2="{base-(base-top)*g/vmax:.1f}" stroke="#3A3A3A" stroke-width="1"/>' for g in (100, 200, 300))
legend = (f'<rect x="{x0}" y="20" width="22" height="22" rx="3" fill="{PALE}"/><text x="{x0+34}" y="40" font-size="24" fill="#CFCFCF" font-family="Saira">Sinesp (CVLI)</text>'
          f'<rect x="{x0+260}" y="20" width="22" height="22" rx="3" fill="{RED}"/><text x="{x0+294}" y="40" font-size="24" fill="#CFCFCF" font-family="Saira">SIM (agressão)</text>')
w("fontes", f"""
<section id="fontes" class="bg-dark">
<h2 class="rise">As fontes concordam</h2>
<div class="split" style="margin-top:48px;align-items:flex-start">
<svg class="rise d1" aria-label="Barras de mortes por ano em Natal, 2020 a 2025. Sinesp: {', '.join(str(r['sinesp']) for r in val)}. SIM: {', '.join(str(r['sim']) for r in val)}." width="{cw}" height="{chh+120}" viewBox="0 0 {cw} {chh+120}">
{grid}<line x1="{x0}" x2="{cw}" y1="{base}" y2="{base}" stroke="#777" stroke-width="2"/>
{legend}{''.join(bars)}
</svg>
<div style="display:flex;flex-direction:column;gap:56px;width:560px;margin-top:40px">
<div class="rise d2"><p class="num-big">r = 0,87</p><p class="num-lbl">correlação mensal entre Sinesp e SIM, 2020–2025</p></div>
<div class="rise d3"><p class="num-big">+18%</p><p class="num-lbl">o SIM registra, em média, mais mortes que o Sinesp: conta o óbito onde ele ocorre, inclusive em hospitais</p></div>
</div>
</div>
{pnum(4)}
<aside>Mortes por ano nas duas bases. As duas caem de 2020 a 2024 e voltam a subir em 2025. A razão SIM/Sinesp é estável, entre 1,11 e 1,27, o que dá confiança de que medem o mesmo fenômeno.</aside>
</section>""")

# ---------------------------------------------------------------- 5 serie
W, H = 1664, 600
L, R_, T, B = 70, 1500, 30, 520
n = len(serie)
ymax = 40
def X(i): return L + (R_ - L) * i / (n - 1)
def Y(v): return B - (B - T) * v / ymax
def line(key):
    segs, cur = [], []
    for i, s_ in enumerate(serie):
        v = s_[key]
        if v is None:
            if cur: segs.append(cur); cur = []
            continue
        cur.append(f"{X(i):.1f},{Y(v):.1f}")
    if cur: segs.append(cur)
    return segs
g = []
for v in (0, 10, 20, 30, 40):
    g.append(f'<line x1="{L}" x2="{R_}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{"#9A9A9A" if v==0 else "#DADADA"}" stroke-width="{2 if v==0 else 1}"/>')
    g.append(f'<text x="{L-16}" y="{Y(v)+8:.1f}" text-anchor="end" font-size="22" fill="#666" font-family="Saira">{v}</text>')
for yr in range(2020, 2027):
    i = (yr - 2020) * 12
    g.append(f'<text x="{X(i):.1f}" y="{B+42}" font-size="24" fill="#555" font-family="Saira">{yr}</text>')
    if yr > 2020:
        g.append(f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="{B}" y2="{B+12}" stroke="#9A9A9A" stroke-width="2"/>')
lines = []
for key, col in (("sinesp", MID), ("sim", "#E63B3B")):
    for seg in line(key):
        lines.append(f'<polyline points="{" ".join(seg)}" fill="none" stroke="{col}" stroke-width="3" stroke-linejoin="round"/>')
last_sim = max(i for i, s_ in enumerate(serie) if s_["sim"] is not None)
last_sin = max(i for i, s_ in enumerate(serie) if s_["sinesp"] is not None)
lab = (f'<text x="{X(last_sin)+14:.1f}" y="{Y(serie[last_sin]["sinesp"])+8:.1f}" font-size="26" font-weight="700" fill="{INK}" font-family="Saira">Sinesp</text>'
       f'<text x="{X(last_sim)+14:.1f}" y="{Y(serie[last_sim]["sim"])+30:.1f}" font-size="26" font-weight="700" fill="{INK}" font-family="Saira">SIM</text>'
       f'<circle cx="{X(last_sin):.1f}" cy="{Y(serie[last_sin]["sinesp"]):.1f}" r="6" fill="{MID}" stroke="{LIGHT}" stroke-width="2"/>'
       f'<circle cx="{X(last_sim):.1f}" cy="{Y(serie[last_sim]["sim"]):.1f}" r="6" fill="#E63B3B" stroke="{LIGHT}" stroke-width="2"/>')
w("serie", f"""
<section id="serie" class="bg-light" style="padding:128px 128px 160px">
<h2 class="rise">Série mensal</h2>
<p class="rise d1" style="margin-top:24px">Mortes violentas por mês em Natal, jan/2020–out/2026</p>
<svg class="rise d2" aria-label="Linhas mensais de mortes violentas em Natal. As duas séries caem de cerca de 25 por mês em 2020 para cerca de 8 no fim de 2024 e sobem de novo em 2025." width="{W}" height="{H}" viewBox="0 0 {W} {H}" style="margin-top:24px">
{''.join(g)}{''.join(lines)}{lab}
</svg>
<p class="note">Fontes: Sinesp/MJSP (CVLI, até out/2026) e painel SIM/DataSUS (agressões, até jun/2026; meses com atraso de registro descartados).</p>
{pnum(5)}
<aside>A tendência domina a série: queda forte até 2024 e repique em 2025. Por isso os modelos usam efeitos fixos de ano e de mês: o que sobra para o clima explicar é a anomalia, quanto o mês foi mais quente ou chuvoso que o normal.</aside>
</section>""")

# ---------------------------------------------------------------- 6 metodos
w("metodos", f"""
<section id="metodos" class="bg-black">
<h2 class="rise">Métodos</h2>
<div class="rows" style="margin-top:48px;gap:28px">
<div class="row rise d1"><p class="idx">01</p><p class="tag">Spearman</p><p><b>Correlação</b> bruta e entre resíduos, depois de tirar sazonalidade e tendência.</p></div>
<div class="row rise d1"><p class="idx">02</p><p class="tag">Poisson mensal</p><p><b>Efeitos fixos de ano e de mês</b>, controles de Covid e Carnaval, erros HAC. Sensibilidade com binomial negativa e correção de Bonferroni.</p></div>
<div class="row rise d2"><p class="idx">03</p><p class="tag">Fora da amostra</p><p><b>Treina até 2024, estima 2025</b>; treina até 2025, estima 2026. Compara o erro com e sem clima.</p></div>
<div class="row rise d3"><p class="idx">04</p><p class="tag">Case-crossover</p><p><b>Cada dia contra os mesmos dias da semana do mesmo mês</b>, na mesma cidade. Remove tendência, sazonalidade e dia da semana.</p></div>
<div class="row rise d3"><p class="idx">05</p><p class="tag">Machine learning</p><p><b>Gradient boosting</b> treinado em 2010–2022 e testado em 2023–2025, para prever quantas mortes e de que tipo.</p></div>
</div>
{pnum(6)}
<aside>Quatro abordagens, do mais simples ao mais fino. O case-crossover diário é o desenho padrão em epidemiologia ambiental para efeitos de curto prazo do clima.</aside>
</section>""")

# ---------------------------------------------------------------- forest helper
def forest(rows, lo_x, hi_x, ticks, W=1664, rowh=64, label_w=600, val_w=380, dark=True):
    txt = "#D6D6D6" if dark else "#3A3A3A"
    sub = "#8C8C8C" if dark else "#666"
    gridc = "#3A3A3A" if dark else "#DADADA"
    refc = "#9A9A9A"
    px0, px1 = label_w + 20, W - val_w - 20
    def PX(v): return px0 + (px1 - px0) * (math.log(v) - math.log(lo_x)) / (math.log(hi_x) - math.log(lo_x))
    top = 20
    h = top + rowh * len(rows) + 60
    out = []
    for t in ticks:
        out.append(f'<line x1="{PX(t):.1f}" x2="{PX(t):.1f}" y1="{top}" y2="{top+rowh*len(rows)}" stroke="{refc if t==1 else gridc}" stroke-width="{2 if t==1 else 1}"/>')
        out.append(f'<text x="{PX(t):.1f}" y="{top+rowh*len(rows)+40}" text-anchor="middle" font-size="22" fill="{sub}" font-family="Saira">{br(t, 2 if round(t*100) % 10 else 1)}</text>')
    for i, r in enumerate(rows):
        y = top + rowh * i + rowh / 2
        sig = r["lo"] > 1 or r["hi"] < 1
        col = RED if sig else (PALE if dark else MID)
        out.append(f'<text x="0" y="{y+9:.1f}" font-size="26" fill="{txt}" font-family="Saira" font-weight="{600 if sig else 400}">{r["nome"]}</text>')
        out.append(f'<line x1="{PX(r["lo"]):.1f}" x2="{PX(r["hi"]):.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="3" stroke-linecap="round"/>')
        out.append(f'<circle cx="{PX(r["rr"]):.1f}" cy="{y:.1f}" r="9" fill="{col}" stroke="{"#1E1E1E" if dark else LIGHT}" stroke-width="2"/>')
        out.append(f'<text x="{W-val_w+10}" y="{y+9:.1f}" font-size="24" fill="{txt}" font-family="Saira" font-weight="{600 if sig else 400}">{br(r["rr"])} ({br(r["lo"])}–{br(r["hi"])}) · {pfmt(r["p"])}</text>')
    out.append(f'<text x="{PX(1):.1f}" y="{top+rowh*len(rows)+40}" text-anchor="middle" font-size="22" fill="{sub}" font-family="Saira"></text>')
    return h, "".join(out)

# ---------------------------------------------------------------- 7 mensal
ef = {(e["base"], e["var"]): e for e in DATA["efeitos"]}
rows = []
for base_, nm in (("sinesp_cvli", "Sinesp"), ("sim_agressoes", "SIM")):
    for var, lbl in (("temp_media", "temperatura"), ("chuva_mm", "chuva"), ("dias_chuva_forte", "dias de chuva forte")):
        e = ef[(base_, var)]
        rows.append(dict(nome=f"{nm} · {lbl}", rr=e["rr_dp"], lo=e["lo_dp"], hi=e["hi_dp"], p=e["p"]))
h, svg = forest(rows, 0.88, 1.16, [0.9, 1.0, 1.1], rowh=66)
w("mensal", f"""
<section id="mensal" class="bg-dark" style="padding:128px 128px 160px">
<h2 class="rise">Resultado mensal</h2>
<p class="rise d1" style="margin-top:24px">Razão de taxas (RR) por +1 desvio-padrão da anomalia climática, com IC 95%. Poisson com efeitos fixos, 72 meses (2020–2025).</p>
<svg class="rise d2" aria-label="Gráfico de intervalos. Só a temperatura no Sinesp tem intervalo acima de 1: RR 1,08 (1,02 a 1,14). Chuva e dias de chuva forte ficam em torno de 1 nas duas bases; temperatura no SIM: 1,04 (0,98 a 1,10)." width="1664" height="{h}" viewBox="0 0 1664 {h}" style="margin-top:40px">{svg}</svg>
<p class="note">Vermelho: IC 95% não cruza 1 (Bonferroni p = 0,035). 1 DP = 0,23 °C, 44 mm de chuva ou 1 dia de chuva forte.</p>
{pnum(7)}
<aside>Só um efeito sai do 1: temperatura no Sinesp, RR 1,39 por grau, ou 1,08 por desvio-padrão. No SIM a direção é a mesma, mas o intervalo cruza o 1. Chuva não aparece em nenhuma base.</aside>
</section>""")

# ---------------------------------------------------------------- destaque (RN)
RN = {(e["analise"], e["grupo"], e.get("variavel")): e for e in DATA["rn"]["efeitos"]}
rn_t = RN[("RN inteiro", "todos", "tmax")]
rn_c = RN[("RN inteiro", "todos", "chuva_mm")]
pct_t = round((rn_t["rr"] - 1) * 100)
w("destaque", f"""
<section id="destaque" class="bg-red" data-transition="fade">
<p class="eyebrow rise" style="color:{INK};font-weight:600">O achado principal</p>
<p class="rise d1" style="font-family:'Anton', Impact, sans-serif;font-size:360px;line-height:1;color:{INK};margin-top:40px">+{pct_t}%</p>
<p class="lead rise d2" style="color:{INK};font-weight:500;width:1400px;margin-top:40px">de mortes por agressão a cada 1 °C a mais na máxima do dia, no RN inteiro ({milhar(rn_t['obitos'])} óbitos, 2010–2025). Pequeno, mas firme, e igual em cidades grandes e pequenas, quentes e amenas.</p>
<p class="pnum" style="color:{INK}">0</p>
<aside>Este é o número para guardar: cerca de {pct_t}% a mais por grau, com intervalo de {br(rn_t['ic95_inf'], 3)} a {br(rn_t['ic95_sup'], 3)}. A chuva vai no sentido contrário: cerca de {round((1 - rn_c['rr']) * 100)}% a menos a cada 10 mm. Num dia 5 °C acima do normal, isso dá uns 15% a mais de risco, num evento que já é raro.</aside>
</section>""")

# ---------------------------------------------------------------- 9 previsao
pr = DATA["previsao_resumo"]
trs = []
for r in pr:
    nm = "Sinesp" if r["base"].startswith("sinesp") else "SIM"
    jan = "2025" if r["janela"].startswith("2025") else "2026"
    g_ = r["ganho"]
    trs.append(f'<tr><td>{nm}</td><td>{jan}</td><td class="n">{r["meses"]}</td><td class="n">{br(r["sem"])}</td><td class="n">{br(r["com"])}</td><td class="n">{"+" if g_>0 else "−"}{br(abs(g_),1)}%</td></tr>')
w("previsao", f"""
<section id="previsao" class="bg-light" style="padding:0">
<div style="position:absolute;left:0;top:0;width:752px;height:1080px;background:#0E0E0E"></div>
<h2 class="rise" style="position:absolute;left:112px;top:140px;width:600px">Previsão</h2>
<p class="lead rise d1" style="position:absolute;left:112px;top:340px;width:540px;color:#E6E6E6">Incluir o clima não melhora a estimativa mensal.</p>
<p class="rise d2" style="position:absolute;left:112px;top:560px;width:540px;color:#BDBDBD">O maior erro é a tendência: o modelo extrapola a queda até 2024 e subestima 2025 em cerca de 30% (146 vítimas no Sinesp contra 100 estimadas).</p>
<div class="rise d2" style="position:absolute;left:840px;top:150px;width:1000px">
<table>
<tr><th>Base</th><th>Ano estimado</th><th class="n">Meses</th><th class="n">EMA sem clima</th><th class="n">EMA com clima</th><th class="n">Ganho</th></tr>
{''.join(trs)}
</table>
<p class="small muted" style="margin-top:32px">EMA = erro médio absoluto, em mortes por mês. Treino até o ano anterior ao estimado. Ganho positivo = o clima reduziu o erro.</p>
</div>
{pnum(9, True)}
<aside>Fora da amostra, o clima muda o erro em menos de 3%, ora para melhor, ora para pior. Para prever mortes violentas, a tendência e a política de segurança pesam muito mais que o clima.</aside>
</section>""")

# ---------------------------------------------------------------- 10 diario
nm_map = {
    ("tmax", "no_local"): "Temperatura máxima, +1 °C",
    ("tmax", "todos"): "Temp. máxima, +1 °C (todos os óbitos)",
    ("tmax_0a2", "no_local"): "Temp. máxima média 0–2 dias, +1 °C",
    ("sensacao_max", "no_local"): "Sensação térmica máxima, +1 °C",
    ("dia_quente", "no_local"): "Dia muito quente (≥ p90 do mês)",
    ("chuva_mm", "no_local"): "Chuva, +10 mm",
    ("chuva_forte", "no_local"): "Chuva forte (≥ 20 mm)",
    ("lua", "noite_no_local"): "Lua cheia vs nova (noite)",
    ("luz_lua", "noite_no_local"): "Luz da lua com céu limpo (noite)",
    ("feriado", "no_local"): "Feriado",
}
ordem = [("tmax", "no_local"), ("tmax", "todos"), ("tmax_0a2", "no_local"), ("sensacao_max", "no_local"),
         ("dia_quente", "no_local"), ("chuva_mm", "no_local"), ("chuva_forte", "no_local"),
         ("lua", "noite_no_local"), ("luz_lua", "noite_no_local"), ("feriado", "no_local")]
de = {(e["var"], e["desfecho"]): e for e in dd["efeitos"]}
rows = [dict(nome=nm_map[k], rr=de[k]["rr"], lo=de[k]["lo"], hi=de[k]["hi"], p=de[k]["p"]) for k in ordem]
h, svg = forest(rows, 0.7, 1.45, [0.75, 1.0, 1.25], rowh=54, label_w=620)
w("diario", f"""
<section id="diario" class="bg-black" style="padding:110px 128px 160px">
<h2 class="rise">Análise diária</h2>
<p class="rise d1" style="margin-top:20px">Natal, case-crossover, {milhar(dd['dias'])} dias (2010–2025). Desfecho: {milhar(dd['no_local'])} óbitos no local da agressão; lua: {milhar(dd['noite'])} óbitos noturnos.</p>
<svg class="rise d2" aria-label="Gráfico de intervalos da análise diária em Natal, 2010 a 2025. Temperatura máxima: RR 1,05 por grau (1,00 a 1,10); com todos os óbitos, 1,05 (1,00 a 1,09). Chuva, lua e feriado têm intervalos que cruzam 1." width="1664" height="{h}" viewBox="0 0 1664 {h}" style="margin-top:28px">{svg}</svg>
<p class="note">Em vermelho: intervalo de 95% que não cruza 1. Fonte: microdados SIM/DataSUS e Open-Meteo (ERA5 horário).</p>
{pnum(10)}
<aside>Com 16 anos de Natal, a temperatura máxima aparece com cerca de 5% mais óbitos por grau, no limite da significância; com todos os óbitos o intervalo fica acima de 1. Chuva, lua cheia e luz da lua não mostram efeito.</aside>
</section>""".replace(f"{dd['dias']:,}", f"{dd['dias']:,}".replace(",", ".")))

# ---------------------------------------------------------------- 11 horario
hora = dd["hora"]; sem = dd["semana"]
HW, HH = 1040, 520
hb, ht, hl = 440, 40, 10
hmax = max(hora) * 1.08
bwid = (HW - hl) / 24
hb_ = []
for i, v in enumerate(hora):
    x = hl + bwid * i + 1
    bw_ = bwid - 2
    y = hb - (hb - ht) * v / hmax
    col = RED if 18 <= i <= 23 or i <= 1 else PALE
    hb_.append(f'<path d="M{x:.1f},{hb} V{y+4:.1f} Q{x:.1f},{y:.1f} {x+4:.1f},{y:.1f} H{x+bw_-4:.1f} Q{x+bw_:.1f},{y:.1f} {x+bw_:.1f},{y+4:.1f} V{hb} Z" fill="{col}"/>')
    if i % 3 == 0:
        hb_.append(f'<text x="{x+bw_/2:.1f}" y="{hb+38}" text-anchor="middle" font-size="22" fill="#B0B0B0" font-family="Saira">{i}h</text>')
pk = max(range(24), key=lambda i: hora[i])
hb_.append(f'<text x="{hl+bwid*pk+bwid/2:.1f}" y="{hb-(hb-ht)*hora[pk]/hmax-12:.1f}" text-anchor="middle" font-size="22" fill="#E6E6E6" font-family="Saira">{hora[pk]}</text>')
SW = 520
sb = []
dn = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
smax = max(sem) * 1.12
sbw = (SW - 10) / 7
for i, v in enumerate(sem):
    x = 10 + sbw * i + 1
    bw_ = sbw - 2
    y = hb - (hb - ht) * v / smax
    sb.append(f'<path d="M{x:.1f},{hb} V{y+4:.1f} Q{x:.1f},{y:.1f} {x+4:.1f},{y:.1f} H{x+bw_-4:.1f} Q{x+bw_:.1f},{y:.1f} {x+bw_:.1f},{y+4:.1f} V{hb} Z" fill="{RED if i >= 5 else PALE}"/>')
    sb.append(f'<text x="{x+bw_/2:.1f}" y="{y-12:.1f}" text-anchor="middle" font-size="22" fill="#CFCFCF" font-family="Saira">{v}</text>')
    sb.append(f'<text x="{x+bw_/2:.1f}" y="{hb+38}" text-anchor="middle" font-size="22" fill="#B0B0B0" font-family="Saira">{dn[i]}</text>')
tot_h = sum(hora)
w("horario", f"""
<section id="horario" class="bg-dark" style="padding:128px 128px 160px">
<h2 class="rise">Quando acontecem</h2>
<div style="display:flex;gap:104px;margin-top:56px">
<div class="rise d1" style="width:{HW}px">
<h3>Por hora do óbito</h3>
<p class="small muted" style="margin-top:8px">{tot_h:,} óbitos com hora registrada; em vermelho, 18h–1h</p>
<svg aria-label="Barras de óbitos por hora em Natal, 2010 a 2025. Mínimo de manhã, por volta das 7h ({min(hora)}). Pico à noite, às 20h ({max(hora)})." width="{HW}" height="{HH}" viewBox="0 0 {HW} {HH}" style="margin-top:24px"><line x1="{hl}" x2="{HW}" y1="{hb}" y2="{hb}" stroke="#777" stroke-width="2"/>{''.join(hb_)}</svg>
</div>
<div class="rise d2" style="width:{SW}px">
<h3>Por dia da semana</h3>
<p class="small muted" style="margin-top:8px">{sum(sem):,} óbitos, 2010–2025; em vermelho, sábado e domingo</p>
<svg aria-label="Barras de óbitos por dia da semana em Natal, 2010 a 2025: {', '.join(f'{dn[i]} {v}' for i, v in enumerate(sem))}." width="{SW}" height="{HH}" viewBox="0 0 {SW} {HH}" style="margin-top:24px"><line x1="10" x2="{SW}" y1="{hb}" y2="{hb}" stroke="#777" stroke-width="2"/>{''.join(sb)}</svg>
</div>
</div>
<p class="note">Fonte: microdados SIM/DataSUS. O pico da 0h pode incluir horas não exatas registradas como meia-noite.</p>
{pnum(11)}
<aside>As mortes se concentram à noite, das 18h à 1h, e no fim de semana: domingo tem cerca de 35% mais óbitos que terça. É o calendário social, não o clima, que organiza a violência. Por isso o modelo diário compara cada dia com os mesmos dias da semana.</aside>
</section>""".replace(f"{tot_h:,}", f"{tot_h:,}".replace(",", ".")).replace(f"{sum(sem):,}", f"{sum(sem):,}".replace(",", ".")))

# ---------------------------------------------------------------- periodos (replicação)
per = DATA["diario_periodos"]
def achar(periodo, var, desf):
    return next(e for e in per if e["periodo"] == periodo and e["variavel"] == var and e["desfecho"] == desf)
rows = []
for periodo in ("2010-2019", "2020-2025", "2010-2025"):
    e = achar(periodo, "tmax", "no_local")
    rows.append(dict(nome=f"{periodo.replace('-', '–')} · {milhar(e['obitos'])} óbitos", rr=e["rr"], lo=e["ic95_inf"], hi=e["ic95_sup"], p=e["p"]))
for periodo in ("2010-2019", "2020-2025", "2010-2025"):
    e = achar(periodo, "tmax", "no_local_indet")
    rows.append(dict(nome=f"{periodo.replace('-', '–')} · com intenção indeterminada", rr=e["rr"], lo=e["ic95_inf"], hi=e["ic95_sup"], p=e["p"]))
h, svg = forest(rows, 0.9, 1.3, [0.9, 1.0, 1.1, 1.2, 1.3], rowh=64, label_w=640)
e19, e25 = achar("2010-2019", "tmax", "no_local"), achar("2020-2025", "tmax", "no_local")
w("periodos", f"""
<section id="periodos" class="bg-dark" style="padding:128px 128px 160px">
<h2 class="rise">Dois períodos</h2>
<p class="rise d1" style="margin-top:24px">Natal, temperatura máxima +1 °C, RR com IC 95%. O mesmo modelo rodado em cada década.</p>
<svg class="rise d2" aria-label="Gráfico de intervalos por período em Natal. 2010 a 2019: RR {br(e19['rr'])}; 2020 a 2025: RR {br(e25['rr'])}; os dois juntos ficam perto de 1,05." width="1664" height="{h}" viewBox="0 0 1664 {h}" style="margin-top:40px">{svg}</svg>
<p class="note">Na década de 2010 o efeito quase some. Os +11% de 2020–2025 eram, em boa parte, acaso de amostra pequena.</p>
{pnum(0)}
<aside>Mais dados mudaram a história: com só 2020–2025, o calor parecia dar +11% por grau. Na década anterior, com quatro vezes mais óbitos, o efeito é de +3% e não significativo. Juntando tudo, cerca de +5%. Somar as mortes de intenção indeterminada, que mudam muito de classificação de um ano para outro, não altera nada.</aside>
</section>""")

# ---------------------------------------------------------------- rn (grupos)
def linha(analise, grupo, var="tmax", nome=None):
    e = RN[(analise, grupo, var)]
    return dict(nome=nome or grupo, rr=e["rr"], lo=e["ic95_inf"], hi=e["ic95_sup"], p=e["p"])
rows = [linha("RN inteiro", "todos", nome=f"RN inteiro · {milhar(rn_t['obitos'])} óbitos"),
        linha("Tamanho", "grande (> 100 mil)", nome="Cidades grandes (> 100 mil hab.)"),
        linha("Tamanho", "média (20–100 mil)", nome="Cidades médias (20–100 mil)"),
        linha("Tamanho", "pequena (< 20 mil)", nome="Cidades pequenas (< 20 mil)"),
        linha("Clima local", "mais amena", nome="Clima mais ameno (litoral)"),
        linha("Clima local", "intermediária", nome="Clima intermediário"),
        linha("Clima local", "mais quente", nome="Clima mais quente (sertão)"),
        linha("Clima local", "serra (≥ 500 m)", nome="Serra (≥ 500 m) · poucos casos")]
h, svg = forest(rows, 0.88, 1.12, [0.9, 1.0, 1.1], rowh=60, label_w=640)
it_p = RN[("Interação", "tmax_x_logpop", "tmax_x_logpop")]["p"]
it_c = RN[("Interação", "tmax_x_clima", "tmax_x_clima")]["p"]
w("rn", f"""
<section id="rn" class="bg-black" style="padding:110px 128px 160px">
<h2 class="rise">O RN inteiro</h2>
<p class="rise d1" style="margin-top:20px">167 municípios, 2010–2025. Temperatura máxima +1 °C, RR com IC 95%, por tamanho e clima da cidade.</p>
<svg class="rise d2" aria-label="Gráfico de intervalos. RN inteiro: RR {br(rn_t['rr'], 3)} por grau. Os grupos por tamanho e por clima ficam todos entre 1,02 e 1,04, menos a serra, com poucos casos." width="1664" height="{h}" viewBox="0 0 1664 {h}" style="margin-top:32px">{svg}</svg>
<p class="note">O efeito não muda com o tamanho da cidade (p = {br(it_p)}) nem com o clima médio (p = {br(it_c)}). Fonte: SIM/DataSUS, NASA POWER, IBGE.</p>
{pnum(0)}
<aside>Com o estado inteiro, o efeito fica firme: cerca de 3% a mais por grau. E é praticamente o mesmo em cidades grandes, médias e pequenas, no litoral e no sertão. O teste formal de interação não acha diferença. A serra tem só 320 óbitos em 16 anos, pouco para dizer qualquer coisa.</aside>
</section>""")

# ---------------------------------------------------------------- taxas por 100 mil
mun = DATA["rn"]["municipios"]
def taxa_grupo(chave, valor):
    g = [x for x in mun if x[chave] == valor]
    return sum(x["obitos"] for x in g) / 16 / sum(x["pop_media"] for x in g) * 1e5
def taxa_cid(nome):
    return next(x["taxa_100mil_ano"] for x in mun if x["nome"] == nome)
barras = [("Mossoró", taxa_cid("Mossoró"), True), ("Natal", taxa_cid("Natal"), True),
          ("Caicó", taxa_cid("Caicó"), True), ("Martins (serra)", taxa_cid("Martins"), True),
          ("Cidades grandes", taxa_grupo("tamanho", "grande (> 100 mil)"), False),
          ("Cidades médias", taxa_grupo("tamanho", "média (20–100 mil)"), False),
          ("Cidades pequenas", taxa_grupo("tamanho", "pequena (< 20 mil)"), False),
          ("Litoral ameno", taxa_grupo("clima", "mais amena"), False),
          ("Sertão quente", taxa_grupo("clima", "mais quente"), False),
          ("Serra", taxa_grupo("clima", "serra (≥ 500 m)"), False)]
BW, ROWH, LBL = 1664, 48, 420
vmax_t = max(b[1] for b in barras) * 1.12
sv = []
for i, (nm_, v, cid) in enumerate(barras):
    y = 20 + i * ROWH + (24 if i >= 4 else 0)
    wpx = (BW - LBL - 140) * v / vmax_t
    sv.append(f'<text x="0" y="{y+28}" font-size="26" fill="#3A3A3A" font-family="Saira" font-weight="{600 if cid else 400}">{nm_}</text>')
    sv.append(f'<rect x="{LBL}" y="{y+8}" width="{wpx:.1f}" height="30" rx="4" fill="{"#E63B3B" if cid else MID}"/>')
    sv.append(f'<text x="{LBL+wpx+14:.1f}" y="{y+31}" font-size="24" fill="{INK}" font-family="Saira" font-weight="600">{br(v, 1)}</text>')
TH = 20 + len(barras) * ROWH + 30
w("taxas", f"""
<section id="taxas" class="bg-light" style="padding:110px 128px 160px">
<h2 class="rise">Onde se mata mais</h2>
<p class="rise d1" style="margin-top:20px">Óbitos por agressão por 100 mil habitantes por ano, 2010–2025. Em vermelho, cidades; em cinza, grupos.</p>
<svg class="rise d2" aria-label="Barras de taxa por 100 mil habitantes. Mossoró {br(barras[0][1], 1)}, Natal {br(barras[1][1], 1)}, Caicó {br(barras[2][1], 1)}, Martins {br(barras[3][1], 1)}. Grandes {br(barras[4][1], 1)}, pequenas {br(barras[6][1], 1)}; litoral {br(barras[7][1], 1)}, sertão {br(barras[8][1], 1)}, serra {br(barras[9][1], 1)}." width="{BW}" height="{TH}" viewBox="0 0 {BW} {TH}" style="margin-top:28px">{''.join(sv)}</svg>
<p class="note">O sertão, mais quente, tem taxa menor que o litoral: o nível de violência segue o tamanho da cidade, não o clima. Fontes: SIM/DataSUS e IBGE.</p>
{pnum(0, True)}
<aside>Aqui entra a população. Cidades grandes têm o dobro da taxa das pequenas. Mossoró é a mais violenta das grandes. O sertão quente tem taxa menor que o litoral ameno, e a serra é a mais tranquila. Ou seja: o clima muda o risco de um dia para outro, mas quem define o nível de violência é a urbanização, com mercados ilegais e facções.</aside>
</section>""")

# ---------------------------------------------------------------- machine learning
val = MODELO["validacao"]
pc = val["perfil_logloss"]
def ganho(a, b):
    return 100 * (1 - a / b)
w("ml", f"""
<section id="ml" class="bg-dark" style="padding:110px 128px 160px">
<h2 class="rise">Machine learning</h2>
<div style="display:flex;gap:96px;margin-top:48px">
<div class="rise d1" style="width:760px;display:flex;flex-direction:column;gap:28px">
<p><b style="color:#F2F2F2">Gradient boosting</b> (scikit-learn) com {milhar(len(MODELO['cidades']) * 5844)} município-dias. Prevê quantas mortes um dia deve ter e, para cada morte, o meio, o local, o horário e o perfil da vítima.</p>
<p>Treino em 2010–2022, teste em 2023–2025 ({milhar(val['teste']['obitos'])} óbitos que o modelo não viu). O clima entra sem interagir com a cidade, como o estudo do RN indicou, e o calor só pode aumentar o risco.</p>
<p>O resultado vira um simulador na página web: escolha a cidade, a temperatura, a chuva, a lua e o dia.</p>
</div>
<div class="rise d2 ml-num" style="width:640px;display:flex;flex-direction:column;gap:30px">
<div><p class="num-big">+{br(ganho(val['com_clima']['desvio_poisson'], val['media_cidade']['desvio_poisson']), 1)}%</p><p class="num-lbl">melhor que a média de cada cidade, no erro fora da amostra</p></div>
<div><p class="num-big">+{br(val['ganho_clima_pct'], 1)}%</p><p class="num-lbl">é o que o clima acrescenta. Cidade e dia da semana fazem quase todo o trabalho</p></div>
<div><p class="num-big">r = {br(val['com_clima']['corr_mensal'])}</p><p class="num-lbl">entre previsto e observado, por cidade e mês, em 2023–2025</p></div>
</div>
</div>
<p class="note">Página com o simulador: {URL_PAGINA}</p>
{pnum(0)}
<aside>O modelo acerta bem o nível de cada cidade e o efeito do fim de semana. O clima melhora a previsão em só {br(val['ganho_clima_pct'], 1)}%, o mesmo recado do resto do estudo. Para o perfil, o meio e o local melhoram cerca de {round(ganho(pc['meio']['com_clima'], pc['meio']['base']))}% e {round(ganho(pc['local']['com_clima'], pc['local']['base']))}% sobre as proporções gerais, por causa da cidade; o clima não muda nada.</aside>
</section>""")

# ---------------------------------------------------------------- El Niño
en = MO.el_nino("240810", "previsao", 1.0, 0.7)
en_ci = MO.el_nino("Caicó", "previsao", 1.0, 0.7)
h23 = en["el_ninos_anteriores"]["2023-24"]
dt23 = sum(h23["delta_t"][1:]) / 3            # jan-mar
cc = en["pelo_case_crossover"]
def sinal(v, nd=1):
    return ("+" if v >= 0 else "−") + br(abs(v), nd)
w("elnino", f"""
<section id="elnino" class="bg-black" style="padding:96px 128px 150px">
<h2 class="rise">El Niño 2026–27</h2>
<div style="display:flex;gap:88px;margin-top:44px">
<div class="rows rise d1" style="width:900px;gap:30px">
<div class="row"><p class="idx">01</p><p><b>79% de chance de El Niño muito forte</b> em dez–fev e 19% de forte. Deve durar até o outono de 2027. <span class="muted">Painel El Niño, nov/2026</span></p></div>
<div class="row"><p class="idx">02</p><p><b>Chuva abaixo da média em áreas do Nordeste</b> e calor acima da média em quase todo o país. O boletim não dá números. <span class="muted">Painel El Niño</span></p></div>
<div class="row"><p class="idx">03</p><p><b>Até 42 °C em pontos do interior do RN</b>; recordes de 39 a 41 °C no Seridó, Vale do Açu, Alto Oeste e Apodi. <span class="muted">Emparn, via Novo Notícias</span></p></div>
</div>
<div class="rise d2 ml-num" style="width:600px;display:flex;flex-direction:column;gap:30px">
<div><p class="num-big">{sinal(en['variacao'] * 100)}%</p><p class="num-lbl">mortes em Natal de dez a mar, com +1 °C e 30% menos chuva, pelo machine learning</p></div>
<div><p class="num-big">{sinal(cc['variacao'] * 100)}%</p><p class="num-lbl">no mesmo cenário, pela estimativa estatística (+{br((MO.dados['rn']['efeitos'][0]['rr'] - 1) * 100, 1)}% por °C)</p></div>
<div><p class="num-big">{sinal(dt23)} °C</p><p class="num-lbl">foi o que o El Niño de 2023–24 trouxe para Natal de jan a mar; o de 2015–16 não esquentou o verão</p></div>
</div>
</div>
<p class="note">Os +1 °C e −30% de chuva são suposições nossas, ajustáveis no site. A umidade não entrou no modelo: testada, não melhorou a previsão.</p>
{pnum(0)}
<aside>O governo federal, pelo Painel El Niño, dá 79% de chance de um El Niño muito forte neste verão, com menos chuva em áreas do Nordeste e calor acima da média. A Emparn fala em até 42 °C em pontos do interior. Como o boletim não dá números, simulamos +1 °C e 30% menos chuva. O modelo projeta {sinal(en['variacao'] * 100)}% de mortes em Natal (de {br(en['mortes_verao_normal'], 1)} para {br(en['mortes_cenario'], 1)} em quatro meses); a estimativa estatística dá {sinal(cc['variacao'] * 100)}%. Em Caicó, no interior, {sinal(en_ci['variacao'] * 100)}% e {sinal(en_ci['pelo_case_crossover']['variacao'] * 100)}%. O clima muda pouco: o nível de violência depende de outras coisas.</aside>
</section>""")

# ---------------------------------------------------------------- referencias
w("referencias", f"""
<section id="referencias" class="bg-light" style="padding:96px 128px 140px">
<h2 class="rise">Fontes</h2>
<div class="rise d1" style="display:grid;grid-template-columns:1fr 1fr;gap:28px 72px;margin-top:40px;font-size:25px;line-height:1.4">
<div><h3>Mortes</h3><p style="margin-top:6px">SIM/DataSUS, microdados de óbitos do RN, 2010–2025 (CID-10 X85–Y09), datasus.saude.gov.br. Sinesp/MJSP, vítimas de CVLI (BancoVDE). Painel do SIM, óbitos por agressão.</p></div>
<div><h3>Clima</h3><p style="margin-top:6px">Open-Meteo, reanálise ERA5, por hora em Natal (open-meteo.com). NASA POWER, MERRA-2: máxima, chuva e umidade por dia (power.larc.nasa.gov).</p></div>
<div><h3>População e lugar</h3><p style="margin-top:6px">IBGE, estimativas de população, SIDRA tabela 6579. Coordenadas: kelvins/municipios-brasileiros (GitHub). Altitude: SRTM 90 m, OpenTopoData.</p></div>
<div><h3>El Niño 2026–27</h3><p style="margin-top:6px">Painel El Niño, 6º boletim, nov/2026 (INMET, INPE, ANA, Cemaden, SGB, Sedec, Censipam), gov.br/inpe. Novo Notícias, 16/11/2026: entrevista com Gilmar Bistrot, da Emparn.</p></div>
</div>
<p class="note" style="color:#5E5E5E">Links completos e simulador no site do projeto: {URL_PAGINA}</p>
{pnum(0, True)}
<aside>Todas as fontes são públicas. Os microdados do SIM vêm do FTP do DataSUS; o clima vem de reanálises, não de estações. As previsões do El Niño foram conferidas no boletim oficial e na reportagem com a Emparn. Uma reportagem do O Globo sobre o alerta de onda de calor do INMET não pôde ser verificada e ficou de fora.</aside>
</section>""")

# ---------------------------------------------------------------- limites
w("limites", f"""
<section id="limites" class="bg-light" style="padding:0">
<div style="position:absolute;left:0;top:0;width:752px;height:1080px;background:#0E0E0E"></div>
<h2 class="rise" style="position:absolute;left:112px;top:150px;width:600px;font-size:116px">Limitações</h2>
<p class="lead rise d1" style="position:absolute;left:112px;top:340px;width:540px;color:#E6E6E6">Associação, não causa.</p>
<div class="rows" style="position:absolute;top:130px;width:1000px;gap:32px;left:848px">
<div class="rise d1"><h3>Poder estatístico</h3><p style="margin-top:8px">Natal sozinha não basta para um efeito de 3%: só o RN inteiro, com {milhar(rn_t['obitos'])} óbitos, dá precisão.</p></div>
<div class="rise d1"><h3>Clima de reanálise</h3><p style="margin-top:8px">ERA5 e NASA POWER (~50 km), não estações do INMET. A serra é suavizada.</p></div>
<div class="rise d2"><h3>Classificação que muda</h3><p style="margin-top:8px">Mortes de intenção indeterminada vão de 18 a 195 por ano em Natal. Parte da queda dos homicídios pode ser só registro.</p></div>
<div class="rise d2"><h3>Muitos testes</h3><p style="margin-top:8px">Vários grupos e especificações; olhe o conjunto, não um p isolado.</p></div>
<div class="rise d3"><h3>Dados preliminares</h3><p style="margin-top:8px">Os números de 2026 ainda podem ser revisados.</p></div>
</div>
{pnum(0, True)}
<aside>O desenho é ecológico: não diz nada sobre por que uma pessoa específica comete uma agressão. E a classificação das mortes muda de um ano para outro, o que afeta a tendência, mas não a comparação entre dias próximos, que é a base do case-crossover.</aside>
</section>""")

# ---------------------------------------------------------------- 13 conclusao
w("conclusao", f"""
<section id="conclusao" class="bg-dark">
<h2 class="rise">Conclusões</h2>
<div class="rows" style="margin-top:56px;width:1500px;gap:36px">
<div class="row rise d1"><p class="idx">01</p><p><b>Calor:</b> cerca de +{pct_t}% de mortes por grau no RN inteiro, igual em cidades grandes e pequenas, quentes e amenas. Real, mas pequeno.</p></div>
<div class="row rise d1"><p class="idx">02</p><p><b>Chuva reduz, lua não importa:</b> cerca de −{round((1 - rn_c['rr']) * 100)}% a cada 10 mm; lua cheia sem efeito.</p></div>
<div class="row rise d2"><p class="idx">03</p><p><b>O que manda é o social:</b> tamanho da cidade, noite e fim de semana. Cidades grandes têm o dobro da taxa das pequenas.</p></div>
<div class="row rise d3"><p class="idx">04</p><p><b>Previsão:</b> o machine learning acerta o nível de cada cidade; o clima acrescenta só {br(MODELO['validacao']['ganho_clima_pct'], 1)}%.</p></div>
</div>
<p class="rise d3" style="position:absolute;left:128px;bottom:96px;width:1200px;font-family:'Anton', Impact, sans-serif;font-size:96px;line-height:1;color:{RED};text-transform:uppercase">Obrigado</p>
<p class="small rise d3" style="position:absolute;right:128px;bottom:104px;width:620px;text-align:right;color:#CFCFCF">Gustavo Martins · Kayron · Gustavo Guedes<br><span class="muted">Prof. Josenalde · FTCD</span></p>
<aside>Resumo: o calor tem um efeito real e pequeno, que só aparece com dados do estado inteiro. A chuva reduz; a lua não importa. O nível de violência depende do tamanho da cidade e do calendário social, e é isso que o modelo de previsão aprende. Abrir para perguntas.</aside>
</section>""")
import re
for i, sid in enumerate(order, start=1):
    f = os.path.join(P, "slides", sid + ".html")
    t = open(f).read()
    t = re.sub(r'(<p class="pnum[^"]*"[^>]*>)\d+(</p>)', lambda m_: f"{m_.group(1)}{i}{m_.group(2)}", t)
    open(f, "w").write(t)
print("ok", len(order), "slides")
