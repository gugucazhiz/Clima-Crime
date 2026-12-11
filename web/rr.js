// Seção "Como chegamos ao RR": fórmulas, conta passo a passo e tabelas de taxas e efeitos.
// Usada pelo site (dados da API) e pela página publicada (dados de data.json).
// montarSecaoRR(el, {rn, natal, mensal, municipios, anos})
//   rn: efeitos do case-crossover do RN; natal: efeitos diários de Natal;
//   mensal: efeitos da análise mensal 2020-2025; municipios: taxas por município.
window.montarSecaoRR = function (el, D) {
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const nf = (x, d = 1) => Number(x).toLocaleString('pt-BR', {minimumFractionDigits: d, maximumFractionDigits: d});
  const sg = (v, d = 1) => (v > 0 ? '+' : v < 0 ? '−' : '') + nf(Math.abs(v), d);
  const pc = (rr, d = 1) => sg((rr - 1) * 100, d) + '%';
  const pf = p => p < 0.001 ? '< 0,001' : nf(p, p < 0.01 ? 3 : 2);
  const ef = (a, g, v = 'tmax') => D.rn.find(e => e.analise === a && e.grupo === g && e.variavel === v);
  const t = ef('RN inteiro', 'todos');
  const beta = Math.log(t.rr), ep = (Math.log(t.ic95_sup) - Math.log(t.ic95_inf)) / (2 * 1.96), z = beta / ep;

  // ---- taxas
  const M = D.municipios, anos = D.anos;
  const grupo = (nome, f) => {
    const g = M.filter(f), ob = g.reduce((a, x) => a + x.obitos, 0), pop = g.reduce((a, x) => a + x.pop_media, 0);
    return {nome, ob, pop, n: g.length, taxa: ob / anos / pop * 1e5};
  };
  const cid = n => { const x = M.find(m => m.nome === n); return {nome: n, ob: x.obitos, pop: x.pop_media, n: 1, taxa: x.taxa_100mil_ano}; };
  const taxas = [
    grupo('RN inteiro', () => true),
    cid('Mossoró'), cid('Natal'), cid('Parnamirim'), cid('Caicó'), cid('Martins'),
    grupo('Cidades grandes (> 100 mil)', x => x.tamanho.startsWith('grande')),
    grupo('Cidades médias (20–100 mil)', x => x.tamanho.startsWith('média')),
    grupo('Cidades pequenas (< 20 mil)', x => x.tamanho.startsWith('pequena')),
    grupo('Litoral, clima mais ameno', x => x.clima === 'mais amena'),
    grupo('Clima intermediário', x => x.clima === 'intermediária'),
    grupo('Sertão, clima mais quente', x => x.clima === 'mais quente'),
    grupo('Serra (≥ 500 m)', x => x.clima.startsWith('serra')),
  ];
  const mo = taxas[1];

  // ---- efeitos
  const linhas = [
    ['RN inteiro', t, true],
    ['Cidades grandes (> 100 mil)', ef('Tamanho', 'grande (> 100 mil)')],
    ['Cidades médias (20–100 mil)', ef('Tamanho', 'média (20–100 mil)')],
    ['Cidades pequenas (< 20 mil)', ef('Tamanho', 'pequena (< 20 mil)')],
    ['Litoral, clima mais ameno', ef('Clima local', 'mais amena')],
    ['Clima intermediário', ef('Clima local', 'intermediária')],
    ['Sertão, clima mais quente', ef('Clima local', 'mais quente')],
    ['Serra (≥ 500 m)', ef('Clima local', 'serra (≥ 500 m)')],
  ].filter(l => l[1]).map(([n, e, forte]) => ({nome: n, ob: e.obitos, mun: e.municipios, rr: e.rr, lo: e.ic95_inf, hi: e.ic95_sup, p: e.p, forte}));
  const nt = D.natal.find(e => e.var === 'tmax' && e.desfecho === 'no_local');
  if (nt) linhas.push({nome: 'Natal sozinha (2010–2025)', ob: D.natal_obitos, mun: 1, rr: nt.rr, lo: nt.lo, hi: nt.hi, p: nt.p});
  const leitura = l => l.lo > 1 ? 'significativo' : l.hi < 1 ? 'significativo (redução)' : 'não significativo';
  const inter = k => D.rn.find(e => e.analise === 'Interação' && e.grupo === k);
  const iPop = inter('tmax_x_logpop'), iCli = inter('tmax_x_clima');
  const um = D.rn.filter(e => e.analise === 'Umidade');
  const m39 = (D.mensal || []).find(e => e.base === 'sinesp_cvli' && e.var === 'temp_media');

  const tab = (cab, corpo) => `<div class="scroll"><table><thead><tr>${cab.map(([h, n]) => `<th${n ? ' class="n"' : ''}>${h}</th>`).join('')}</tr></thead><tbody>${corpo}</tbody></table></div>`;

  el.innerHTML = `
<div class="two" style="margin-top:12px">
<div>
<h3>1. A taxa por 100 mil habitantes</h3>
<div class="formula"><var>taxa</var> = <var>óbitos</var> ÷ <var>anos</var> ÷ <var>população média</var> × 100.000</div>
<p class="sub">Exemplo, Mossoró: ${Math.round(mo.ob).toLocaleString('pt-BR')} óbitos ÷ ${anos} anos ÷ ${Math.round(mo.pop).toLocaleString('pt-BR')} habitantes × 100.000 = <b>${nf(mo.taxa)}</b> por 100 mil por ano. Os óbitos são as mortes por agressão (CID-10 X85–Y09) ocorridas no município, de ${2026 - anos} a 2025, segundo o SIM; a população é a média das estimativas anuais do IBGE.</p>
</div>
<div>${tab([['Recorte'], ['Municípios', 1], ['Óbitos', 1], ['População média', 1], ['Taxa', 1]],
    taxas.map(x => `<tr><td>${esc(x.nome)}</td><td class="n">${x.n}</td><td class="n">${Math.round(x.ob).toLocaleString('pt-BR')}</td><td class="n">${Math.round(x.pop).toLocaleString('pt-BR')}</td><td class="n"><b>${nf(x.taxa)}</b></td></tr>`).join(''))}
<p class="mut" style="margin-top:8px">Taxa: óbitos por agressão por 100 mil habitantes por ano, ${2026 - anos}–2025. Nos grupos, soma dos óbitos dividida pela soma das populações.</p></div>
</div>

<h3 style="margin-top:48px">2. O modelo: case-crossover com Poisson condicional</h3>
<div class="two" style="margin-top:12px">
<div>
<p>Cada dia é comparado só com dias parecidos: <b>a mesma cidade, o mesmo mês do mesmo ano e o mesmo dia da semana</b>. Esse grupo de dias é o <i>estrato</i>. Assim, tudo o que é fixo no estrato (tamanho e violência da cidade, estação do ano, tendência, fim de semana) se cancela, e sobra a diferença de temperatura entre dias vizinhos.</p>
<div class="formula">
<p><var>Y</var><sub><var>c</var>,<var>d</var></sub> ~ Poisson(<var>λ</var><sub><var>c</var>,<var>d</var></sub>)</p>
<p>log <var>λ</var><sub><var>c</var>,<var>d</var></sub> = <var>α</var><sub>estrato</sub> + <var>β</var> · <var>Tmax</var><sub><var>c</var>,<var>d</var></sub></p>
<p class="mut">estrato = município × ano × mês × dia da semana</p>
</div>
<p class="sub"><var>Y</var> é o número de mortes no município <var>c</var> no dia <var>d</var>, e <var>Tmax</var> é a temperatura máxima do dia (NASA POWER, corrigida pela altitude). Dado o total de mortes <var>n</var> do estrato, a chance de cada morte cair no dia <var>d</var> não depende mais de <var>α</var>:</p>
<div class="formula"><p>P(dia <var>d</var> | <var>n</var>) = e<sup><var>β</var>·<var>T</var><sub><var>d</var></sub></sup> ÷ Σ<sub><var>j</var> no estrato</sub> e<sup><var>β</var>·<var>T</var><sub><var>j</var></sub></sup></p></div>
<p class="sub">O <var>β</var> é o valor que torna mais provável a distribuição observada das mortes entre os dias (máxima verossimilhança, por Newton-Raphson). O erro-padrão é robusto e agrupado por município, para não fingir que dias da mesma cidade são independentes.</p>
</div>
<div>
<h3>3. De β para o RR</h3>
<div class="formula">
<p><var>RR</var> = e<sup><var>β</var></sup></p>
<p>IC 95% = e<sup><var>β</var> ± 1,96 · <var>EP</var></sup></p>
<p>efeito em % = (<var>RR</var> − 1) × 100</p>
<p>para <var>k</var> graus: <var>RR</var><sup><var>k</var></sup></p>
<p><var>p</var> = 2 · [1 − Φ(|<var>β</var> ÷ <var>EP</var>|)]</p>
</div>
<p class="sub"><b>A conta para o RN inteiro</b> (${t.obitos.toLocaleString('pt-BR')} óbitos, ${t.municipios} municípios):</p>
<div class="formula">
<p><var>β</var> = ${nf(beta, 4)} &nbsp; <var>EP</var> = ${nf(ep, 4)}</p>
<p><var>RR</var> = e<sup>${nf(beta, 4)}</sup> = <b>${nf(t.rr, 3)}</b> → <b>${pc(t.rr)} por °C</b></p>
<p>IC 95% = e<sup>${nf(beta, 4)} ± 1,96 × ${nf(ep, 4)}</sup> = ${nf(t.ic95_inf, 3)} a ${nf(t.ic95_sup, 3)} (${pc(t.ic95_inf)} a ${pc(t.ic95_sup)})</p>
<p><var>z</var> = ${nf(beta, 4)} ÷ ${nf(ep, 4)} = ${nf(z, 1)} → <var>p</var> ${pf(t.p).startsWith('<') ? pf(t.p) : '= ' + pf(t.p)}</p>
</div>
${tab([['Diferença de temperatura'], ['RR', 1], ['Aumento nas mortes', 1]],
    [1, 2, 3].map(k => `<tr><td>+${k} °C</td><td class="n">${nf(t.rr, 3)}${k > 1 ? `<sup>${k}</sup> = ${nf(Math.pow(t.rr, k), 3)}` : ''}</td><td class="n"><b>${pc(Math.pow(t.rr, k))}</b></td></tr>`).join(''))}
</div>
</div>

<h3 style="margin-top:48px">4. O efeito do calor em cada recorte (+1 °C na máxima)</h3>
${tab([['Recorte'], ['Óbitos', 1], ['Municípios', 1], ['RR', 1], ['IC 95%', 1], ['Por °C', 1], ['p', 1], ['Leitura']],
    linhas.map(l => `<tr${l.forte ? ' class="forte"' : ''}><td>${esc(l.nome)}</td><td class="n">${l.ob == null ? '–' : l.ob.toLocaleString('pt-BR')}</td><td class="n">${l.mun}</td><td class="n">${nf(l.rr, 3)}</td><td class="n">${nf(l.lo, 3)}–${nf(l.hi, 3)}</td><td class="n"><b>${pc(l.rr)}</b></td><td class="n">${pf(l.p)}</td><td>${leitura(l)}</td></tr>`).join(''))}
<p class="mut" style="margin-top:8px">“Significativo” quando o IC 95% não cruza 1. As diferenças entre grupos não são significativas: no teste de interação, o efeito do calor não muda com a população${iPop ? ` (p = ${pf(iPop.p)})` : ''} nem com o clima médio da cidade${iCli ? ` (p = ${pf(iCli.p)})` : ''}. A leitura correta é um efeito único, de cerca de ${nf((t.rr - 1) * 100, 0)}% por grau, em todo o estado.</p>

<h3 style="margin-top:48px">5. Dois cuidados</h3>
<div class="two" style="margin-top:12px">
<div>
<p><b>O ${m39 ? pc(m39.rr, 0) : '+39%'} do início do trabalho não vale mais.</b> A análise mensal de Natal, só com 2020–2025 (72 meses), tinha dado ${m39 ? `RR ${nf(m39.rr, 2)} por °C no Sinesp (IC ${nf(m39.lo, 2)}–${nf(m39.hi, 2)})` : 'cerca de +39% por grau'}. Era exagero da amostra curta: com 16 anos de dados diários e o estado inteiro, o efeito caiu para ${pc(t.rr)} por grau.</p>
<p class="sub"><b>Calor, seca e falta de chuva andam juntos.</b> Com a umidade no mesmo modelo, nenhum efeito fica significativo, porque no RN o dia quente também é seco e sem chuva. O mais honesto é dizer que <i>dias quentes e secos de verão</i> têm cerca de ${nf((t.rr - 1) * 100, 0)}% mais mortes por grau.</p>
</div>
<div>${um.length ? tab([['Modelo'], ['Variável'], ['RR', 1], ['IC 95%', 1], ['p', 1]],
    um.map(e => `<tr><td>${e.grupo === 'sozinha' ? 'Umidade sozinha' : 'Temperatura, chuva e umidade juntas'}</td><td>${e.variavel === 'tmax' ? 'máxima, +1 °C' : e.variavel === 'chuva_mm' ? 'chuva, +10 mm' : 'umidade, +10 pontos'}</td><td class="n">${nf(e.rr, 3)}</td><td class="n">${nf(e.ic95_inf, 3)}–${nf(e.ic95_sup, 3)}</td><td class="n">${pf(e.p)}</td></tr>`).join('')) : ''}</div>
</div>`;
};
