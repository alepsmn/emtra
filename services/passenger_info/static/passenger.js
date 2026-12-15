'use strict';
// Every time shown is event time (as_of, polled_at). The browser clock only paces the refresh:
// the simulated world runs at 60x.
const REFRESH_MS = 5000;
const SCALE_MIN = 15;         // right end of the wait bar
const LAGGING_POLL_S = 60;    // from here on, the board names the poll an estimate comes from
const STATES = {inside: 'Normal', warning: 'Aviso', outside: 'Alerta', nodata: 'Sin datos'};
const SVG_NS = 'http://www.w3.org/2000/svg';

const $ = id => document.getElementById(id);
const stateOf = status => status in STATES ? status : 'nodata';  // null, insufficient_data

function el(tag, cls, ...children) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  node.append(...children);
  return node;
}

function svg(tag, attrs, ...children) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, value);
  node.append(...children);
  return node;
}

// ---- time ----
function madrid(ms, seconds = false) {
  return new Date(ms).toLocaleTimeString('es-ES', {
    timeZone: 'Europe/Madrid', hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
    ...(seconds && {second: '2-digit'})});
}
const number = x => x.toLocaleString('es', {maximumFractionDigits: 1});
// Same outward rounding for clock times and minutes: never narrower than the interval.
const outward = ([lo, hi], unit) => [Math.floor(lo / unit), Math.ceil(hi / unit)];

// ---- schematic plan: drawn once, then only its classes and labels change ----
let stops = [], lineIds = [], selected = null;
const lineClass = id => 'l' + lineIds.indexOf(id) % 4;

function drawPlan(segments) {
  const W = 500, ROW = 58, HEAD = 46, PAD = 8, GAP = 16, X = 36, CHIP = 44;
  const byId = Object.fromEntries(stops.map(s => [s.stop_id, s]));
  const plan = $('plan'), middle = ROW / 2;
  plan.replaceChildren();
  let y = 2, previous = null;
  for (const seg of segments) {
    const height = HEAD + seg.stop_ids.length * ROW + PAD;
    const first = y + HEAD + middle, last = first + (seg.stop_ids.length - 1) * ROW;
    if (previous !== null)
      plan.prepend(svg('line', {class: 'joint', x1: X, x2: X, y1: previous, y2: first}));
    const group = svg('g', {class: 'seg nodata', id: 'seg-' + seg.segment_id},
      svg('rect', {class: 'area', x: 2, y, width: W - 4, height, rx: 12}),
      svg('text', {class: 'seg-title', x: 18, y: y + 31}, `Tramo ${seg.segment_id}`),
      svg('rect', {class: 'state', x: W - 138, y: y + 9, width: 124, height: 30, rx: 15}),
      svg('text', {class: 'state-text', x: W - 76, y: y + 30}, STATES.nodata),
      svg('line', {class: 'track', x1: X, x2: X, y1: first, y2: last}));
    seg.stop_ids.forEach((id, i) => {
      const stop = byId[id], cy = first + i * ROW;
      const node = svg('g', {class: 'stop', id: 'stop-' + id, role: 'button', tabindex: 0,
                             'aria-pressed': false,
                             'aria-label': `${id}, ${stop.name}. Líneas ${stop.lines.join(', ')}`},
        svg('rect', {class: 'row', x: 8, y: cy - middle + 3, width: W - 16, height: ROW - 6, rx: 9}),
        svg('circle', {class: 'dot', cx: X, cy, r: 11}),
        svg('text', {class: 'code', x: 62, y: cy + 7}, id),
        svg('text', {class: 'name', x: 106, y: cy + 7}, stop.name));
      for (const line of stop.lines) {  // one column per line: its extent reads vertically
        const x = W - 16 - (lineIds.length - lineIds.indexOf(line)) * (CHIP + 4);
        node.append(svg('g', {class: 'chip ' + lineClass(line)},
          svg('rect', {x, y: cy - 13, width: CHIP, height: 26, rx: 6}),
          svg('text', {x: x + CHIP / 2, y: cy + 5.5}, line)));
      }
      node.onclick = () => choose(id);
      node.onkeydown = event => {
        if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); choose(id); }
      };
      group.append(node);
    });
    plan.append(group);
    previous = last;
    y += height + GAP;
  }
  plan.setAttribute('viewBox', `0 0 ${W} ${y - GAP + 2}`);
}

function paintPlan(segments) {
  for (const seg of segments) {
    const group = $('seg-' + seg.segment_id), state = stateOf(seg.status);
    group.setAttribute('class', 'seg ' + state);
    group.querySelector('.state-text').textContent = STATES[state];
  }
}

// ---- board ----
function scale(bus) {
  const percent = s => Math.min(100, s / 60 / SCALE_MIN * 100);
  const bar = el('div', 'bar'), node = el('div', 'scale', bar);
  node.setAttribute('aria-hidden', 'true');
  if (bus.interval_s) {
    const [lo, hi] = bus.interval_s.map(percent), band = el('div', 'band');
    band.style.left = lo + '%';
    band.style.width = hi - lo + '%';
    bar.append(band);
  }
  const at = percent(bus.tau_s), beyond = bus.tau_s > SCALE_MIN * 60;
  const label = el('span', 'tau-label', 'estimación puntual' +
                   (beyond ? `: ${Math.round(bus.tau_s / 60)} min →` : ''));
  label.style.left = at + '%';
  label.style.transform = `translateX(-${at}%)`;
  node.append(label);
  if (!beyond) {
    const tau = el('div', 'tau');
    tau.style.left = at + '%';
    node.append(tau);
  }
  for (const minute of [0, 5, 10, SCALE_MIN]) {
    const x = minute / SCALE_MIN * 100;
    const tick = el('span', 'tick', minute + (minute === SCALE_MIN ? ' min' : ''));
    tick.style.left = x + '%';
    tick.style.transform = `translateX(-${x}%)`;
    node.append(tick);
  }
  return node;
}

