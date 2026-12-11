# Clima e mortes violentas no Rio Grande do Norte, 2010–2026

Trabalho de Fundamentos e Técnicas em Ciência de Dados. Autores: Gustavo Martins, Kayron e Gustavo Guedes. Professor: Josenalde.

- **Slides:** https://claude.ai/artifact/7jujxktHchp5FaTtzqxV18
- **Página com o simulador:** https://claude.ai/artifact/3Qe6vN5gquzMixeSHggSxs

## Resumo

A pergunta é se a temperatura, a chuva e a lua estão associadas às mortes por agressão. Ela foi respondida em três escalas:

1. Natal, por mês, de 2020 a 2026, com duas bases: Sinesp e o painel do SIM.
2. Natal, por dia, de 2010 a 2025, com os microdados do SIM.
3. Os 167 municípios do RN, por dia, de 2010 a 2025.

- **Calor:** cada +1 °C na máxima do dia vem com **cerca de +3% de mortes** no RN inteiro. O RR é 1,028 (IC 95% 1,014–1,042; p < 0,001), com 16.802 óbitos. O efeito é parecido em cidades grandes e pequenas e no litoral e no sertão; as interações não são significativas. Em Natal sozinha o RR é 1,048 (0,997–1,101), compatível com o do estado.
- **Chuva:** cada +10 mm no dia vem com cerca de −5% de mortes no RN (RR 0,952; IC 0,923–0,981).
- **Lua:** não há efeito. A razão lua cheia vs nova em Natal é 1,01 (IC 0,89–1,16).
- **O que manda é o social:**
  - O tamanho da cidade importa: cidades com mais de 100 mil habitantes têm 46,6 óbitos por 100 mil por ano, contra 23,9 nas cidades pequenas.
  - O horário importa: o pico é às 20h.
  - O fim de semana importa: domingo tem 35% mais óbitos que terça.
  - O sertão, mais quente, tem taxa menor que o litoral.
- **Previsão:** um modelo de machine learning (gradient boosting) prevê bem o nível de cada cidade e mês, com correlação mensal de 0,85 fora da amostra. O clima acrescenta só **0,13%** ao desempenho.
- **O resultado mensal antigo era exagerado.** O RR de 1,39 por °C no Sinesp, de 2020–2025, era inflado pela amostra curta. Com mais dados, o efeito de Natal cai de 1,11 (2020–2025) para 1,03 (2010–2019).

## Dados

| Fonte | Conteúdo | Período |
|---|---|---|
| SIM/DataSUS, microdados (`DORN<ano>.dbc`) | Um registro por óbito: causa (CID-10), data, hora, local, município, sexo e idade | 2010–2025 (2026 preliminar) |
| SIM/DataSUS, painel | Óbitos por agressão por mês, local de ocorrência = Natal | jan/2020–jun/2026 |
| Sinesp/MJSP (BancoVDE) | Vítimas de CVLI em Natal | jan/2020–out/2026 |
| Open-Meteo (ERA5) | Clima horário de Natal: temperatura, chuva, nuvens | 2010–2026 |
| NASA POWER (MERRA-2, ~0,5°) | Clima diário nos 167 municípios: máxima, mínima, chuva | 2010–2025 |
| OpenTopoData (SRTM 90 m) | Altitude da sede e da célula de reanálise, para corrigir a temperatura (−6,5 °C/km) | – |
| IBGE (SIDRA 6579) | População estimada de cada município por ano | 2010–2025 |

**Desfecho principal:** óbitos por agressão (X85–Y09) ocorridos no município. A análise de sensibilidade inclui as mortes de intenção indeterminada (Y10–Y34).

**Mortes de intenção indeterminada.** Em Natal elas variam muito de ano para ano: 18 em 2023, 170 em 2025, quando houve 163 agressões. Parte da queda dos homicídios registrados pode ser mudança de classificação.

## Natal, por dia, 2010–2025

