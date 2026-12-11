# Publicar no Render

O projeto sobe como dois serviços, definidos em `render.yaml`:

| Serviço | Pasta | O que é |
|---|---|---|
| `obitos-clima-api` | `api/` | API em FastAPI. Serve os resultados e as previsões do modelo. |
| `obitos-clima-site` | `site/` | Site estático (HTML + JS). Busca tudo na API. |

A API lê só `api/dados/data.json` e `api/dados/modelo.json`. Ela não precisa dos microdados nem do scikit-learn: a previsão é uma soma de tabelas exportadas pelo `scripts/ml_modelo.py`.

## Passo a passo

1. **Suba o projeto para o GitHub.** O `.gitignore` já deixa de fora o `.venv` e os dados brutos grandes (`SIM_microdados/`, `SINEP/`).

   ```bash
   git init && git add . && git commit -m "Calor, chuva e mortes"
   git remote add origin https://github.com/<usuario>/obitos-clima.git
   git push -u origin main
   ```

2. **Crie o Blueprint.** No Render, vá em **New → Blueprint** e escolha o repositório. Os dois serviços são criados juntos.

3. **Confira o endereço da API.** O site espera a API em `https://obitos-clima-api.onrender.com`.
   - Se o Render der outro endereço à API (quando o nome já está em uso), copie o endereço real do serviço da API.
   - Cole-o na variável `API_URL` do serviço `obitos-clima-site`, em **Environment**.
   - Depois rode **Manual Deploy** do site.

4. **Opcional: restrinja quem chama a API.** Na API, troque `ORIGENS_PERMITIDAS` de `*` pelo endereço do site, por exemplo `https://obitos-clima-site.onrender.com`.

**Plano gratuito.** A API "dorme" depois de 15 minutos sem uso. A primeira visita depois disso leva até um minuto, e o site mostra um aviso enquanto espera.

## Rotas da API

A documentação interativa fica em `https://<api>/docs`.

| Rota | O que devolve |
|---|---|
| `GET /api/cidades` | Os 167 municípios, com população, taxa, clima e temperatura normal por mês |
| `GET /api/cidades/{cidade}` | Um município, pelo nome ou pelo código IBGE |
| `GET /api/previsao` | Mortes esperadas, chance de ao menos uma morte, fatores e perfil mais provável |
| `GET /api/resultados/resumo` | Os números principais do estudo |
| `GET /api/resultados/efeitos` | Razões de taxas (RR) do RN, de Natal, por período e por tipo |
| `GET /api/resultados/municipios` | Taxa por 100 mil habitantes de cada município |
| `GET /api/resultados/natal` | Série mensal Sinesp × SIM e óbitos por hora e por dia da semana |
| `GET /api/modelo/validacao` | Desempenho do modelo fora da amostra |
| `GET /api/el-nino` | Mortes esperadas em dez/2026–mar/2027 num cenário de El Niño, contra um verão normal |

Parâmetros de `/api/previsao`:

| Parâmetro | Valores aceitos |
|---|---|
| `cidade` | Nome ou código IBGE; o padrão é Natal |
| `mes` | 1 a 12 |
| `temperatura` | Máxima do dia em °C; vazio usa a normal da cidade no mês |
| `chuva` | Chuva no dia, em mm |
| `lua` | `nova`, `crescente`, `cheia`, `minguante` ou um número de 0 a 1 |
| `dia` | `seg` a `dom` |
| `feriado` | `true` ou `false` |

Exemplo:

```
/api/previsao?cidade=Natal&mes=12&temperatura=31&chuva=0&lua=cheia&dia=dom&feriado=false
```

Parâmetros de `/api/el-nino`:

| Parâmetro | Valores aceitos |
|---|---|
| `cidade` | Nome ou código IBGE |
| `cenario` | `normal`, `2015-16`, `2023-24`, `ambos` ou `previsao` |
| `delta_t` | Só para `previsao`: °C acima do normal (0 a 4; padrão 1) |
| `fator_chuva` | Só para `previsao`: chuva multiplicada por esse fator (0 a 1,5; padrão 0,7) |

## Rodar localmente

```bash
# terminal 1: a API, em http://localhost:8000 (docs em /docs)
cd api && ../.venv/bin/pip install -r requirements.txt && ../.venv/bin/uvicorn main:app --reload

# terminal 2: o site, em http://localhost:8080
cd site && python3 -m http.server 8080
```

Aberto em `localhost`, o site procura a API em `http://localhost:8000` sozinho.

## Atualizar os dados

Rode `scripts/juntar_bases.py`. Ele regenera `web/data.json` e `web/modelo.json` e copia os dois para `api/dados/`. Depois faça commit e push: o Render publica de novo sozinho.