function busNode(bus, index, asOf) {
  const poll = Date.parse(bus.polled_at), headline = el('p', 'headline'), detail = el('p', 'detail');
  if (bus.interval_s) {
    const [from, to] = outward(bus.interval_s.map(s => poll + s * 1000), 60000)
      .map(minute => madrid(minute * 60000));
    headline.append(...(from === to ? ['Llega a las ', el('b', '', from)]
                                    : ['Llega entre ', el('b', '', `${from} y ${to}`)]));
    detail.append(`en ${outward(bus.interval_s, 60).join('–')} min · ` +
                  `${number(10 * bus.confidence)} de cada 10 veces`);
  } else {
    headline.append(el('b', '', `≈ ${Math.round(bus.tau_s / 60)} min`), ' · intervalo no disponible');
  }
  if (asOf - poll >= LAGGING_POLL_S * 1000) detail.append(` · sondeo de las ${madrid(poll)}`);
  return el('div', '', el('p', 'order', index ? 'Siguiente' : 'Próximo autobús'), headline, detail,
            scale(bus));
}

function schedule(line) {
  if (line.hf) return ['Frecuencia programada: ', el('b', '', `cada ${number(line.headway_s / 60)} min`)];
  if (line.next_scheduled)
    return ['Próximo paso programado: ', el('b', '', madrid(Date.parse(line.next_scheduled)))];
  return ['Sin más pasos programados'];
}

function card(line, asOf) {
  const node = el('article', 'card ' + lineClass(line.line_id),
    el('div', 'card-head', el('span', 'badge', line.line_id), el('h3', '', 'Línea ' + line.line_id),
       el('p', 'schedule', ...(asOf ? schedule(line) : []))));
  if (line.low_confidence)
    node.append(el('p', 'warn',
                   '⚠ Fiabilidad baja en este tramo: el intervalo es menos fiable.'));
  // A pair without recent polls keeps its last estimate: do not announce a bus already gone.
  const ahead = line.buses.filter(b =>
    Date.parse(b.polled_at) + (b.interval_s?.[1] ?? b.tau_s) * 1000 >= asOf);
  node.append(ahead.length ? el('div', 'buses', ...ahead.map((b, i) => busNode(b, i, asOf)))
                           : el('p', 'empty', 'Sin estimación de llegada ahora mismo.'));
  return node;
}

function stopHead(status, updated) {
  const stop = stops.find(s => s.stop_id === selected), state = stateOf(status);
  return el('div', 'stop-head', el('h2', '', `${stop.stop_id} · ${stop.name}`),
            ...(status === undefined ? [] : [el('span', 'pill ' + state, 'Tramo: ' + STATES[state])]),
            el('span', 'updated', updated));
}

function paintBoard(board, segments) {
  const asOf = board.as_of && Date.parse(board.as_of);
  const status = segments.find(s => s.segment_id === board.segment_id).status;
  $('board').replaceChildren(
    stopHead(status, asOf ? `actualizado ${madrid(asOf, true)} (Madrid)` : 'esperando el primer sondeo'),
    ...board.lines.map(line => card(line, asOf)));
}

// ---- refresh ----
let request = 0, busy = false;

async function get(path) {
  const response = await fetch(path);
  if (!response.ok) throw Error(`HTTP ${response.status}`);
  return response.json();
}

async function refresh() {
  const id = ++request;  // answers to older requests (another stop) are dropped
  busy = true;
  try {
    if (!stops.length) {
      const [list, {segments}] = await Promise.all([get('/stops'), get('/network')]);
      if (id !== request) return;
      stops = list;
      lineIds = [...new Set(stops.flatMap(s => s.lines))].sort();
      drawPlan(segments);
    }
    const [network, board] = await Promise.all([
      get('/network'), selected && get('/board?' + new URLSearchParams({stop_id: selected}))]);
    if (id !== request) return;
    const asOf = board?.as_of ?? network.as_of;
    if (asOf) $('clock').textContent = madrid(Date.parse(asOf), true);
    paintPlan(network.segments);
    if (board) paintBoard(board, network.segments);
    $('error').textContent = '';
  } catch (error) {
    if (id === request) $('error').textContent = 'No se pudo actualizar. Se reintenta en unos segundos.';
    console.error(error);
  } finally {
    if (id === request) busy = false;
  }
}

function choose(id) {
  if (selected) $('stop-' + selected).setAttribute('aria-pressed', false);
  if (id !== selected) {
    selected = id;
    $('board').replaceChildren(stopHead(undefined, 'consultando…'));
  }
  $('stop-' + id).setAttribute('aria-pressed', true);
  refresh();
}

for (const [state, label] of Object.entries(STATES)) $('legend').append(el('li', 'key ' + state, label));
setInterval(() => { if (!busy) refresh(); }, REFRESH_MS);
// Browsers slow the timers of hidden tabs: catch up as soon as the page is shown again.
document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
refresh();