Desenho **case-crossover estratificado no tempo**: cada dia é comparado com os mesmos dias da semana do mesmo mês e ano. Isso remove tendência, sazonalidade e dia da semana. O modelo é uma Poisson condicional com feriados como controle. O período tem 5.844 dias e 4.021 óbitos no local.

| Variável | RR | IC 95% |
|---|---|---|
| Máxima, +1 °C | 1,048 | 0,997–1,101 (p = 0,064) |
| Máxima, +1 °C, incluindo indeterminadas | 1,045 | 1,002–1,089 (p = 0,039) |
| Chuva, +10 mm | 0,96 | 0,90–1,02 |
| Lua cheia vs nova | 1,01 | 0,89–1,16 |
| Feriado | 1,12 | 0,94–1,34 |

**Por período (máxima, +1 °C):**

| Período | RR | IC 95% |
|---|---|---|
| 2010–2019 (3.211 óbitos) | 1,03 | 0,97–1,09 |
| 2020–2025 (810 óbitos) | 1,11 | 1,00–1,24 |
| 2010–2025 (4.021 óbitos) | 1,05 | 1,00–1,10 |

**Por tipo (máxima, +1 °C):**

| Tipo | RR | IC 95% |
|---|---|---|
| Arma de fogo (3.369) | 1,055 | 0,999–1,115 |
| Via pública (3.141) | 1,053 | 0,996–1,113 |
| Vítima homem (3.770) | 1,053 | 1,001–1,108 |
| Domicílio (538) | 1,08 | 0,95–1,24 |
| Arma branca (340) | 1,04 | 0,89–1,23 |
| Vítima mulher (247) | 0,97 | 0,80–1,17 |

O calor acompanha os homicídios típicos: arma de fogo, na rua, com vítima homem. Os grupos pequenos ficam inconclusivos. Não dá para dizer que o calor mude o *tipo* de morte, só que o tipo mais comum acompanha o total.

**Quando:** o pico é às 20h, com 404 óbitos. Por dia da semana, o domingo tem 1.014 e a terça 750.

## Rio Grande do Norte, 167 municípios, 2010–2025

São 20.852 óbitos por agressão, 16.802 deles com local de ocorrência conhecido no município. O desenho é o mesmo case-crossover, com estratos município × ano × mês × dia da semana e erros agrupados por município. A temperatura da NASA POWER foi corrigida pela diferença de altitude entre a sede e a célula.

| Grupo | Óbitos | Municípios | RR por +1 °C | IC 95% |
|---|---|---|---|---|
| **RN inteiro** | 16.802 | 167 | **1,028** | 1,014–1,042 |
| Grandes (> 100 mil) | 8.006 | 4 | 1,037 | 1,004–1,071 |
| Médias (20–100 mil) | 5.165 | 24 | 1,017 | 0,994–1,040 |
| Pequenas (< 20 mil) | 3.631 | 139 | 1,031 | 1,000–1,063 |
| Clima mais ameno (litoral) | 8.393 | 49 | 1,044 | 1,007–1,083 |
| Intermediário | 5.694 | 49 | 1,019 | 0,999–1,039 |
| Mais quente (sertão) | 2.395 | 56 | 1,040 | 1,014–1,067 |
| Serra (≥ 500 m) | 320 | 13 | 0,99 | 0,91–1,07 |

Também foram testados:

- **Chuva, +10 mm:** RR 0,952 (0,923–0,981).
- **Dia muito quente (acima do percentil 90 da cidade):** RR 1,06 (0,99–1,14).

Interações com a temperatura:

- **Com o log da população:** p = 0,35.
- **Com o clima médio da cidade:** p = 0,57.

Nenhuma das duas é significativa. **O efeito do calor é o mesmo em cidades grandes e pequenas, quentes e amenas.**

**Taxas por 100 mil habitantes por ano:**

