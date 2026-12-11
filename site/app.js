// Calor, chuva e mortes: o site consome a API do projeto (api/main.py).
{
const API = (window.API_URL || (['localhost', '127.0.0.1'].includes(location.hostname) && location.port !== '8000' ? 'http://localhost:8000' : '')).replace(/\/$/, '');
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const nf = (x, d = 1) => Number(x).toLocaleString('pt-BR', {minimumFractionDigits: d, maximumFractionDigits: d});
const pct = (m, d = 0) => (m >= 1 ? '+' : '−') + nf(Math.abs(m - 1) * 100, d) + '%';
const MESES = ['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro'];
const DIAS = ['seg','ter','qua','qui','sex','sáb','dom'];
const DIAS_API = ['seg','ter','qua','qui','sex','sab','dom'];
const DIAS_L = ['segunda-feira','terça-feira','quarta-feira','quinta-feira','sexta-feira','sábado','domingo'];
const FASES = ['nova', 'crescente', 'cheia', 'minguante'];
const ATALHOS = ['Natal', 'Mossoró', 'Parnamirim', 'Caicó', 'Martins'];

$('#link-api').href = (API || location.origin) + '/docs';

async function api(rota, opts) {
  const r = await fetch(API + rota, opts);
  if (!r.ok) throw new Error(`${r.status} ${rota}`);
  return r.json();
}

function moonSvg(f) {
  const lit = '#F2F2F2', dark = '#3A3A3A';
  if (f === 'nova') return `<svg viewBox="0 0 26 26" aria-hidden="true"><circle cx="13" cy="13" r="11" fill="${dark}" stroke="#777"/></svg>`;
  if (f === 'cheia') return `<svg viewBox="0 0 26 26" aria-hidden="true"><circle cx="13" cy="13" r="11" fill="${lit}"/></svg>`;
  const d = f === 'crescente' ? 'M13 2 A11 11 0 0 1 13 24 Z' : 'M13 2 A11 11 0 0 0 13 24 Z';
  return `<svg viewBox="0 0 26 26" aria-hidden="true"><circle cx="13" cy="13" r="11" fill="${dark}"/><path d="${d}" fill="${lit}"/></svg>`;
}

// No plano gratuito do Render a API "dorme" e leva até um minuto para acordar.
async function iniciar() {
  const aviso = setTimeout(() => {
    $('#carregando').textContent = 'Acordando a API… no plano gratuito do Render isso pode levar até um minuto.';
  }, 4000);
  try {
    const cidades = await api('/api/cidades');
    clearTimeout(aviso);
    $('#carregando').remove();
    $('#sim').hidden = false;
    iniciarSimulador(cidades);
    iniciarElNino(cidades);
  } catch (e) {
    clearTimeout(aviso);
    $('#carregando').innerHTML = 'Não foi possível falar com a API. <button type="button" class="reset" id="tentar">Tentar de novo</button>';
    $('#tentar').onclick = () => { $('#carregando').textContent = 'Conectando à API…'; iniciar(); };
    return;
  }
  resultados().catch(e => console.error('resultados', e));
}
iniciar();

function iniciarSimulador(C) {
  $('#cid').innerHTML = C.map((c, i) => `<option value="${i}">${esc(c.nome)}</option>`).join('');
  $('#mes').innerHTML = MESES.map((m, i) => `<option value="${i}">${m[0].toUpperCase() + m.slice(1)}</option>`).join('');
  const idxNome = n => C.findIndex(c => c.nome === n);
  $('#atalhos').innerHTML = ATALHOS.filter(n => idxNome(n) >= 0).map(n => `<button type="button" class="chip" data-c="${idxNome(n)}">${esc(n)}</button>`).join('');
  $('#lua').innerHTML = FASES.map((f, i) => `<button type="button" class="chip" data-l="${i}" aria-pressed="false">${moonSvg(f)}${f}</button>`).join('');
  $('#dow').innerHTML = DIAS.map((d, i) => `<button type="button" class="chip" data-d="${i}" aria-pressed="false" aria-label="${DIAS_L[i]}">${d}</button>`).join('');

  const hoje = new Date();
  const S = {cod: '240810', mes: hoje.getMonth(), anom: 0, chuva: 0, lua: 2, dow: (hoje.getDay() + 6) % 7, fer: false};
  try { Object.assign(S, JSON.parse(localStorage.getItem('sim-clima-api') || '{}')); } catch (e) {}
  let ci = C.findIndex(c => c.cod === S.cod);
  if (ci < 0) ci = idxNome('Natal');
  const cid = () => C[ci];
  const normal = () => cid().normal[S.mes];

  function syncControles() {
    const c = cid();
    $('#cid').value = ci;
    $('#mes').value = S.mes;
    const lo = c.tmin[S.mes], hi = c.tmax[S.mes], n = normal();
    const t = $('#temp');
    t.min = lo; t.max = hi;
    let T = Math.round((n + S.anom) * 2) / 2;
    T = Math.min(hi, Math.max(lo, T));
    t.value = T;
    S.anom = T - n;
    t.style.setProperty('--p', ((T - lo) / (hi - lo) * 100) + '%');
    $('#temp-min').textContent = nf(lo, 0) + ' °C';
    $('#temp-max').textContent = nf(hi, 0) + ' °C';
    $('#temp-norm').textContent = 'normal ' + nf(n) + ' °C';
    const a = S.anom;
    $('#temp-v').textContent = nf(T) + ' °C · ' + (Math.abs(a) < 0.25 ? 'normal para o mês' : (a > 0 ? '+' : '−') + nf(Math.abs(a)) + ' °C do normal');
    const ch = $('#chuva');
    ch.value = S.chuva;
    ch.style.setProperty('--p', (S.chuva / 80 * 100) + '%');
    $('#chuva-v').textContent = S.chuva === 0 ? 'sem chuva' : nf(S.chuva, 0) + ' mm';
    document.querySelectorAll('#atalhos .chip').forEach(b => b.setAttribute('aria-pressed', +b.dataset.c === ci));
    document.querySelectorAll('#lua .chip').forEach(b => b.setAttribute('aria-pressed', +b.dataset.l === S.lua));
    document.querySelectorAll('#dow .chip').forEach(b => b.setAttribute('aria-pressed', +b.dataset.d === S.dow));
    $('#fer').checked = S.fer;
    return T;
  }

  function mostrar(r) {
    const L = r.mortes_esperadas, c = r.cidade;
    $('#lam').textContent = L >= 10 ? nf(L, 1) : nf(L, 2);
    $('#lam-k').textContent = `mortes esperadas em ${c.nome}` + (L < 1 && L > 0 ? `, cerca de uma a cada ${nf(1 / L, 0)} dias assim` : ' nesse dia');
    const v = r.variacao_vs_tipico;
    $('#cmp').textContent = Math.abs(v) < 0.005 ? `Igual a um dia típico de ${r.entrada.mes_nome}` : `${pct(1 + v)} em relação a um dia típico de ${r.entrada.mes_nome}`;
    $('#f-p').textContent = nf(r.chance_ao_menos_uma * 100, 0) + '%';
    $('#f-30').textContent = nf(r.mortes_30_dias, r.mortes_30_dias < 10 ? 1 : 0);
    const mr = r.media_real_dia.valor ?? r.media_real_dia.periodo_todo, mt = r.media_real_dia.periodo_todo;
    $('#f-hist').textContent = nf(mr, mr < 0.1 ? 3 : 2);
    $('#f-hist-l').textContent = `média real por dia em ${r.media_real_dia.ano_ref} (em 2010–2025: ${nf(mt, mt < 0.1 ? 3 : 2)})`;
    $('#mini-a').textContent = `${c.nome}: ${$('#lam').textContent} mortes/dia`;
    $('#mini-b').textContent = $('#f-p').textContent + ' de chance';
    const ESC = 40;
    $('#fac').innerHTML = r.fatores.map(f => {
      const m = f.multiplicador, p = Math.max(-ESC, Math.min(ESC, (m - 1) * 100)), w = Math.abs(p) / ESC * 50;
      const st = p >= 0 ? `left:50%;width:${w}%;background:var(--red)` : `right:50%;width:${w}%;background:var(--pale)`;
      return `<div class="frow"><span>${esc(f.descricao)}</span><span class="bar"><i style="${st}"></i></span><span class="v">${Math.abs(m - 1) < 0.0005 ? '0%' : pct(m, 1)}</span></div>`;
    }).join('');
    $('#prof').innerHTML = Object.values(r.perfil).map(p => `<div class="pb"><h3>${esc(p.titulo)}</h3>` + p.probabilidades.map(x =>
      `<div class="prow${x.rotulo === p.mais_provavel ? ' top1' : ''}"><span>${esc(x.rotulo)}</span><span class="t"><i style="width:${(x.probabilidade * 100).toFixed(1)}%"></i></span><span class="v">${nf(x.probabilidade * 100, 0)}%</span></div>`).join('') + '</div>').join('');
  }

  // Cada mudança pede uma previsão nova à API; pedidos antigos são cancelados.
  let ctrl = null, timer = null;
  function render() {
    const T = syncControles();
    S.cod = cid().cod;
    try { localStorage.setItem('sim-clima-api', JSON.stringify(S)); } catch (e) {}
    clearTimeout(timer);
    timer = setTimeout(async () => {
      ctrl?.abort();
      ctrl = new AbortController();
      const q = new URLSearchParams({cidade: S.cod, mes: S.mes + 1, temperatura: T, chuva: S.chuva,
        lua: FASES[S.lua], dia: DIAS_API[S.dow], feriado: S.fer});
      $('.res').classList.add('busy');
      try {
        mostrar(await api('/api/previsao?' + q, {signal: ctrl.signal}));
        $('.res').classList.remove('busy');
      } catch (e) {
        if (e.name !== 'AbortError') { $('.res').classList.remove('busy'); $('#lam-k').textContent = 'A API não respondeu. Mude algum controle para tentar de novo.'; }
      }
    }, 120);
  }

  $('#cid').addEventListener('change', e => { ci = +e.target.value; render(); });
  $('#mes').addEventListener('change', e => { S.mes = +e.target.value; render(); });
  $('#temp').addEventListener('input', e => { S.anom = +e.target.value - normal(); render(); });
  $('#chuva').addEventListener('input', e => { S.chuva = +e.target.value; render(); });
  $('#fer').addEventListener('change', e => { S.fer = e.target.checked; render(); });
  $('#atalhos').addEventListener('click', e => { const b = e.target.closest('[data-c]'); if (b) { ci = +b.dataset.c; render(); } });
  $('#lua').addEventListener('click', e => { const b = e.target.closest('[data-l]'); if (b) { S.lua = +b.dataset.l; render(); } });
  $('#dow').addEventListener('click', e => { const b = e.target.closest('[data-d]'); if (b) { S.dow = +b.dataset.d; render(); } });
  $('#reset').addEventListener('click', () => { Object.assign(S, {anom: 0, chuva: 0, lua: 2, fer: false}); render(); });
  render();
}

// ---------------- modo El Niño ----------------
const CENARIOS = [
  ['normal', 'Verão normal', 'O clima médio de dezembro a março em 2010–2025.'],
  ['2015-16', 'Como 2015–16', 'Repete, dia a dia, a temperatura, a chuva e a umidade do verão de 2015–16, o El Niño mais forte dos dados.'],
  ['2023-24', 'Como 2023–24', 'Repete, dia a dia, o clima do verão de 2023–24, o El Niño forte mais recente.'],
  ['previsao', 'Previsão 2026–27', 'O verão normal com a máxima de todos os dias acima do normal e menos chuva, como prevê o Painel El Niño. O boletim não dá números: os padrões (+1 °C, −30% de chuva) são suposições nossas. Ajuste os dois.'],
];

function iniciarElNino(C) {
  const st = {cod: '240810', cen: 'previsao', t: 1, c: 70};
  $('#en-cid').innerHTML = C.map(c => `<option value="${c.cod}">${esc(c.nome)}</option>`).join('');
  $('#en-cen').innerHTML = CENARIOS.map(([k, n]) => `<button type="button" class="chip" data-k="${k}" aria-pressed="false">${n}</button>`).join('');
  $('#en').hidden = false;
  const cel = (a, b, d = 1, maisRuim = 1) => {
    if (b == null) return `<td class="n">${nf(a, d)} → –</td>`;
    const x = (b - a) * maisRuim;
    return `<td class="n ${Math.abs(b - a) < (d ? 0.05 : 0.5) ? '' : x > 0 ? 'up' : 'dn'}">${nf(a, d)} → ${nf(b, d)}</td>`;
  };
  const sn = (v, d, un) => (Math.abs(v) < 0.5 * 10 ** -d ? '' : v > 0 ? '+' : '−') + nf(Math.abs(v), d) + un;

  function mostrar(r) {
    const d = r.diferenca;
    $('#en-dif').textContent = (d >= 0 ? '+' : '−') + nf(Math.abs(d), Math.abs(d) < 10 ? 1 : 0);
    $('#en-dif-k').textContent = `mortes ${d >= 0 ? 'a mais' : 'a menos'} em ${r.cidade.nome} de dezembro a março, contra um verão normal, pelo machine learning`;
    $('#en-cmp').textContent = `${nf(r.mortes_cenario, r.mortes_cenario < 10 ? 1 : 0)} esperadas no cenário e ${nf(r.mortes_verao_normal, r.mortes_verao_normal < 10 ? 1 : 0)} num verão normal (${pct(1 + r.variacao, 1)})`;
    const cc = r.pelo_case_crossover;
    $('#en-cc').innerHTML = `<p class="num">${sn(cc.diferenca, Math.abs(cc.diferenca) < 10 ? 1 : 0, '')}</p><p class="l">pela estimativa estatística do estudo (${pct(cc.rr_tmax_por_grau, 1)} por °C, ${pct(Math.pow(cc.rr_chuva_por_10mm, 1), 1)} a cada 10 mm de chuva): ${pct(1 + cc.variacao, 1)}. O machine learning, acima, é mais conservador: a curva de calor dele é mais achatada. A verdade provavelmente está entre os dois.</p>`;
    $('#en-tab').innerHTML = '<thead><tr><th>Mês</th><th class="n">Máxima média, °C</th><th class="n">Dia mais quente, °C</th><th class="n">Chuva, mm</th><th class="n">Umidade, %</th><th class="n">Mortes</th></tr></thead><tbody>'
      + r.meses.map(m => {
        const a = m.clima_normal, b = m.clima_cenario;
        return `<tr><td>${m.mes_nome.slice(0, 3)}</td>${cel(a.tmax, b.tmax)}${cel(a.tmax_quente, b.tmax_quente)}`
          + `${cel(a.chuva_mm, b.chuva_mm, 0, -1)}${cel(a.umidade, b.umidade, 0, -1)}${cel(m.mortes_normal, m.mortes_cenario, 1)}</tr>`;
      }).join('') + '</tbody>';
    const H = r.el_ninos_anteriores;
    const media = (v) => v.reduce((a, b) => a + b, 0) / v.length;
    $('#en-hist').innerHTML = ['2015-16', '2023-24'].map(k => {
      const h = H[k], dt = media(h.delta_t), fc = media(h.fator_chuva), du = media(h.delta_umidade);
      return `<div><p class="num">${sn(dt, 1, ' °C')}</p><p class="l"><b>${k.replace('-', '–')}</b> (${esc(h.rotulo)}): máxima média de dez–mar em relação ao normal; chuva ${pct(fc, 0)}, umidade ${sn(du, 0, ' pontos')}</p></div>`;
    }).join('');
    const quente = Math.max(...r.meses.map(m => m.clima_cenario.tmax_quente));
    $('#en-aviso').textContent = r.aviso + ` Neste cenário, os dias mais quentes de ${r.cidade.nome} chegam a cerca de ${nf(quente, 0)} °C.`;
    if (!$('#en-fontes').innerHTML) {
      $('#en-fontes').innerHTML = '<thead><tr><th>Órgão / fonte</th><th>Horizonte</th><th>O que prevê</th><th>Situação</th></tr></thead><tbody>'
        + r.fontes_previsao.map(f => `<tr><td>${f.link ? `<a href="${esc(f.link)}" target="_blank" rel="noopener">${esc(f.fonte)}</a>` : esc(f.fonte)}</td><td style="white-space:nowrap">${esc(f.horizonte)}</td><td>${esc(f.previsao)}</td><td style="white-space:nowrap">${f.verificado ? 'Verificado' : '<b>Não verificado</b>'}</td></tr>`).join('') + '</tbody>';
    }
  }

  let ctrl = null, timer = null;
  function render() {
    $('#en-cid').value = st.cod;
    document.querySelectorAll('#en-cen .chip').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === st.cen));
    $('#en-desc').textContent = CENARIOS.find(c => c[0] === st.cen)[2];
    $('#en-f-t').hidden = $('#en-f-c').hidden = st.cen !== 'previsao';
    const pc = (el, v, lo, hi) => el.style.setProperty('--p', ((v - lo) / (hi - lo) * 100) + '%');
    $('#en-t').value = st.t; pc($('#en-t'), st.t, 0, 4);
    $('#en-c').value = st.c; pc($('#en-c'), st.c, 0, 150);
    $('#en-t-v').textContent = st.t ? '+' + nf(st.t) + ' °C' : 'normal';
    $('#en-c-v').textContent = st.c === 100 ? 'normal' : st.c === 0 ? 'sem chuva' : pct(st.c / 100, 0);
    clearTimeout(timer);
    timer = setTimeout(async () => {
      ctrl?.abort();
      ctrl = new AbortController();
      const q = new URLSearchParams({cidade: st.cod, cenario: st.cen, delta_t: st.t, fator_chuva: st.c / 100});
      $('#en-res').classList.add('busy');
      try {
        mostrar(await api('/api/el-nino?' + q, {signal: ctrl.signal}));
        $('#en-res').classList.remove('busy');
      } catch (e) {
        if (e.name !== 'AbortError') { $('#en-res').classList.remove('busy'); $('#en-dif-k').textContent = 'A API não respondeu. Mude algum controle para tentar de novo.'; }
      }
    }, 120);
  }
  $('#en-cid').addEventListener('change', e => { st.cod = e.target.value; render(); });
  $('#en-cen').addEventListener('click', e => { const b = e.target.closest('[data-k]'); if (b) { st.cen = b.dataset.k; render(); } });
  $('#en-t').addEventListener('input', e => { st.t = +e.target.value; render(); });
  $('#en-c').addEventListener('input', e => { st.c = +e.target.value; render(); });
  render();
}

