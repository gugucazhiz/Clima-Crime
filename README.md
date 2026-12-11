# obitos-clima

Este projeto estuda se o clima (temperatura, chuva e lua) está associado às mortes por agressão em Natal e nos 167 municípios do Rio Grande do Norte, de 2010 a 2026. Inclui um modelo de machine learning que alimenta um simulador web.

É o trabalho de Fundamentos e Técnicas em Ciência de Dados, feito por Gustavo Martins, Kayron e Gustavo Guedes, com o professor Josenalde.

- **Resultados:** [relatorio.md](relatorio.md)
- **Slides:** https://claude.ai/artifact/7jujxktHchp5FaTtzqxV18
- **Página com o simulador:** https://claude.ai/artifact/3Qe6vN5gquzMixeSHggSxs
- **Publicar no Render (API + site):** [DEPLOY.md](DEPLOY.md)

## Estrutura

```
SINEP/            BancoVDE <ano>.xlsx do Sinesp/MJSP (um arquivo por ano)
SIM/              exportações do painel SIM/DataSUS (CSV, ';'), uma por ano
SIM_microdados/   DORN<ano>.dbc, microdados de óbitos do RN, 2010-2026
scripts/
  extrair_natal.py   lê os xlsx do Sinesp em streaming e grava as linhas de Natal
  juntar_bases.py    une Sinesp + SIM + clima, valida as fontes e roda todo o resto
  clima_crime.py     análise mensal de Natal: Spearman, Poisson, estimativa fora da amostra
  graficos.py        figuras em saida/figuras/
  sim_diario.py      Natal por dia, 2010-2025: case-crossover, períodos, tipos, hora e dia
  rn_municipios.py   167 municípios: clima (NASA POWER), altitude, população, case-crossover
  ml_modelo.py       gradient boosting: validação e exportação de web/modelo.json
  exportar_web.py    gera web/data.json com os resultados
  gerar_deck.py      gera os slides (python scripts/gerar_deck.py <pasta>)
web/              página publicada como artifact: index.html + data.json + modelo.json
api/              API em FastAPI (main.py, modelo.py, dados/) para o Render
site/             site estático que consome a API (index.html, app.js, config.js)
render.yaml       Blueprint do Render: API + site (ver DEPLOY.md)
saida/            CSVs intermediários, resultados e figuras
```

## Como rodar

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/extrair_natal.py      # lento: cerca de 700 mil linhas por planilha
.venv/bin/python scripts/juntar_bases.py       # roda toda a análise, o modelo e a exportação web
```

**Microdados do SIM.** Baixe os arquivos `DORN<ano>.dbc` para `SIM_microdados/`:

```bash
for a in $(seq 2010 2025); do
  curl -o SIM_microdados/DORN$a.dbc ftp://ftp.datasus.gov.br/dissemin/publicos/SIM/CID10/DORES/DORN$a.dbc
done
```

Os dados preliminares do ano corrente ficam em `.../SIM/PRELIM/DORES/`. Os arquivos são lidos com `pyreaddbc` e `dbfread`.

**Downloads automáticos.** Na primeira execução os scripts baixam os dados abaixo e os guardam em `saida/`. Nas seguintes, usam esse cache.

| Script | O que baixa | Cache |
|---|---|---|
| `juntar_bases.py` | Clima de Natal (Open-Meteo, ERA5) | `clima_diario.csv`, `clima_horario.csv` |
| `rn_municipios.py` | Coordenadas e população (IBGE) | `rn_municipios_coord.csv`, `rn_populacao.csv` |
| `rn_municipios.py` | Clima diário (NASA POWER) | `rn_clima_diario.csv` |
| `rn_municipios.py` | Altitude (OpenTopoData) | `rn_clima_diario_altitude.csv` |

A primeira execução do `rn_municipios.py` é demorada, porque faz 167 downloads de clima. Se o download for interrompido, ele continua de onde parou.

**Validação do modelo.** Ela fica em cache em `saida/ml_validacao.json`. Para refazê-la, rode `ml_modelo.py --validar`, que leva alguns minutos.

**Slides.** Rode `python scripts/gerar_deck.py <pasta>`. Ele lê `web/data.json` e `web/modelo.json` e grava os arquivos do deck em `<pasta>/project/`.

## Para atualizar com dados novos

- **Sinesp:** substitua ou acrescente o `BancoVDE <ano>.xlsx` e rode os dois scripts.
- **SIM, painel:** exporte de novo o CSV do ano e coloque em `SIM/`. Os meses com atraso de registro são descartados sozinhos (ver `LIMIAR_SIM`).
- **SIM, microdados:** acrescente o `.dbc` do ano. Depois:
  - ajuste `FIM` em `sim_diario.py`;
  - ajuste o período em `rn_municipios.py`;
  - ajuste `ANO_REF` em `ml_modelo.py`;
  - apague `saida/rn_agressoes.csv` e `saida/sim_natal_obitos.csv` para que sejam refeitos.
- **Carnaval:** a cada ano, acrescente o mês em `CARNAVAL`, no `juntar_bases.py`.

## Saídas principais

| Arquivo | Conteúdo |
|---|---|
| `natal_mensal.csv`, `resultado_poisson.csv`, `resultado_previsao*.csv` | Análise mensal de Natal, 2020–2026 |
| `resultado_diario.csv` | Case-crossover diário de Natal, 2010–2025: temperatura, chuva, lua, feriado |
| `resultado_diario_periodos.csv` | O mesmo, separado em 2010–2019, 2020–2025 e 2010–2025 |
| `resultado_diario_tipos.csv` | Por meio, local e sexo da vítima |
| `diario_hora.csv`, `diario_dia_semana.csv` | Óbitos por hora e por dia da semana |
| `rn_municipios_resumo.csv` | Por município: população, óbitos, taxa, clima, altitude |
| `resultado_rn_municipios.csv` | RR por grupo de tamanho e de clima, interações |
| `rn_umidade_diario.csv` | Umidade relativa diária por município (NASA POWER) |
| `ml_validacao.json` | Desempenho fora da amostra (2023–2025), incluindo o teste da umidade |
| `web/modelo.json` | Modelo exportado para o simulador, com os cenários de El Niño |