| Recorte | Taxa |
|---|---|
| Mossoró | 63,2 |
| Natal | 43,4 |
| Caicó | 31,1 |
| Martins, serra | 30,6 |
| Cidades grandes | 46,6 |
| Cidades médias | 40,4 |
| Cidades pequenas | 23,9 |
| Litoral ameno | 39,4 |
| Sertão quente | 28,9 |
| Serra | 19,3 |

O nível de violência segue o tamanho da cidade, não o clima.

## Machine learning

`scripts/ml_modelo.py` treina dois tipos de modelo `HistGradientBoosting` do scikit-learn sobre 975.948 município-dias.

**Contagem (perda de Poisson).** Prevê quantas mortes um município deve ter num dia.

- **Entradas:** cidade, mês, ano, dia da semana, feriado, anomalia de temperatura (máxima menos o normal da cidade no mês), chuva e iluminação da lua.
- **Clima aditivo:** o clima entra sem interagir com a cidade (`interaction_cst`), como indicou o estudo do RN.
- **Restrições monotônicas:** o calor só aumenta o risco e a chuva só reduz, de acordo com o case-crossover.

**Perfil (classificadores).** Para cada morte, estimam:

- o meio: arma de fogo, arma branca ou outros;
- o local: via pública, domicílio, hospital ou outro;
- o horário;
- o sexo e a faixa de idade da vítima.

**Validação.** Treino em 2010–2022 e teste em 2023–2025. Para a contagem a métrica é o desvio de Poisson; para os perfis, o log-loss.

| Modelo | Referência | Sem clima | Com clima |
|---|---|---|---|
| Mortes por dia (desvio) | 0,0933 (média da cidade) | 0,0903 | 0,0902 |
| Meio | 0,670 | 0,648 | 0,648 |
| Local | 1,309 | 1,272 | 1,272 |
| Horário | 1,343 | 1,343 | 1,344 |
| Sexo | 0,253 | 0,253 | 0,253 |
| Idade | 1,213 | 1,206 | 1,206 |

O que a validação mostra:

- O modelo ganha 3,3% sobre a média de cada cidade.
- O clima acrescenta 0,13%.
- A correlação mensal entre previsto e observado é 0,85.
- Para o perfil, cidade e mês ajudam a prever o meio, o local e a idade. Horário e sexo não melhoram, e o clima não acrescenta nada a nenhum deles.

**Exportação para a página.** Com as restrições, o modelo vira uma soma de tabelas e curvas, exportadas em `web/modelo.json`. A página soma essas tabelas no navegador e reproduz exatamente as previsões do modelo; a decomposição é conferida no script.

O modelo final é treinado em 2010–2025. O nível de cada cidade é calibrado para 2025: a razão observado/previsto em 2025 é encolhida para a razão estadual com peso de 10 óbitos. Com isso, Natal fica em 0,46 morte por dia no previsto, contra 0,45 no observado.

**Simulador.** A página deixa escolher:

- a cidade;
- o mês;
- a temperatura máxima;
- a chuva;
- a fase da lua;
- o dia da semana;
- se é feriado.

Ela mostra as mortes esperadas no dia, a chance de ao menos uma morte, o total em 30 dias e a contribuição de cada fator. Mostra também o meio, o local, o horário e o perfil mais prováveis.

## Umidade e El Niño (verão 2026–27)

**Umidade.** A umidade relativa diária dos 167 municípios foi baixada da NASA POWER (RH2M, 2010–2025).

| Modelo (case-crossover, RN) | RR | IC 95% |
|---|---|---|
| Umidade sozinha, +10 pontos | 0,933 | 0,900–0,966 (p < 0,001) |
| Junto com temperatura e chuva: máxima, +1 °C | 1,015 | 0,994–1,036 |
| Junto com temperatura e chuva: chuva, +10 mm | 0,974 | 0,937–1,012 |
| Junto com temperatura e chuva: umidade, +10 pontos | 0,973 | 0,917–1,031 |