function forest(el, rows, lo, hi, ticks) {
  const X = v => (Math.log(v) - Math.log(lo)) / (Math.log(hi) - Math.log(lo)) * 100;
  el.innerHTML = rows.map(r => {
    const sig = r.lo > 1 || r.hi < 1;
    return `<div class="fr${sig ? ' sig' : ''}" style="--one:${X(1)}%"><span>${esc(r.nome)}</span><span class="tr"><i style="left:${X(Math.max(r.lo, lo))}%;width:${X(Math.min(r.hi, hi)) - X(Math.max(r.lo, lo))}%"></i><b style="left:${X(r.rr)}%"></b></span><span class="v">${nf(r.rr, 2)} <small>(${nf(r.lo, 2)}–${nf(r.hi, 2)})</small></span></div>`;
  }).join('') + `<div class="axis"><span></span><div>${ticks.map(t => `<span style="left:${X(t)}%">${nf(t, t % 1 ? 2 : 1)}</span>`).join('')}</div><span></span></div>`;
}

async function resultados() {
  const [R, E, mun, N, V] = await Promise.all(['/api/resultados/resumo', '/api/resultados/efeitos',
    '/api/resultados/municipios', '/api/resultados/natal', '/api/modelo/validacao'].map(r => api(r)));

  window.montarSecaoRR($('#rr-conteudo'), {rn: E.rn, natal: E.natal, mensal: E.mensal, municipios: mun,
    anos: (+N.fim.slice(0, 4)) - (+N.inicio.slice(0, 4)) + 1, natal_obitos: N.obitos_no_local});
  const ef = (a, g, v = 'tmax') => E.rn.find(e => e.analise === a && e.grupo === g && e.variavel === v);
  const rr = e => ({rr: e.rr, lo: e.ic95_inf, hi: e.ic95_sup});
  const t = R.calor_rn, ch = R.chuva_rn, lua = R.lua_natal;
  $('#k-pct').textContent = nf((t.rr - 1) * 100, 0) + '%';
  $('#krow').innerHTML = [
    [pct(t.rr, 1), `por +1 °C na máxima do dia, no RN (IC ${nf(t.ic95_inf, 3)}–${nf(t.ic95_sup, 3)})`],
    [pct(ch.rr, 1), 'a cada 10 mm de chuva: com chuva, menos gente na rua'],
    [nf(lua.rr, 2), `razão lua cheia vs nova em Natal (IC ${nf(lua.lo, 2)}–${nf(lua.hi, 2)}): sem efeito`],
    ['+' + nf(R.ml_ganho_clima_pct, 1) + '%', 'é o que o clima acrescenta à previsão do machine learning']
  ].map(([n, l]) => `<div><p class="num">${n}</p><p class="l">${l}</p></div>`).join('');

  forest($('#fo-rn'), [
    ['RN inteiro', ef('RN inteiro', 'todos')], ['Cidades grandes (> 100 mil)', ef('Tamanho', 'grande (> 100 mil)')],
    ['Cidades médias', ef('Tamanho', 'média (20–100 mil)')], ['Cidades pequenas (< 20 mil)', ef('Tamanho', 'pequena (< 20 mil)')],
    ['Litoral, clima mais ameno', ef('Clima local', 'mais amena')], ['Clima intermediário', ef('Clima local', 'intermediária')],
    ['Sertão, clima mais quente', ef('Clima local', 'mais quente')], ['Serra (poucos casos)', ef('Clima local', 'serra (≥ 500 m)')]
  ].map(([n, e]) => ({nome: n, ...rr(e)})), 0.88, 1.12, [0.9, 1, 1.1]);
  const per = E.periodos.filter(e => e.variavel === 'tmax' && e.desfecho === 'no_local');
  forest($('#fo-per'), per.map(e => ({nome: e.periodo.replace('-', '–') + ' · ' + e.obitos.toLocaleString('pt-BR') + ' óbitos', ...rr(e)})), 0.9, 1.3, [0.9, 1, 1.1, 1.2]);
  const NN = {chuva_mm: 'Chuva, +10 mm', chuva_forte: 'Chuva forte (≥ 20 mm)', lua: 'Lua cheia vs nova', luz_lua: 'Luz da lua, céu limpo', feriado: 'Feriado'};
  const nat = Object.keys(NN).map(v => E.natal.find(e => e.var === v)).filter(Boolean);
  forest($('#fo-nat'), nat.map(e => ({nome: NN[e.var], rr: e.rr, lo: e.lo, hi: e.hi})), 0.7, 1.45, [0.75, 1, 1.25]);

  const anos = (+N.fim.slice(0, 4)) - (+N.inicio.slice(0, 4)) + 1;
  const taxa = f => { const g = mun.filter(f); return g.reduce((a, x) => a + x.obitos, 0) / anos / g.reduce((a, x) => a + x.pop_media, 0) * 1e5; };
  const tx = n => mun.find(x => x.nome === n).taxa_100mil_ano;
  const barras = [['Mossoró', tx('Mossoró'), 1], ['Natal', tx('Natal'), 1], ['Caicó', tx('Caicó'), 1], ['Martins (serra)', tx('Martins'), 1],
    ['Cidades grandes', taxa(x => x.tamanho.startsWith('grande')), 0], ['Cidades médias', taxa(x => x.tamanho.startsWith('média')), 0],
    ['Cidades pequenas', taxa(x => x.tamanho.startsWith('pequena')), 0], ['Litoral ameno', taxa(x => x.clima === 'mais amena'), 0],
    ['Sertão quente', taxa(x => x.clima === 'mais quente'), 0], ['Serra', taxa(x => x.clima.startsWith('serra')), 0]];
  const mx = Math.max(...barras.map(b => b[1]));
  $('#taxas').innerHTML = barras.map(([n, v, c], i) => `<div class="hrow${c ? ' c' : ''}${i === 4 ? ' gap' : ''}"><span>${esc(n)}</span><span class="t"><i style="width:${v / mx * 100}%"></i></span><span class="v">${nf(v, 1)}</span></div>`).join('');

  const cols = [['nome', 'Município', 0], ['pop_media', 'População', 1], ['obitos', 'Óbitos', 1], ['taxa_100mil_ano', 'Por 100 mil/ano', 1], ['tmax_media', 'Máxima média', 1], ['clima', 'Clima', 0]];
  let ord = ['taxa_100mil_ano', -1];
  const tab = $('#tab-mun');
  const desenhaTab = () => {
    const [k, s] = ord;
    const linhas = [...mun].sort((a, b) => (typeof a[k] === 'string' ? a[k].localeCompare(b[k], 'pt-BR') : a[k] - b[k]) * s);
    tab.innerHTML = '<thead><tr>' + cols.map(([k2, n, num]) => `<th class="${num ? 'n' : ''}"><button type="button" data-k="${k2}">${n}${k2 === k ? (s > 0 ? ' ↑' : ' ↓') : ''}</button></th>`).join('') + '</tr></thead><tbody>'
      + linhas.map(x => `<tr><td>${esc(x.nome)}</td><td class="n">${Math.round(x.pop_media).toLocaleString('pt-BR')}</td><td class="n">${x.obitos.toLocaleString('pt-BR')}</td><td class="n">${nf(x.taxa_100mil_ano, 1)}</td><td class="n">${nf(x.tmax_media, 1)} °C</td><td>${esc(x.clima)}</td></tr>`).join('') + '</tbody>';
  };
  tab.addEventListener('click', e => { const b = e.target.closest('[data-k]'); if (!b) return; ord = [b.dataset.k, ord[0] === b.dataset.k ? -ord[1] : (b.dataset.k === 'nome' || b.dataset.k === 'clima' ? 1 : -1)]; desenhaTab(); });
  desenhaTab();

  const hora = N.hora, sem = N.semana;
  const colsHtml = (v, red, lab) => { const m = Math.max(...v); return v.map((x, i) => `<div class="${red(i) ? 'r' : ''}" style="height:${x / m * 88}%" title="${lab(i)}: ${x}">${x === m ? `<span>${x}</span>` : ''}</div>`).join(''); };
  $('#hora').innerHTML = colsHtml(hora, i => i >= 18 || i <= 1, i => i + 'h');
  $('#hora').setAttribute('role', 'img');
  $('#hora').setAttribute('aria-label', `Óbitos por hora em Natal; pico às ${hora.indexOf(Math.max(...hora))}h com ${Math.max(...hora)}`);
  $('#hora-l').innerHTML = hora.map((_, i) => `<span>${i % 3 === 0 ? i + 'h' : ''}</span>`).join('');
  $('#semana').innerHTML = sem.map((x, i) => `<div class="${i >= 5 ? 'r' : ''}" style="height:${x / Math.max(...sem) * 88}%"><span>${x}</span></div>`).join('');
  $('#semana').setAttribute('role', 'img');
  $('#semana').setAttribute('aria-label', 'Óbitos por dia da semana em Natal: ' + sem.map((x, i) => DIAS[i] + ' ' + x).join(', '));
  $('#semana-l').innerHTML = DIAS.map(d => `<span>${d}</span>`).join('');

  const pl = V.perfil_logloss;
  const NOMES = {meio: 'Meio', local: 'Local do óbito', horario: 'Horário', sexo: 'Sexo da vítima', idade: 'Idade da vítima'};
  $('#tab-val').innerHTML = '<thead><tr><th>Modelo</th><th class="n">Referência</th><th class="n">Sem clima</th><th class="n">Com clima</th></tr></thead><tbody>'
    + `<tr><td>Mortes por dia (desvio de Poisson)</td><td class="n">${nf(V.media_cidade.desvio_poisson, 4)}</td><td class="n">${nf(V.sem_clima.desvio_poisson, 4)}</td><td class="n">${nf(V.com_clima.desvio_poisson, 4)}</td></tr>`
    + Object.keys(NOMES).map(k => `<tr><td>${NOMES[k]} (log-loss)</td><td class="n">${nf(pl[k].base, 3)}</td><td class="n">${nf(pl[k].sem_clima, 3)}</td><td class="n">${nf(pl[k].com_clima, 3)}</td></tr>`).join('')
    + `<tr><td>Correlação mensal, previsto × observado</td><td class="n">${nf(V.media_cidade.corr_mensal, 2)}</td><td class="n">${nf(V.sem_clima.corr_mensal, 2)}</td><td class="n">${nf(V.com_clima.corr_mensal, 2)}</td></tr></tbody>`;

  const svg = $('#serie'), serie = N.serie_mensal;
  const draw = () => {
    const W = svg.clientWidth, H = svg.clientHeight, ml = 34, mr = W < 520 ? 64 : 80, mt = 12, mb = 30;
    const n = serie.length, X = i => ml + (W - ml - mr) * i / (n - 1), Y = v => H - mb - (H - mb - mt) * v / 40;
    const linha = k => { let d = '', on = false; serie.forEach((s, i) => { if (s[k] == null) { on = false; return; } d += (on ? 'L' : 'M') + X(i).toFixed(1) + ',' + Y(s[k]).toFixed(1); on = true; }); return d; };
    const ult = k => { let i = n - 1; while (serie[i][k] == null) i--; return i; };
    const a0 = +serie[0].mes.slice(0, 4), a1 = +serie[n - 1].mes.slice(0, 4);
    let g = '';
    for (const v of [0, 10, 20, 30, 40]) g += `<line x1="${ml}" x2="${W - mr}" y1="${Y(v)}" y2="${Y(v)}" stroke="${v ? '#D8D8D8' : '#999'}"/><text x="${ml - 8}" y="${Y(v) + 5}" text-anchor="end" fill="#666">${v}</text>`;
    for (let a = a0; a <= a1; a++) { if (W < 520 && (a - a0) % 2) continue; const i = (a - a0) * 12; g += `<text x="${X(i)}" y="${H - 8}" fill="#555">${a}</text>`; }
    const is = ult('sinesp'), im = ult('sim');
    g += `<path d="${linha('sinesp')}" fill="none" stroke="#4A4A4A" stroke-width="2"/><path d="${linha('sim')}" fill="none" stroke="#E63B3B" stroke-width="2"/>`;
    g += `<text x="${X(is) + 8}" y="${Y(serie[is].sinesp) + 5}" fill="#141414" font-weight="700">Sinesp</text><text x="${X(im) + 8}" y="${Y(serie[im].sim) + 22}" fill="#C82A2A" font-weight="700">SIM</text>`;
    svg.innerHTML = g;
  };
  new ResizeObserver(draw).observe(svg);
}
}
