'use strict';

// Only /field-run and /field-replay supply results. A draft has no computed
// fields. Native JSON parsing can change Python float spellings on re-encode,
// so keep the exact canonical response for storage, exports and replays.
const $ = id => document.getElementById(id);
const all = selector => document.querySelectorAll(selector);
const LIMIT = 1 << 20;
const PREFIX = 'vitriol.field.1:';
let draft, run, baseline, bound, acidity, transfers, integral, editing = true;
let tool = 'inspect', index = 0, cell = 0, face, clock, job;
const isTracer = spec => spec.model === 'tracer';
const idOf = record => record.data.verification.record_sha256;
const pin = record => idOf(record).slice(0, 12);
const spec = () => editing ? draft : run.data.spec;
const frames = () => run.data.result.frames;
const frame = () => editing ? null : frames()[index];
const modelName = s => ({
  tracer: 'Synthetic tracer', 'acetate-ideal': 'Acetate · ideal', 'acetate-davies': 'Acetate · Davies'
})[s.model];
const sameFace = (a, b) => a[0] === b[0] && a[1] === b[1];
const includes = (array, pair) => array.some(p => sameFace(p, pair));
const without = (array, pair) => array.filter(p => !sameFace(p, pair));
const fmt = (n, digits=5) => Number(n.toPrecision(digits)).toString();
const elem = (tag, label, cls) => {
  const el = document.createElement(tag);
  if (label !== undefined) el.textContent = label;
  if (cls) el.className = cls;
  return el;
};
const vector = (tag, attrs, label) => {
  const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
  if (label !== undefined) el.textContent = label;
  return el;
};
const icons = {
  upload: 'M4 15v5h16v-5 M12 15V3 M7 8l5-5 5 5',
  download: 'M4 15v5h16v-5 M12 3v12 M7 10l5 5 5-5',
  book: 'M6 3h13v18H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2 M8 3v18 M12 8h4',
  fork: 'M6 20V4 M6 16c0-8 12-4 12-12 M15 7l3-3 3 3',
  play: 'M6 4l13 8-13 8z',
  plus: 'M12 5v14 M5 12h14',
  replay: 'M4 12a8 8 0 1 0 3-6 M3 3v6h6',
  paint: 'M9 14l9-11 3 3-11 9 M10 15c-1-3-6-2-6 2l-2 4c6 0 10-2 8-6'
};
for (const button of all('[data-icon]')) {
  const icon = vector('svg', {viewBox: '0 0 24 24', 'aria-hidden': true});
  icon.append(vector('path', {d: icons[button.dataset.icon], fill: 'none', stroke: 'currentColor',
    'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'stroke-width': 1.8}));
  button.prepend(icon);
}

function message(text='', failed=false) {
  $('notice').hidden = failed || !text;
  $('failure').hidden = !failed;
  $(failed ? 'failure' : 'notice').textContent = text;
  if (failed && $('failure').getBoundingClientRect().top < 0) $('failure').scrollIntoView();
}

function pause() {
  clearInterval(clock);
  clock = null;
  $('play').textContent = 'Play';
}

function controls() {
  $('inputs').disabled = !!job || !draft;
  $('run').disabled = !!job;
  $('run-label').textContent = !draft && !job ? 'Retry example' : 'Run draft';
  $('cancel').hidden = !job;
  for (const id of ['open', 'book', 'draft']) $(id).disabled = !!job || !draft;
  for (const id of ['record', 'fork', 'replay', 'save', 'export', 'unpin', 'bound-check', 'bound-download', 'acidity-check', 'acidity-download',
    'transfer-check', 'transfer-download', 'integral-check', 'integral-download']) $(id).disabled = !!job || !run;
  $('edit').inert = !!job;
  $('grid').inert = !!job;
  $('timeline').inert = !!job;
  $('integral-selection').inert = !!job;
  $('metric').disabled = !!job;
}

async function request(path, body) {
  const options = body === undefined ? {} : {
    method: 'POST', body,
    headers: {'Content-Type': 'application/json', 'X-Vitriol': '1'}
  };
  const response = await fetch('/api/field-' + path, {...options, signal: job.signal});
  const raw = await response.text();
  if (!response.ok) throw Error(JSON.parse(raw).error || `Request refused (${response.status})`);
  if (new Blob([raw]).size > LIMIT) throw Error('Response exceeds one MiB.');
  return {data: JSON.parse(raw), raw};
}

async function work(label, action) {
  if (job) return;
  pause();
  job = new AbortController();
  controls();
  message(label);
  try {
    message(await action());
  } catch (err) {
    if (job.signal.aborted) message('Cancelled. No new result was accepted.');
    else message(err.message, true);
  } finally {
    job = null;
    controls();
  }
}

function listOptions(select, choices, preferred) {
  select.replaceChildren(...Object.entries(choices).map(([key, label]) => new Option(label, key)));
  if (Object.hasOwn(choices, preferred)) select.value = preferred;
}

function inks(s) {
  return isTracer(s) ? {
    A: 'A · aqueous', B: 'B · aqueous', S: 'S · solid',
    inlet_mol_s: 'A · source', outlet_L_s: 'A · sink'
  } : {A: 'Acetic acid · total', B: 'NaHCO₃ · total'};
}

function brush() {
  const key = $('ink').value;
  const inbound = key === 'inlet_mol_s', outbound = key === 'outlet_L_s';
  const max = inbound ? .001 : outbound ? 1 : isTracer(draft) ? .1 : .05;
  const unit = inbound ? 'mol/s' : outbound ? 'L/s' : 'mol';
  $('amount-label').textContent = (inbound || outbound ? 'Rate' : 'Amount') + ` (${unit})`;
  $('amount').max = max;
  if (!isTracer(draft)) return 'Set a cell in mol. Zero clears it. Each total is limited to 0.025 mol/L at the declared volume.';
  return `Set a cell to the chosen value. Zero clears it. Maximum ${fmt(max)} ${unit}.`;
}

function tools() {
  for (const b of all('[data-tool]')) b.setAttribute('aria-pressed', b.dataset.tool === tool);
  $('brush').hidden = tool !== 'paint';
  $('hint').textContent = ({
    inspect: 'Select a cell or a face between cells to inspect its initial state.',
    paint: brush(),
    react: 'Select cells to toggle the reversible A ⇌ B reaction.',
    valve: 'Select a face between cells. New valves start closed in every stage.',
    wall: 'Select a face to block transport. This also removes any valve there.',
    erase: 'Select a wall or valve to restore an open face in every stage.'
  })[tool];
}

function budget() {
  const steps = draft.stages.reduce((sum, stage) => sum + stage.steps, 0);
  $('budget').textContent = `${steps} / 24 steps`;
  $('add').disabled = draft.stages.length === 4 || steps >= 24;
}

function schedule() {
  $('stages').replaceChildren();
  draft.stages.forEach((stage, i) => {
    const article = elem('article'), row = elem('div', undefined, 'row');
    const label = elem('label', 'Steps');
    const count = elem('input');
    Object.assign(count, {type: 'number', min: 1, max: 24, required: true, value: stage.steps});
    count.setAttribute('aria-label', `Stage ${i+1} steps`);
    count.oninput = () => {
      stage.steps = inputValue(count);
      budget();
      edit();
    };
    label.append(count);
    row.append(elem('h4', `Stage ${i+1}`), label);
    if (draft.stages.length > 1) {
      const button = elem('button', '×', 'link');
      button.setAttribute('aria-label', `Remove stage ${i+1}`);
      button.onclick = () => {
        draft.stages.splice(i, 1);
        schedule();
        edit();
      };
      row.append(button);
    }
    article.append(row);
    const options = elem('div', undefined, 'valves');
    for (const pair of draft.valves) {
      const text = pair.join('–');
      const valve = elem('label');
      const check = elem('input');
      check.type = 'checkbox';
      check.setAttribute('aria-label', `Stage ${i+1} open valve ${text}`);
      check.checked = includes(stage.open, pair);
      check.onchange = () => {
        stage.open = check.checked ? stage.open.concat([pair]) : without(stage.open, pair);
        edit();
      };
      valve.append(check, text);
      options.append(valve);
    }
    if (draft.valves.length) article.append(options);
    $('stages').append(article);
  });
  budget();
}

function setDraft(s) {
  draft = structuredClone(s);
  const tracer = isTracer(s);
  $('model').value = s.model;
  $('domain').textContent = tracer ?
    'A ⇌ B in marked cells. Solid S dissolves to A. Illustrative kinetics at 298.15 K.' :
    'Sealed, isothermal mixing of analytical acetic acid and NaHCO₃ totals. Each ≤ 0.025 mol/L. Local equilibrium at 298.15 K.';
  for (const option of $('model').options) option.disabled = tracer !== (option.value === 'tracer');
  for (const el of all('.kinetics')) el.hidden = !tracer;
  $('conductance').textContent = tracer ? 'A' : 'Bulk';
  $('rates-title').textContent = tracer ? 'Transport & kinetics' : 'Bulk transport';
  $('grid-size').textContent = `New grid · currently ${s.nx} × ${s.ny}`;
  for (const [id, value] of Object.entries({
    nx: s.nx, ny: s.ny, volume: s.cell_volume_L, dt: s.dt_s, scheme: s.scheme,
    ga: s.conductance_L_s.A, gb: s.conductance_L_s.B,
    kf: s.forward_s, kr: s.reverse_s, kd: s.dissolution_s
  })) $(id).value = value;
  listOptions($('ink'), inks(s), 'A');
  $('amount').value = .01;
  tool = 'inspect';
  schedule();
  tools();
}

// Reject input that would silently change to a different decimal when
// serialized for the worker. Equivalent trailing zeroes and exponents pass.
function decimal(token) {
  const match = /^([+-]?)([0-9]*)(?:[.]([0-9]*))?(?:e([+-]?[0-9]+))?$/i.exec(token);
  if (!match || !(match[2] || match[3])) return null;
  const digits = (match[2]+(match[3] || '')).replace(/^0+/, '');
  if (!digits) return '0';
  const tail = digits.replace(/0+$/, '');
  const power = Number(match[4] || 0) - (match[3]?.length || 0) + digits.length - tail.length;
  return (match[1] === '-' ? '-' : '') + tail + 'e' + power;
}
function exactNumber(text) {
  if (text.length > 128) return null;
  const n = Number(text);
  return Number.isFinite(n) && decimal(text) === decimal(String(n)) ? n : null;
}
function inputValue(element) {
  const n = exactNumber(element.value);
  element.setCustomValidity(n === null ? 'Enter a finite number that round-trips without decimal changes.' : '');
  return n;
}

// Compare the same round-tripping decimal amounts as the worker. A
// binary64 product of 0.025 and the volume can round either way.
function overLiquidLimit(amount, volume) {
  const [a, i] = decimal(String(amount)).split('e');
  const [v, j] = decimal(String(volume)).split('e');
  const base = Math.min(i, j);
  return 40n * BigInt(a) * 10n ** BigInt(i - base) > BigInt(v) * 10n ** BigInt(j - base);
}

function valid(ids) {
  for (const el of ids) {
    const n = inputValue(el);
    if (n !== null && n > 0 && n < 1e-8) {
      el.setCustomValidity('The smallest supported nonzero value is 1e-8.');
    }
    if (el.id === 'amount' && n > 0 && !isTracer(draft) && draft.cell_volume_L > 0 &&
        overLiquidLimit(n, draft.cell_volume_L)) {
      el.setCustomValidity('Each analytical total is limited to 0.025 mol/L.');
    }
    if (!el.checkValidity()) {
      const parent = el.closest('details');
      if (parent) parent.open = true;
      el.reportValidity();
      return false;
    }
  }
  return true;
}

function edit() {
  message();
  if (!editing) show(true);
  else {
    tools();
    draw();
  }
}

for (const [id, key] of Object.entries({volume:'cell_volume_L', dt:'dt_s',
  kf:'forward_s', kr:'reverse_s', kd:'dissolution_s'})) {
  $(id).oninput = () => {
    draft[key] = inputValue($(id));
    edit();
  };
}
for (const id of ['scheme', 'model']) $(id).onchange = () => {
  draft[id] = $(id).value;
  edit();
};
for (const [id, species] of [['ga','A'], ['gb','B']]) $(id).oninput = () => {
  draft.conductance_L_s[species] = inputValue($(id));
  if (!isTracer(draft)) draft.conductance_L_s.B = draft.conductance_L_s.A;
  edit();
};

$('clear-grid').onclick = () => {
  if (!valid(all('#inputs input[type=number]:not(#stages input)'))) return;
  const nx = Number($('nx').value), ny = Number($('ny').value);
  if (nx * ny > 36) return message('Use at most 36 cells in total.', true);
  const zeros = () => Array(nx * ny).fill(0);
  setDraft({...draft, nx, ny, initial_mol: {A: zeros(), B: zeros(), S: zeros()},
    inlet_mol_s: zeros(), outlet_L_s: zeros(), reactive_cells: [], walls: [], valves: [],
    stages: [{steps: 4, open: []}]});
  message();
  cell = 0;
  face = null;
  tool = 'paint';
  show(true);
};
$('add').onclick = () => {
  draft.stages.push({steps: 1, open: []});
  schedule();
  edit();
};
for (const b of all('[data-tool]')) b.onclick = () => {
  tool = b.dataset.tool;
  if (tool === 'paint') $('metric').value = $('ink').value;
  edit();
};
$('ink').onchange = () => {
  $('metric').value = $('ink').value;
  $('amount').value = $('ink').value === 'inlet_mol_s' ? .0001 : .01;
  edit();
};


function quantities() {
  const s = spec();
  if (editing) return Object.fromEntries(Object.entries(inks(s)).map(([key, label]) => {
    const unit = key === 'inlet_mol_s' ? 'mol/s' : key === 'outlet_L_s' ? 'L/s' : 'mol';
    return [key, {label, unit, values: () => s.initial_mol[key] || s[key]}];
  }));
  const fields = {};
  const quantity = (key, label, unit, values) => { fields[key] = {label, unit, values}; };
  if (!isTracer(s)) {
    quantity('pH', 'pH · activity', '', f => f.aqueous.pH_activity);
    quantity('pHc', 'pH · concentration', '', f => f.aqueous.pH_concentration);
    quantity('I', 'Ionic strength', 'mol/L', f => f.aqueous.ionic_strength_M);
    quantity('activity', 'Monovalent γ', '', f => f.aqueous.gamma_monovalent);
    quantity('charge', 'Charge residual', 'mol/L', f => f.aqueous.charge_residual_M);
  }
  for (const ion of ['A','B']) {
    quantity(ion, inks(s)[ion], 'mol/L', f => f.concentrations_mol_L[ion]);
  }
  if (isTracer(s)) {
    quantity('S', 'S · solid', 'mol', f => f.amounts_mol.S);
    quantity('grains', 'Solid grains', 'count', f => f.grains);
  } else {
    for (const name of Object.keys(frame().aqueous.species_mol_L)) {
      quantity(name, name, 'mol/L', f => f.aqueous.species_mol_L[name]);
    }
  }
  return fields;
}

function selectCell(i) {
  if (editing) {
    if (tool === 'paint') {
      if (!valid([$('amount')])) return;
      const key = $('ink').value;
      const amounts = draft.initial_mol[key] || draft[key];
      amounts[i] = Number($('amount').value);
      $('metric').value = key;
    } else if (tool === 'react') {
      draft.reactive_cells = draft.reactive_cells.includes(i) ?
        draft.reactive_cells.filter(c => c !== i) : [...draft.reactive_cells, i];
    }
  }
  cell = i;
  face = null;
  draw();
}

function selectFace(pair) {
  if (editing && ['wall','valve','erase'].includes(tool)) {
    if (!(tool === 'valve' && includes(draft.valves, pair))) {
      for (const stage of draft.stages) stage.open = without(stage.open, pair);
      draft.valves = without(draft.valves, pair);
      draft.walls = without(draft.walls, pair);
      if (tool === 'wall') draft.walls.push(pair);
      if (tool === 'valve') draft.valves.push(pair);
      schedule();
    }
  }
  face = pair;
  cell = pair[0];
  draw();
}

function barrier(s, pair) {
  if (includes(s.walls, pair)) return 'WALL';
  if (includes(s.valves, pair)) {
    return includes(s.stages[0].open, pair) ? 'VALVE_OPEN' : 'VALVE_CLOSED';
  }
  return 'OPEN';
}
function faceAt(f, pair) {
  return f.faces.find(e => e.tail === pair[0] && e.head === pair[1]);
}

const palette = [[238,248,248],[165,225,213],[83,192,175],[24,137,133],[10,91,101],[13,56,76]];
const rgb = value => `rgb(${value.join(',')})`;
$('scale').querySelector('div').style.background = `linear-gradient(to right, ${palette.map(rgb).join(',')})`;
function color(button, ratio) {
  const position = ratio * (palette.length - 1);
  const i = Math.min(Math.floor(position), palette.length - 2);
  const mix = palette[i].map((v, c) => Math.round(v + (palette[i+1][c] - v) * (position-i)));
  button.style.backgroundColor = rgb(mix);
  // Select text by sRGB luminance. The larger black/white contrast
  // ratio is always at least sqrt(21), including mid-tone cells.
  const [r, g, b] = mix.map(v => v <= 10 ? v/3294.6 : ((v/255 + .055)/1.055)**2.4);
  const L = .2126*r + .7152*g + .0722*b;
  button.style.color = (L + .05)/.05 > 1.05/(L + .05) ? 'black' : 'white';
}

function drawGrid(q, values) {
  const grid = $('grid'), f = frame(), s = spec(), {nx, ny} = s;
  const series = editing ? values : frames().flatMap(q.values);
  const low = Math.min(...series), high = Math.max(...series);
  $('low').textContent = fmt(low, 4);
  $('high').textContent = `${fmt(high, 4)} ${q.unit}`;
  $('scale').querySelector('div').hidden = low === high;
  $('low').hidden = low === high;
  // Preserve native focus and avoid reallocating the same layout on every
  // sample. Only button positions are reusable. Always refresh values,
  // markers, colors and face states from the selected frame or draft.
  const shape = nx + 'x' + ny;
  if (grid.dataset.shape !== shape) {
    grid.replaceChildren();
    grid.dataset.shape = shape;
  }
  grid.classList.toggle('tall', ny > 4);
  grid.classList.toggle('target-face', editing && ['wall','valve','erase'].includes(tool));
  const gap = grid.classList.contains('target-face') ? 27 : 18;
  grid.style.gridTemplateColumns = Array(nx).fill('minmax(0,1fr)').join(` ${gap}px `);
  grid.style.gridTemplateRows = Array(ny).fill('auto').join(` ${gap}px `);
  grid.style.minWidth = `calc(${nx} * var(--cell-min) + ${gap * (nx-1)}px)`;
  grid.style.maxWidth = `${nx * 154 + gap * (nx-1)}px`;
  const place = (b, x, y, selected) => {
    if (!b.isConnected) {
      b.style.gridColumn = x;
      b.style.gridRow = y;
      grid.append(b);
    }
    b.setAttribute('aria-pressed', selected);
    b.setAttribute('aria-label', b.title);
  };
  function edge(a, b, x, y, right) {
    const pair = [a, b];
    const link = f && faceAt(f, pair);
    const state = link ? link.state : barrier(s, pair);
    const id = `edge-${a}-${b}`;
    const button = $(id) || elem('button');
    button.id = id;
    button.className = `face ${right ? 'vertical' : 'horizontal'} ${state.toLowerCase()}`;
    button.title = `Face ${a} → ${b} · ${state}`;
    const flux = link?.flux_mol_s[$('metric').value];
    const arrow = right ? (flux > 0 ? '→' : '←') : (flux > 0 ? '↓' : '↑');
    const icon = state === 'VALVE_OPEN' ? '◇' : state === 'VALVE_CLOSED' ? '◆' : flux ? arrow : '';
    if (icon !== button.textContent) {
      button.replaceChildren();
      if (icon) button.append(elem('span', icon));
    }
    button.onclick = () => selectFace(pair);
    place(button, x, y, !!face && sameFace(face, pair));
  }
  values.forEach((value, i) => {
    const x = 2*(i % nx)+1, y = 2*Math.floor(i / nx)+1;
    const id = 'cell-' + i;
    const button = $(id) || elem('button', undefined, 'cell');
    if (!button.isConnected) {
      button.id = id;
      button.append(document.createTextNode(''), elem('small', i), elem('b'));
    }
    button.firstChild.nodeValue = fmt(value, 3);
    const tags = [];
    if (s.reactive_cells.includes(i)) tags.push('⇌');
    if (s.inlet_mol_s[i]) tags.push('+');
    if (s.outlet_L_s[i]) tags.push('−');
    button.lastChild.textContent = tags.join(' ');
    button.title = `Cell ${i} · ${q.label} ${value} ${q.unit} ${tags.join(' ')}`;
    button.onclick = () => selectCell(i);
    color(button, low === high ? 0 : (value-low)/(high-low));
    place(button, x, y, !face && cell === i);
    if (i % nx < nx-1) edge(i, i+1, x+1, y, true);
    if (i+nx < values.length) edge(i, i+nx, x, y+1, false);
  });
}

function plot(q) {
  // Use points at sampled times. The two sides of a switch share one x
  // coordinate. Never interpolate chemistry or synthesize intermediate frames.
  const t = frames();
  const samples = t.map(f => q.values(f)[cell]);
  const other = baseline ? baseline.data.result.frames.map(f => q.values(f)[cell]) : [];
  const min = Math.min(...samples, ...other), max = Math.max(...samples, ...other);
  const x = i => 7 + 210*t[i].time_s/t.at(-1).time_s;
  const y = v => min === max ? 47 : 76 - 56*(v-min)/(max-min);
  const svg = vector('svg', {viewBox: '0 0 224 102', role: 'img',
    'aria-label': `${q.label} from ${min} to ${max} ${q.unit} at recorded times`});
  svg.append(vector('text', {x: 0, y: 10}, fmt(max,4)),
    vector('text', {x: 224, y: 10, 'text-anchor':'end'}, `${fmt(t.at(-1).time_s)} s`),
    vector('text', {x: 0, y: 98}, fmt(min,4)),
    vector('line', {x1: 5, x2: 219, y1: 84, y2: 84, class:'axis'}),
    vector('line', {x1:x(index), x2:x(index), y1:15, y2:84, class:'moment'}));
  other.forEach((v, i) => svg.append(vector('circle', {cx:x(i), cy:y(v), r:3.9, class:'reference'})));
  samples.forEach((v, i) => {
    const dot = vector('circle', {cx:x(i), cy:y(v), r:2.5});
    dot.append(vector('title', {}, `${t[i].time_s} s · ${v} ${q.unit}`));
    svg.append(dot);
  });
  svg.append(vector('circle', {cx:x(index), cy:y(samples[index]), r:6, class:'mark'}));
  $('history').replaceChildren(svg, elem('p', `0 to ${fmt(t.at(-1).time_s)} s · Samples only${baseline ? ' · Orange rings show reference' : ''}`));
  if (baseline) {
    $('relative').textContent = `Reference ${fmt(other[index],7)} ${q.unit} · Δ ${fmt(samples[index]-other[index],7)} ${q.unit}`;
  }
}

function facts(id, title, entries) {
  const dl = elem('dl');
  for (const [key, value] of entries) {
    const dd = elem('dd', typeof value === 'number' ? fmt(value,7) : value);
    dd.title = value;
    dl.append(elem('dt', key), dd);
  }
  $(id).replaceChildren(elem('h3', title), dl);
}

function inspect(q, value) {
  const s = spec(), f = frame(), tracer = isTracer(s);
  $('coordinate').textContent = `x ${cell % s.nx} · y ${Math.floor(cell/s.nx)}`;
  $('inspecting').textContent = `Cell ${cell}${face ? ' · tail' : ''}`;
  $('variable').textContent = q.label;
  $('reading').textContent = `${fmt(value, 8)} ${q.unit}`.trim();
  $('reading').title = value;
  $('history').hidden = editing;
  $('relative').hidden = !baseline || editing;
  if (f) plot(q);
  $('face-data').hidden = !face;
  if (face) {
    const link = f && faceAt(f, face);
    const entries = [[editing ? 'Stage 1' : 'State', link ? link.state : barrier(s, face)]];
    if (link) {
      for (const key of tracer ? ['A','B','S'] : ['A','B']) {
        entries.push([key + ' (mol/s)', link.flux_mol_s[key]]);
      }
    }
    facts('face-data', 'Face ' + face.join(' → '), entries);
    if (link) {
      $('face-data').append(elem('p', 'Instantaneous flux. Positive points from tail to head.'));
      if (transfers) {
        const step = stepAt(f), label = elem('p');
        label.id = 'face-step';
        label.textContent = step ? `Reconstructed · Step ${step.step} net transfer (mol)` :
          'No transport step ends at this stage start.';
        $('face-data').append(label);
        if (step) $('face-data').append(faceAmounts(faceAt(step, face).transfer_mol));
      }
      const ref = run.data.result.ledgers[f.stage].reference_integrals;
      const total = faceAt(ref, face).transfer_mol;
      $('face-data').append(elem('p', `Unsplit reference · Full stage ${f.stage + 1} transfer (mol)`),
        faceAmounts(total));
    }
  }
  const amounts = f ? f.amounts_mol : s.initial_mol;
  const entries = [['Volume (L)',s.cell_volume_L], ['A (mol)',amounts.A[cell]], ['B (mol)',amounts.B[cell]]];
  if (tracer) {
    entries.push(['Solid S (mol)', amounts.S[cell]], ['A source (mol/s)',s.inlet_mol_s[cell]],
      ['A sink (L/s)',s.outlet_L_s[cell]], ['A ⇌ B', s.reactive_cells.includes(cell) ? 'Enabled' : 'Off']);
    if (f) entries.push(['S grains', f.grains[cell]]);
  }
  facts('cell-data', editing ? 'Declared stock' : 'Cell inventory', entries);
  if (tracer && f) {
    $('cell-data').append(elem('p', `${run.data.result.quantum_mol} mol per grain. Remainder in mol`),
      elem('code', f.residual_mol[cell]));
  } else if (!tracer) $('cell-data').append(elem('p', 'A and B denote analytical acetic acid and NaHCO₃ totals.'));
  $('chemistry').hidden = !f;
  if (f && !tracer) {
    facts('chemistry', 'Local species (mol/L)', Object.entries(f.aqueous.species_mol_L).map(([k,v]) => [k,v[cell]]));
  } else if (f) facts('chemistry', 'Grid totals (mol)', Object.entries(f.totals_mol));
}


// Treat a certificate as a separate, optional result. Only attach it to
// the displayed experiment with the same pins and both sides of each event.
function attachBound(response) {
  const b = response.data, v = run.data.verification;
  const upper = x => Number.isFinite(x) && x >= 0;
  if (b.schema !== 'vitriol-field-bound/1' || b.record_sha256 !== v.record_sha256 ||
      b.field_source_sha256 !== v.source_sha256 || b.spec_sha256 !== v.spec_sha256 ||
      b.model_sha256 !== v.model_sha256) throw Error('Certificate identity mismatch.');
  if (b.status === 'ENCLOSED') {
    const rows = frames();
    if (b.frames.length !== rows.length || !b.frames.every((item, i) =>
      item.index === rows[i].index && item.stage === rows[i].stage &&
      item.step === rows[i].step && item.side === rows[i].side &&
      upper(item.state_error_upper_mol)) ||
      Math.max(...b.frames.map(f => f.state_error_upper_mol)) !== b.max_state_error_upper_mol) {
      throw Error('Certificate frames do not match this run.');
    }
  } else if (b.status !== 'INCOMPLETE_REFERENCE' || b.frames.length ||
             b.max_state_error_upper_mol !== null) {
    throw Error('Unknown certificate status or incomplete data.');
  }
  bound = response;
}

function sampleBound() {
  const b = bound?.data;
  $('sample-bound').hidden = editing || b?.status !== 'ENCLOSED';
  if ($('sample-bound').hidden) {
    $('sample-bound').textContent = '';
    $('sample-bound').removeAttribute('title');
  } else {
    const entry = b.frames[index];
    $('sample-bound').textContent = `Sample ${entry.index} · Inventory error upper bound ${entry.state_error_upper_mol} mol`;
    $('sample-bound').title = entry.state_error_upper_exact_mol + ' mol';
  }
}

function boundPanel() {
  const b = bound?.data;
  $('bound').hidden = editing || !isTracer(spec());
  $('bound-download').hidden = $('bound-report').hidden = !b;
  $('bound-receipt').textContent = bound?.raw || '';
  if (!b) {
    $('bound-status').textContent = '';
    $('bound-scope').textContent = '';
  } else {
    const complete = b.status === 'ENCLOSED';
    $('bound-status').classList.toggle('caution', !complete);
    $('bound-status').textContent = complete ?
      `${b.status} · Maximum upper bound ${b.max_state_error_upper_mol} mol · No tolerance verdict` :
      `${b.status} · ${b.reason} · No bound available`;
    $('bound-scope').textContent = `${b.scope} · ${b.parameter_basis} · ${b.products} products`;
  }
  sampleBound();
}

$('bound-check').onclick = async () => {
  bound = null;
  boundPanel();
  $('bound-cancel').hidden = false;
  $('bound-check').textContent = 'Checking…';
  await work('Replaying the tracer and checking sampled inventories…', async () => {
    attachBound(await request('bound', run.raw));
    boundPanel();
    return '';
  });
  $('bound-cancel').hidden = true;
  $('bound-check').textContent = 'Check error bound';
};
$('bound-cancel').onclick = () => job?.abort();

// Conditional and propagated bounds are independent outcomes. Never
// transfer a complete status or a tolerance between the two calculations.
function attachAcidity(response) {
  const b = response.data, v = run.data.verification;
  if (b.schema !== 'vitriol-acidity-bound/1' || b.record_sha256 !== v.record_sha256 ||
      b.spec_sha256 !== v.spec_sha256 || b.model_sha256 !== v.model_sha256 ||
      b.transport_record_sha256 !== v.transport_record_sha256 || b.model !== spec().model) {
    throw Error('pH certificate identity mismatch.');
  }
  const valid = n => Number.isFinite(n) && n >= 0;
  const vector = a => a.length === spec().nx * spec().ny && a.every(valid);
  for (const lane of [b.conditional,b.propagated]) {
    if (lane.status === 'INCOMPLETE_REFERENCE' && lane.frames.length === 0 &&
        lane.max_error_pH === null) continue;
    if (lane.status !== 'ENCLOSED' || !valid(lane.max_error_pH) ||
        lane.frames.length !== frames().length || !lane.frames.every((f,i) => {
          const row = frames()[i];
          return row.index === f.index && row.stage === f.stage &&
            row.step === f.step && row.side === f.side &&
            vector(f.activity_error_pH) && vector(f.concentration_error_pH);
        })) throw Error('pH certificate frame mismatch.');
  }
  acidity = response;
}

function aciditySample() {
  if (!acidity) return;
  const f = frame();
  $('acidity-position').textContent =
    `Absolute pH error upper bounds · Cell ${cell} · Sample ${index} · Stage ${f.stage+1} ${f.side}`;
  $('acidity-values').replaceChildren();
  for (const key of ['conditional','propagated']) {
    const lane = acidity.data[key], card = elem('article');
    card.id = key;
    card.append(elem('h4',key === 'conditional' ? 'Conditional' : 'Propagated'));
    if (lane.status === 'ENCLOSED') {
      const sample = lane.frames[index];
      card.append(elem('p',lane.status,'good'),
        elem('p','Run maximum · '+lane.max_error_pH),
        elem('p','Activity pH · '+sample.activity_error_pH[cell]),
        elem('p','Concentration pH · '+sample.concentration_error_pH[cell]));
    } else {
      card.append(elem('p',lane.status,'caution'),elem('p','No bound · '+lane.reason));
    }
    $('acidity-values').append(card);
  }
}

function acidityPanel() {
  $('acidity').hidden = editing || isTracer(spec());
  $('acidity-report').hidden = $('acidity-download').hidden = !acidity;
  $('acidity-values').replaceChildren();
  $('acidity-receipt').textContent = acidity?.raw || '';
  $('acidity-scope').textContent = acidity ?
    `${acidity.data.scope} · Conditional tolerance ${acidity.data.conditional_tolerance_pH} pH · No propagated tolerance verdict` : '';
  aciditySample();
}

$('acidity-check').onclick = async () => {
  acidity = null;
  acidityPanel();
  $('acidity-cancel').hidden = false;
  $('acidity-check').textContent = 'Checking…';
  await work('Replaying the aqueous model and checking both pH conventions…', async () => {
    attachAcidity(await request('acidity', run.raw));
    acidityPanel();
    return '';
  });
  $('acidity-cancel').hidden = true;
  $('acidity-check').textContent = 'Check pH bounds';
};
$('acidity-cancel').onclick = () => job?.abort();
$('acidity-download').onclick = () => download(acidity.raw, 'spatial-pH');

function faceAmounts(amounts) {
  const code = elem('code', `A ${fmt(amounts.A,6)} · B ${fmt(amounts.B,6)}`);
  code.title = `A ${amounts.A} · B ${amounts.B}`;
  return code;
}

// Step numbers count completed transport steps globally. A stage start
// shares its predecessor's number and time but has new face conditions.
const stepAt = f => f.side === 'START' ? null : transfers.data.steps[f.step-1];

function attachTransfers(response) {
  const h = response.data, v = run.data.verification;
  const ends = frames().filter(f => f.side !== 'START');
  if (h.schema !== 'vitriol-transfers/1' || h.status !== 'RECONSTRUCTED' ||
      h.record_sha256 !== v.record_sha256 || h.spec_sha256 !== v.spec_sha256 ||
      h.model_sha256 !== v.model_sha256 || h.scheme !== spec().scheme ||
      h.steps?.length !== ends.length) {
    throw Error('Transfer history does not match this tracer record.');
  }
  ends.forEach((f, i) => {
    const step = h.steps[i];
    if (step.stage !== f.stage || step.step !== f.step || step.faces.length !== f.faces.length ||
        !step.faces.every((e, j) => ['tail','head','state'].every(key => e[key] === f.faces[j][key]) &&
          ['A','B','S'].every(k => Number.isFinite(e.transfer_mol[k]) && Number.isFinite(e.dense_estimate_mol[k]))) ||
        !step.ports.every(p => Number.isFinite(p.transfer_mol) && Number.isFinite(p.dense_estimate_mol)) ||
        ![step.max_local_mol, step.max_cycle_mol, step.max_dense_difference_mol].every(Number.isFinite)) {
      throw Error('Transfer history does not match the recorded steps and faces.');
    }
  });
  transfers = response;
}

function transferRow(body, selected, labels, amounts) {
  const tr = elem('tr');
  tr.classList.toggle('selected', selected);
  tr.append(...labels.map(text => elem('td', text)));
  for (const value of amounts) {
    const td = elem('td', fmt(value,7));
    td.title = value;
    tr.append(td);
  }
  const rows = $(body);
  const labelsForPhone = rows.closest('table').tHead.rows[0].cells;
  for (const td of tr.cells) td.dataset.label = labelsForPhone[td.cellIndex].textContent;
  rows.append(tr);
}

function transferSample(f) {
  $('transfer').hidden = !f || !isTracer(spec());
  $('transfer-report').hidden = $('transfer-download').hidden = !transfers;
  $('transfer-faces').replaceChildren();
  $('transfer-ports').replaceChildren();
  $('transfer-residual').textContent = '';
  $('transfer-position').textContent = '';
  if (!transfers) return;
  const step = stepAt(f);
  const where = `Stage ${f.stage+1} · Frame ${f.index} · `;
  $('transfer-step').hidden = !step;
  if (!step) {
    $('transfer-position').textContent = where + 'No transport step ends at this stage start.';
    return;
  }
  const scheme = [...$('scheme').options].find(o => o.value === spec().scheme).textContent;
  $('transfer-position').textContent = where +
    `Step ${step.step} · ${scheme} · ${fmt(step.subflow_duration_s)} s of transport`;
  for (const e of step.faces) {
    const {tail, head, transfer_mol: net, dense_estimate_mol: dense} = e;
    transferRow('transfer-faces', !!face && sameFace(face, [tail,head]), [`${tail} → ${head}`, e.state],
      [net.A, net.B, dense.A, dense.B]);
  }
  $('transfer-closed').hidden = !!step.ports.length;
  $('transfer-boundary').hidden = !step.ports.length;
  for (const p of step.ports) {
    const mode = p.mode === 'fixed_activity' ? 'sink' : p.mode;
    transferRow('transfer-ports', p.cell === cell, [p.cell, `${p.species} · ${mode}`],
      [p.transfer_mol, p.dense_estimate_mol]);
  }
  $('transfer-residual').textContent = `Step maxima (mol) · Local imbalance ${step.max_local_mol} · ` +
    `Cycle residual ${step.max_cycle_mol} · Dense difference ${step.max_dense_difference_mol}`;
}

$('transfer-check').onclick = async () => {
  transfers = null;
  draw();
  $('transfer-cancel').hidden = false;
  $('transfer-check').textContent = 'Reconstructing…';
  await work('Replaying transport steps…', async () => {
    const response = await request('transfers', run.raw);
    job.signal.throwIfAborted();
    attachTransfers(response);
    draw();
    return 'Transfers reconstructed. Choose a face and move through recorded steps.';
  });
  $('transfer-cancel').hidden = true;
  $('transfer-check').textContent = 'Reconstruct transfers';
};
$('transfer-cancel').onclick = () => job?.abort();
$('transfer-download').onclick = () => download(transfers.raw, 'spatial-transfers');

// A second, independent observation of the same run. Integrate the unsplit
// model, including reactions. Never add these amounts to the solver record.
const channels = {
  A_to_B: 'A → B', B_to_A: 'B → A', S_to_A: 'S → A', in_A: 'A source', out_A: 'A exit'
};

function intervalValid(pair) {
  return Array.isArray(pair) && pair.length === 2 && pair.every(Number.isFinite) && pair[0] <= pair[1];
}

function integralStepMatches(step, f) {
  if (step.stage !== f.stage || step.step !== f.step ||
      step.cells_mol?.length !== spec().nx * spec().ny || step.faces_mol?.length !== f.faces.length) return false;
  return step.cells_mol.every((c, i) => c.cell === i && Object.keys(channels).every(key =>
    intervalValid(c[key]) && (key === 'out_A' ? c[key][1] <= 0 : c[key][0] >= 0))) &&
    step.faces_mol.every((e, i) =>
      ['tail','head','state'].every(k => e[k] === f.faces[i][k]) &&
      ['A','B'].every(k => intervalValid(e[k]) &&
        (['OPEN','VALVE_OPEN'].includes(e.state) || e[k].every(x => x === 0))));
}

async function checkIntegral({data: b, raw}) {
  const v = run.data.verification;
  const digest = x => typeof x === 'string' && /^[a-f0-9]{64}$/.test(x);
  if (b.schema !== 'vitriol-field-integrals/1' || b.record_sha256 !== v.record_sha256 ||
      b.spec_sha256 !== v.spec_sha256 || b.field_source_sha256 !== v.source_sha256 ||
      b.model_sha256 !== v.model_sha256 || !digest(b.source_sha256) ||
      !digest(b.certificate_sha256) || b.uncertainty !== 'UNKNOWN' || b.empirical !== 'UNVERIFIED' ||
      !Array.isArray(b.steps) || !Number.isSafeInteger(b.products) || b.products < 0) {
    throw Error('Step amounts do not match this tracer record.');
  }
  // In core.encode's sorted ASCII wire, certificate_sha256 is first.
  // Hash the remaining bytes in place. Stringifying would change floats.
  const prefix = '{"certificate_sha256":"' + b.certificate_sha256 + '",';
  if (!raw.startsWith(prefix)) throw Error('Expected canonical step amount bytes.');
  const bytes = new TextEncoder().encode('{' + raw.slice(prefix.length));
  const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  if (Array.from(hash, n => n.toString(16).padStart(2, '0')).join('') !== b.certificate_sha256) {
    throw Error('Step amount receipt digest mismatch.');
  }
  const ends = frames().filter(f => f.side !== 'START');
  if (b.status === 'INCOMPLETE_REFERENCE' && !b.steps.length && typeof b.reason === 'string') return;
  if (b.status !== 'ENCLOSED' || b.steps.length !== ends.length ||
      !ends.every((f, i) => integralStepMatches(b.steps[i], f))) {
    throw Error('Invalid step chronology, channel intervals or coverage.');
  }
}

function integralReport() {
  const b = integral?.data, complete = b?.status === 'ENCLOSED';
  $('integral').hidden = editing || !isTracer(spec());
  $('integral-report').hidden = $('integral-download').hidden = !b;
  $('integral-selection').hidden = !complete;
  $('integral-download').textContent = complete ? 'Export intervals' : 'Export receipt';
  $('integral-receipt').textContent = integral?.raw || '';
  $('integral-status').textContent = '';
  $('integral-frame').replaceChildren();
  $('integral-target').replaceChildren();
  if (!b) return;
  $('integral-status').classList.toggle('caution', !complete);
  $('integral-status').textContent = complete ?
    'ENCLOSED · ' + b.steps.length + ' steps · Unsplit reference · Empirically unverified · Parameter uncertainty unknown' :
    b.status + ' · ' + b.reason + ' · No step bounds available';
  if (!complete) return;
  frames().forEach(f => $('integral-frame').add(new Option(
    'Frame ' + f.index + ' · Stage ' + (f.stage+1) + ' ' + f.side, f.index)));
  spec().initial_mol.A.forEach((_, i) => $('integral-target').add(new Option('Cell ' + i, i)));
  frames()[0].faces.forEach(({tail, head}) => $('integral-target').add(
    new Option('Face ' + tail + ' → ' + head, tail + '-' + head)));
}

function integralRow(name, [lo, hi]) {
  // The order of a face is a sign convention. Infer movement only for
  // a strictly signed interval. Show the full round-tripping endpoints.
  const uncertain = lo <= 0 && hi >= 0 && (lo !== 0 || hi !== 0);
  const direction = uncertain ? 'Includes zero' : lo === 0 && hi === 0 ? 'Zero' :
    face ? (lo > 0 ? face : [...face].reverse()).join(' → ') :
    name === 'A exit' ? 'Out of cell' : name === 'A source' ? 'Into cell' : 'As named';
  const row = elem('tr'), body = $('integral-values');
  row.append(elem('td', name), elem('td', direction, uncertain ? 'uncertain' : ''),
    elem('td', String(lo)), elem('td', String(hi)));
  const headers = body.closest('table').tHead.rows[0].cells;
  for (const td of row.cells) td.dataset.label = headers[td.cellIndex].textContent;
  body.append(row);
}

function integralSample(f) {
  $('integral-values').replaceChildren();
  $('integral-key').textContent = $('integral-position').textContent = '';
  $('integral-step').hidden = true;
  if (!f || integral?.data.status !== 'ENCLOSED') return;
  $('integral-frame').value = index;
  $('integral-target').value = face ? face.join('-') : cell;
  if (f.side === 'START') {
    $('integral-position').textContent = 'No step ends at this stage start. Choose a later frame.';
    return;
  }
  const step = integral.data.steps[f.step-1];
  $('integral-step').hidden = false;
  $('integral-position').textContent = 'Step ' + f.step + ' · ' + fmt(frames()[index-1].time_s, 7) +
    ' to ' + fmt(f.time_s, 7) + ' s';
  if (face) {
    const edge = step.faces_mol.find(e => sameFace(face, [e.tail,e.head]));
    $('integral-position').textContent += ' · ' + edge.state;
    for (const key of ['A','B']) integralRow('Net ' + key, edge[key]);
    $('integral-key').textContent = 'Positive from cell ' + edge.tail + ' to cell ' + edge.head +
      '. An interval including zero gives no definite direction.';
  } else {
    for (const [key, label] of Object.entries(channels)) integralRow(label, step.cells_mol[cell][key]);
    $('integral-key').textContent = 'Reaction amounts are one-way totals. Exits are negative. ‘Includes zero’ leaves movement unresolved.';
  }
}

$('integral-frame').onchange = () => { pause(); index = Number($('integral-frame').value); draw(); };
$('integral-target').onchange = () => {
  pause();
  const location = $('integral-target').value.split('-').map(Number);
  if (location.length === 1) selectCell(location[0]);
  else selectFace(location);
};
$('integral-check').onclick = async () => {
  integral = null;
  integralReport();
  integralSample(frame());
  $('integral-cancel').hidden = false;
  $('integral-check').textContent = 'Checking…';
  await work('Replaying and checking the unsplit tracer equations…', async () => {
    const response = await request('integrals', run.raw);
    await checkIntegral(response);
    job.signal.throwIfAborted();
    integral = response;
    integralReport();
    integralSample(frame());
    return response.data.status === 'ENCLOSED' ?
      'Step bounds ready. Choose a recorded frame and a cell or face.' : 'Reference incomplete. No step bounds available.';
  });
  $('integral-cancel').hidden = true;
  $('integral-check').textContent = 'Bound step amounts';
};
$('integral-cancel').onclick = () => job?.abort();
$('integral-download').onclick = () => download(integral.raw, 'spatial-step-amounts');

function draw() {
  const s = spec(), f = frame(), q = quantities()[$('metric').value];
  const values = q.values(f);
  $('scene').textContent = modelName(s);
  $('frame-label').textContent = f ?
    `Frame ${f.index} / ${frames().length-1}` : 'Draft · Initial inventory';
  if (f) {
    sampleBound();
    aciditySample();
    $('frame').value = index;
    $('time').value = fmt(f.time_s,7) + ' s';
    $('event').textContent = `Stage ${f.stage+1} · ${f.side} · Step ${f.step} · ${s.scheme} · ${s.dt_s} s per step`;
    $('prev').disabled = index === 0;
    $('next').disabled = index === frames().length-1;
  }
  drawGrid(q, values);
  inspect(q, values[cell]);
  transferSample(f);
  integralSample(f);
}

function audit() {
  const {spec, verification: v, result: r} = run.data;
  $('digest').textContent = 'SHA-256 · ' + pin(run) + '…';
  $('scope-note').textContent = `${v.disposition} · Empirical support ${v.empirical} · Uncertainty ${v.uncertainty}`;
  $('checks').replaceChildren();
  for (const [label, value] of [
    ['Max residual (mol)', fmt(r.max_residual_mol)],
    ['State discrepancy (mol)', fmt(r.state_error_estimate_mol)],
    ['Recorded frames', r.frames.length],
    ['Solver', v.kernel.convergence_status]
  ]) {
    const p = elem('p', label);
    p.append(elem('strong', value));
    $('checks').append(p);
  }
  $('model-domain').textContent = r.model_domain;
  $('method').textContent = v.state_error_method;
  $('material').textContent = v.material;
  $('balances').replaceChildren();
  r.ledgers.forEach((ledger, i) => {
    const tr = elem('tr');
    tr.append(elem('td', i+1));
    for (const key of ['change_mol','external_mol','residual_mol','tolerance_mol']) {
      tr.append(elem('td', fmt(ledger[key])));
    }
    tr.append(elem('td', ledger.positivity));
    $('balances').append(tr);
  });
  $('receipt').textContent = JSON.stringify({spec, verification:v}, null, 2);
}

function aligned(reference) {
  const a = run.data, b = reference.data;
  return a.verification.source_sha256 === b.verification.source_sha256 &&
    isTracer(a.spec) === isTracer(b.spec) && a.spec.nx === b.spec.nx && a.spec.ny === b.spec.ny &&
    a.spec.dt_s === b.spec.dt_s && a.result.frames.length === b.result.frames.length &&
    a.result.frames.every((f, i) => {
      const g = b.result.frames[i];
      return f.stage === g.stage && f.side === g.side && f.time_s === g.time_s && f.step === g.step;
    });
}

function show(asDraft) {
  pause();
  const previous = editing, metric = $('metric').value;
  editing = asDraft;
  if (editing) { bound = null; acidity = null; transfers = null; integral = null; }
  $('draft').setAttribute('aria-pressed', editing);
  $('record').setAttribute('aria-pressed', !editing);
  $('edit').hidden = !editing;
  $('audit').hidden = $('timeline').hidden = editing;
  $('comparison').hidden = !baseline;
  if (baseline) {
    $('compared').textContent = `${editing ? 'Pinned for next aligned run' : 'Reference'} · ${modelName(baseline.data.spec)} · ${pin(baseline)}`;
  }
  $('caption').textContent = editing ?
    'Unsolved draft · Stage 1 barriers · Record actions apply to the last result.' :
    `Modeled · Empirically unverified · Uncertainty unknown · Scale spans this run.`;
  const s = spec();
  for (const el of all('.kinetic-key')) el.hidden = !isTracer(s);
  if (cell >= s.nx*s.ny) cell = 0;
  face = null;
  const metrics = quantities();
  listOptions($('metric'), Object.fromEntries(Object.entries(metrics).map(([k,q]) =>
    [k, q.unit ? `${q.label} (${q.unit})` : q.label])), previous === editing ? metric : null);
  boundPanel();
  acidityPanel();
  integralReport();
  if (editing) tools();
  else {
    $('frame').max = frames().length-1;
    audit();
  }
  draw();
}

function accept(next, position) {
  run = next;
  bound = null;
  acidity = null;
  transfers = null;
  integral = null;
  const rejected = baseline && !aligned(baseline);
  if (rejected) baseline = null;
  index = position ?? frames().length-1;
  show(false);
  if ($('canvas').getBoundingClientRect().top < 0) $('canvas').scrollIntoView();
  if (rejected) return 'Result accepted. Reference removed because the sources, model family, grids or event times differ.';
  return '';
}

async function execute() {
  const next = await request('run', JSON.stringify(draft));
  return accept(next);
}

async function replay(raw, expected) {
  const response = await request('replay', raw);
  if (expected && idOf(response) !== expected) throw Error('Record identifier mismatch.');
  return response;
}

$('draft').onclick = () => show(true);
$('record').onclick = () => show(false);
$('metric').onchange = draw;
$('frame').oninput = () => { pause(); index = Number($('frame').value); draw(); };
$('prev').onclick = () => { pause(); index--; draw(); };
$('next').onclick = () => { pause(); index++; draw(); };
$('play').onclick = () => {
  if (clock) return pause();
  if (index === frames().length-1) index = 0;
  draw();
  $('play').textContent = 'Pause';
  clock = setInterval(() => {
    index++;
    draw();
    if (index === frames().length-1) pause();
  }, 600);
};
$('run').onclick = () => {
  if (!draft) return start();
  if (valid(all('#inputs input[type=number]:not(#nx):not(#ny)'))) work('Computing recorded frames…', execute);
};
$('cancel').onclick = () => job?.abort();
$('replay').onclick = () => work('Checking source and recomputing every frame…', async () => {
  await replay(run.raw, idOf(run));
  return `Verified last result · ${pin(run)} · Draft preserved.`;
});
$('fork').onclick = () => {
  baseline = run;
  setDraft(run.data.spec);
  show(true);
  message('Draft copied from the last result. Run to compare aligned cells and times.');
};
$('unpin').onclick = () => {
  baseline = null;
  show(editing);
};
function download(raw, name) {
  const a = elem('a');
  a.download = `${name}-${pin(run)}.json`;
  a.href = URL.createObjectURL(new Blob([raw], {type:'application/json'}));
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
$('export').onclick = () => download(run.raw, 'spatial');
$('bound-download').onclick = () => download(bound.raw, 'spatial-bound');
$('open').onclick = () => $('file').click();
$('file').onchange = () => {
  const file = $('file').files[0];
  $('file').value = '';
  if (!file) return;
  if (file.size > LIMIT) return message('Record exceeds one MiB.', true);
  work('Verifying import…', async () => accept(await replay(file)));
};

function saveKey() { return PREFIX + idOf(run); }
$('save').onclick = () => {
  pause();
  try {
    localStorage.setItem(saveKey(), JSON.stringify({raw: run.raw, index}));
    message(`Saved ${pin(run)} at frame ${index} in this browser.`);
  } catch {
    message('Storage unavailable or full. Export the result to keep it.', true);
  }
};

function loadSaved(key, compare) {
  $('notebook').close();
  work('Replaying saved record…', async () => {
    const saved = localStorage.getItem(key);
    if (!saved || saved.length > 2*LIMIT) throw Error('Missing or oversized notebook entry.');
    const {raw, index} = JSON.parse(saved);
    if (typeof raw !== 'string' || new Blob([raw]).size > LIMIT) throw Error('Invalid notebook record.');
    const verified = await replay(raw, key.slice(PREFIX.length));
    if (!Number.isInteger(index) || index < 0 || index >= verified.data.result.frames.length) {
      throw Error('Invalid saved frame.');
    }
    if (!compare) return accept(verified, index);
    if (!aligned(verified)) throw Error('Comparison requires matching sources, model family, grid and event times.');
    baseline = verified;
    show(false);
    return '';
  });
}

$('book').onclick = () => {
  pause();
  try {
    $('saved').replaceChildren();
    for (const key of Object.keys(localStorage)) {
      if (!key.startsWith(PREFIX) || !/^[a-f0-9]{64}$/.test(key.slice(PREFIX.length))) continue;
      const article = elem('article'), actions = elem('div', undefined, 'actions');
      const open = elem('button', 'Replay & open');
      open.onclick = () => loadSaved(key, false);
      const compare = elem('button', 'Compare');
      compare.disabled = !run;
      compare.onclick = () => loadSaved(key, true);
      const remove = elem('button', 'Delete');
      remove.onclick = () => {
        if (!confirm('Remove this saved record and frame from the browser?')) return;
        localStorage.removeItem(key);
        article.remove();
      };
      actions.append(open, compare, remove);
      article.append(elem('code', key.slice(PREFIX.length)), actions);
      $('saved').append(article);
    }
    if (!$('saved').children.length) $('saved').append(elem('p', 'Save a completed result to start a notebook.'));
    $('notebook').showModal();
  } catch {
    message('Browser storage is unavailable.', true);
  }
};
$('close').onclick = () => $('notebook').close();
$('examples').onclick = () => { pause(); $('seeds').showModal(); };
$('dismiss').onclick = () => $('seeds').close();
async function example(name) {
  setDraft((await request(name)).data);
  cell = 0;
  show(true);
}
for (const [id, path] of [['sample-tracer','example'], ['sample-aqueous','aqueous']]) {
  $(id).onclick = () => {
    $('seeds').close();
    work('Loading admitted example…', () => example(path));
  };
}
function start() {
  if (location.hash === '#world') {
    history.replaceState(null, '', '/field');
    return work('Verifying the transferred spatial record…', async () => {
      const raw = sessionStorage.getItem('vitriol-world-open');
      sessionStorage.removeItem('vitriol-world-open');
      if (!raw || new Blob([raw]).size > LIMIT) throw Error('Missing or oversized world transfer. Reopen the result from Create.');
      const verified = await replay(raw);
      setDraft(verified.data.spec);
      return accept(verified);
    });
  }
  work('Computing the tracer example…', async () => {
    await example('example');
    return execute();
  });
}
start();