Ar mais seco vem com mais mortes. Mas quando as três variáveis entram juntas, nenhuma fica significativa. No RN o dia seco é o dia quente e sem chuva, então os três efeitos não se separam: é o mesmo "tempo de verão seco".

No machine learning, a umidade piorou um pouco a previsão fora da amostra (desvio 0,09019 contra 0,09016). Por isso ela ficou fora do modelo publicado.

**Modo El Niño.** O site e a API (`/api/el-nino`) projetam as mortes de dezembro de 2026 a março de 2027 em cada cidade. Cada projeção usa o calendário real da temporada (dias da semana, feriados e fases da lua) e é comparada com um verão de clima normal. Há quatro cenários:

- **normal:** o clima de 2010–2025;
- **como 2015–16 e como 2023–24:** repetem os dias reais de temperatura, chuva e umidade dessas temporadas de El Niño forte;
- **previsão:** soma +1 °C à máxima de todos os dias e reduz a chuva em 30%. Os dois valores são ajustáveis e são suposições nossas, porque o boletim não dá números (ver abaixo). O +1 °C fica perto do que 2023–24 trouxe para Natal.

**Fontes da previsão, conferidas em 10/12/2026.** Do 6º boletim do [Painel El Niño 2026–2027](https://www.gov.br/inpe/pt-br/assuntos/ultimas-noticias/painel-el-nino-2026-2027-sexto-boletim-sobre-o-monitoramento-do-fenomeno-no-brasil-e-publicado/painel-el-nino-6-edicao.pdf) (novembro de 2026, INMET, INPE, ANA, Cemaden, SGB, Sedec e Censipam):

- 100% de chance de El Niño em dez/2026–fev/2027: 79% de ser muito forte e 19% de ser forte (98% forte ou muito forte). O CPC/NOAA também dá 79% para muito forte.
- O fenômeno deve persistir pelo menos até março–maio de 2027.
- Para o trimestre, há alta probabilidade de chuva abaixo da média em áreas do Nordeste e temperatura acima da média em grande parte do país. A seca no Nordeste deve se agravar.
- O boletim não dá anomalias em °C nem em mm para o Nordeste ou para o RN.

**Correções em relação ao resumo inicial das fontes:**

- **NOAA:** não se confirmou "mais de 81% de chance de El Niño forte a muito forte em jan–mar/2027". O boletim traz 79% de muito forte (98% forte ou muito forte) para dez–fev.
- **"+2 °C acima da média no PI, MA e BA" (INMET):** não aparece no boletim. A reportagem do O Globo sobre o alerta vermelho de onda de calor, com temperaturas de até 41 °C, não pôde ser lida na íntegra, por isso o número ficou como não verificado e deixou de ser o padrão do cenário.
- **"Picos de até 42 °C no interior do RN" (Emparn):** confirmado na [reportagem da Novo Notícias](https://novonoticias.com.br/el-nino-deve-intensificar-calor-no-rn-e-temperaturas-podem-chegar-a-42c-no-interior/) de 16/11/2026.
  - O meteorologista Gilmar Bistrot, da Emparn, prevê calor acima da média de dezembro a março.
  - Recordes de 39 a 41 °C são possíveis no Seridó, no Vale do Açu, no Alto Oeste e na Chapada do Apodi, e 42 °C em alguns pontos. Ele ressalva que isso não significa vários dias seguidos de calor extremo.
  - No litoral, o calor fica acima da média, com alívio das chuvas.
  - Ele prevê menos umidade no interior e risco de seca na estação chuvosa de fevereiro a maio de 2027.
  - A reportagem não dá números de chuva.

**Resultado para Natal no cenário previsão:**

| Estimativa | Mortes a mais em dez–mar | Variação |
|---|---|---|
| Machine learning | +0,2 (55,3 → 55,5) | +0,4% |
| RR do case-crossover | +1,8 | +3,2% |

O ML é mais conservador porque a sua curva de calor achata. A realidade provavelmente fica entre as duas estimativas.

**Os El Niños anteriores não deixaram o verão do RN uniformemente mais quente e seco.** É o que mostram os dados de reanálise:

- **2023–24:** Natal ficou cerca de 0,8 °C mais quente de janeiro a março.
- **2015–16:** a temperatura ficou quase normal, e dezembro e janeiro foram mais chuvosos.

Isso sugere que o maior efeito do El Niño no RN aparece na estação chuvosa (fevereiro a maio) do interior, mais do que na temperatura do verão. Repetindo esses verões, o modelo não prevê mudança relevante nas mortes.

## Natal, por mês, 2020–2026 (análise original)

Esta foi a primeira análise. Ela foi mantida como registro.

O RR de 1,39 por °C que ela encontrou no Sinesp **não se confirmou** com os dados diários de 2010–2025. A amostra de 72 meses era curta, e o período 2020–2025 mostra um efeito maior que o da década anterior.

### Dados

| Fonte | Variável | Período usado |
|---|---|---|
| Sinesp/MJSP (BancoVDE) | Vítimas de homicídio doloso, feminicídio, lesão corporal seguida de morte e latrocínio (CVLI) | jan/2020–out/2026 |
| SIM/DataSUS (painel) | Óbitos por agressão (X85–Y09), local de ocorrência = Natal | jan/2020–jun/2026 |
| Open-Meteo (reanálise ERA5) | Chuva diária e temperatura média diária no ponto −5,795; −35,209 | jan/2020–nov/2026 |

Variáveis climáticas mensais: chuva total (mm), temperatura média (°C) e dias com chuva ≥ 20 mm.

**Concordância entre as fontes.** As duas bases andam juntas: Pearson r = 0,87 e Spearman ρ = 0,89 (2020–2025, mensal). O SIM registra em média 18% mais mortes que o CVLI do Sinesp, com razão anual estável entre 1,11 e 1,27. Essa diferença é plausível, porque as duas bases classificam e localizam as mortes de formas diferentes. Por exemplo, casos que o Sinesp registra como "morte a esclarecer" podem entrar como agressão no SIM. Além disso, o SIM conta o óbito onde ele ocorreu: uma pessoa agredida em outro município que morre num hospital de Natal entra na conta de Natal.

**Meses incompletos.** O SIM de 2026 é preliminar. Os meses são descartados automaticamente quando o total nacional fica bem abaixo do padrão do ano (atraso de registro). Por isso julho de 2026 em diante ficou de fora. O Sinesp é usado até o último mês publicado.

![Série mensal](saida/figuras/1_serie_mensal.png)

### Métodos

1. **Correlação de Spearman**, bruta e entre resíduos depois de remover o efeito do mês do ano e a tendência linear.
2. **Regressão de Poisson** com efeitos fixos de ano e de mês do ano. Inclui offset do log do número de dias do mês e indicadores de Covid (mar/2020–dez/2021) e do mês do Carnaval. Os erros padrão são HAC (Newey-West, 3 defasagens), porque há autocorrelação leve nos resíduos.
   - *Especificações:* uma variável climática por modelo (testes principais, com correção de Bonferroni para 3 variáveis × 2 bases); chuva e temperatura juntas; cada variável junto com seu valor no mês anterior.
   - *Sensibilidade:* binomial negativa (a dispersão de Pearson fica entre 1,4 e 2,0). Os resultados praticamente não mudam.
   - *Escala:* com efeitos fixos de ano e de mês, o coeficiente é identificado pela **anomalia** climática, isto é, o quanto o mês foi mais quente ou mais chuvoso que o normal para aquele mês e ano. Por isso os efeitos são mostrados também por +1 DP dessa anomalia (0,23 °C; 44 mm; 1 dia de chuva forte).
3. **Estimativa fora da amostra.** O modelo é treinado em 2020–2024 e estima 2025; depois é treinado em 2020–2025 e estima 2026. Usa tendência linear no lugar do efeito fixo de ano e é comparado com e sem clima. Como usa o clima observado no próprio mês, é uma estimativa contemporânea, não uma previsão antecipada.

### Resultados

#### Associação (Poisson, 2020–2025, n = 72)

| Base | Variável | RR (unidade) | IC 95% | p | p Bonferroni | RR por +1 DP de anomalia |
|---|---|---|---|---|---|---|
| Sinesp | Temperatura | 1,39 (+1 °C) | 1,10–1,75 | 0,006 | 0,035 | 1,08 |
| Sinesp | Chuva | 0,98 (+100 mm) | 0,82–1,18 | 0,84 | 1,00 | 0,99 |
| Sinesp | Dias de chuva forte | 0,96 (+1 dia) | 0,90–1,04 | 0,31 | 1,00 | 0,96 |
| SIM | Temperatura | 1,19 (+1 °C) | 0,93–1,51 | 0,17 | 1,00 | 1,04 |
| SIM | Chuva | 0,95 (+100 mm) | 0,81–1,11 | 0,50 | 1,00 | 0,98 |
| SIM | Dias de chuva forte | 0,96 (+1 dia) | 0,90–1,02 | 0,18 | 1,00 | 0,96 |

Quando entram juntas no modelo do Sinesp, a temperatura do mês e a do mês anterior dividem o efeito: RR 1,27 (p = 0,07) e RR 1,37 (p = 0,049). As duas são muito correlacionadas, então não dá para separar o efeito imediato do efeito do mês anterior.

![Razões de taxas](saida/figuras/2_rr_forest.png)

#### Estimativa fora da amostra

| Base | Janela | Meses | EMA sem clima | EMA com clima | Ganho |
|---|---|---|---|---|---|
| Sinesp | 2025 (treino 2020–24) | 12 | 5,33 | 5,26 | +1,4% |
| Sinesp | 2026 (treino 2020–25) | 10 | 4,34 | 4,29 | +1,1% |
| SIM | 2025 (treino 2020–24) | 12 | 4,95 | 5,07 | −2,4% |
| SIM | 2026 (treino 2020–25) | 6 | 3,91 | 3,85 | +1,5% |

O clima não muda a qualidade da estimativa. O maior erro, com ou sem clima, é a **tendência**: o modelo extrapola a queda de 2020–2024 e subestima 2025 em cerca de 30% (146 vítimas observadas no Sinesp contra 100 estimadas). Também subestima 2026 (127 contra 91 até outubro).

![Observado e estimado](saida/figuras/3_estimado_observado.png)

## Limitações

- **Associação, não causa.** O desenho compara dias e cidades. Ele não explica por que uma pessoa comete uma agressão.
- **Poder estatístico.** Natal sozinha não basta para detectar um efeito de 3%; só o RN inteiro dá precisão.
- **Clima de reanálise.** As séries vêm do ERA5 e da NASA POWER (~50 km), não de estações do INMET. A serra é suavizada, mesmo com a correção de altitude.
- **Classificação que muda.** As mortes de intenção indeterminada oscilam muito em Natal.
- **Muitos testes.** Foram feitos vários grupos e especificações. Deve-se olhar o conjunto dos resultados, não um p isolado.
- **Só mortes.** O SIM não registra agressões sem morte, roubos e outros crimes.
- **Dados preliminares.** Os dados de 2026 ainda podem ser revisados e ficaram fora das análises diárias.
- **El Niño.** Os cenários de previsão são suposições sobre o clima, e a projeção mantém o nível de violência de 2025.
- **Machine learning.** O simulador dá o risco médio de um dia com aquelas condições, não uma previsão de um dia específico. A curva da lua é instável e deve ser lida como ruído.

## Reprodução

Ver [README.md](README.md).
