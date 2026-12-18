'use strict';

// This editor makes declarations only. The worker owns material admission,
// conversions, execution and replay. Preserve every returned byte on export.
const $ = id => document.getElementById(id);
const LIMIT = 1 << 20;
const PREFIX = 'vitriol.world.1:';
let families, draft, accepted, last, job;
const family = () => families[draft.family];
const isField = () => 'nx' in draft.system;
const identity = record => record.data.verification.record_sha256;
const child = record => record.data.record;
const names = {
  nominal: 'Nominal constants', phreeqc_effective: 'PHREEQC effective',
  tracer: 'Synthetic tracer', ideal: 'Ideal', davies: 'Davies',
  'acetate-ideal': 'Ideal', 'acetate-davies': 'Davies',
  lie: 'Lie splitting', strang: 'Strang splitting', monolithic: 'Monolithic',
  mol: 'mol', mmol: 'mmol', umol: 'µmol', bulk: 'Bulk', membrane: 'Membrane', closed: 'Closed'
};

function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
function container(cls, ...nodes) {
  const div = el('div', undefined, cls);
  div.append(...nodes);
  return div;
}
function button(text, action, title) {
  const node = el('button', text, 'link');
  node.onclick = action;
  if (title) {
    node.title = title;
    node.setAttribute('aria-label', title);
  }
  return node;
}
function label(name, node) {
  const wrapped = el('label', name);
  wrapped.append(node);
  return wrapped;
}
function options(select, choices, current, describe = key => names[key] || key) {
  select.replaceChildren(...choices.map(k => new Option(describe(k), k)));
  select.value = current;
}
function choice(name, id, target, key, choices, describe, refresh) {
  const node = el('select');
  node.id = id;
  options(node, choices, target[key], describe);
  node.onchange = () => {
    target[key] = choices[node.selectedIndex];
    refresh?.();
    changed();
  };
  return label(name,node);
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
function number(title, id, target, key, fixed=false) {
  const input = el('input');
  Object.assign(input, {id, inputMode: 'decimal', required: true,
    value: target[key] ?? '', disabled: fixed, autocomplete: 'off'});
  input.oninput = () => {
    const value = exactNumber(input.value.trim());
    input.setCustomValidity(value !== null ? '' : 'Enter a finite number that round-trips without decimal changes.');
    target[key] = value;
    changed();
  };
  return label(title,input);
}

function toggle(title, checked, update) {
  const node = el('input');
  node.type = 'checkbox';
  node.checked = checked;
  node.onchange = () => { update(node.checked); changed(); };
  const wrapped = el('label', undefined, 'tick');
  wrapped.append(node,title);
  return wrapped;
}
function message(text='', error=false) {
  $('notice').hidden = error || !text;
  $('failure').hidden = !error;
  const box = $(error ? 'failure' : 'notice');
  box.textContent = text;
  if (error && box.getBoundingClientRect().top < 0) box.scrollIntoView();
}
function controls() {
  $('editor').disabled = !!job || !draft;
  $('cancel').hidden = !job;
  $('reset').textContent = !draft && !job ? 'Retry registry' : 'Load example';
  $('reset').disabled = !!job;
  for (const id of ['clear','check','import','book']) $(id).disabled = !!job || !draft;
  for (const id of ['open','replay','export','save']) $(id).disabled = !!job || !last;
  $('run').disabled = !!job || !accepted;
}
async function request(route, body, group='world') {
  const opts = body === undefined ? {} : {method: 'POST', body,
    headers: {'X-Vitriol': '1', 'Content-Type': 'application/json'}};
  const response = await fetch('/api/' + group + '-' + route, {...opts, signal: job.signal});
  const raw = await response.text();
  if (new Blob([raw]).size > LIMIT) throw Error('Response exceeds the one MiB limit.');
  const data = JSON.parse(raw);
  if (!response.ok && !(route === 'check' && data.status === 'REFUSED')) {
    throw Error(data.error || 'Request refused.');
  }
  return {data,raw};
}
async function work(title, action) {
  if (job) return;
  job = new AbortController();
  controls();
  message(title);
  try {
    message(await action());
  } catch (err) {
    if (job.signal.aborted) message('Cancelled. No result was replaced.');
    else message(err.message, true);
  } finally {
    job = null;
    controls();
  }
}
$('cancel').onclick = () => job?.abort();

function map() {
  const sys = draft.system, grid = isField();
  const panel = $('map');
  panel.replaceChildren();
  panel.classList.toggle('lattice', grid);
  panel.style.gridTemplateColumns = grid ? `repeat(${sys.nx}, minmax(0,1fr))` : '';
  const locations = grid ? Array.from({length:sys.nx*sys.ny}, (_,i) => i) : Object.keys(sys.volumes_L);
  for (const at of locations) {
    const contents = draft.inventory.filter(item => item.at === at);
    const node = el('article', undefined, contents.length ? 'stocked' : '');
    const heading = grid ? 'Cell ' + at : at + ' · ' + (sys.volumes_L[at] ?? '?') + ' L';
    node.append(el('h4', grid ? at : heading));
    const lines = contents.map(row => `${family().materials[row.material].label} · ${row.amount ?? '?'} ${names[row.unit]}`);
    if (!grid) for (const line of lines) node.append(el('small', line));
    node.title = [heading,...lines].join(' · ');
    node.setAttribute('aria-label',node.title);
    panel.append(node);
  }
  $('map-hint').textContent = grid ?
    'Dark cells have inventory declarations. Cell 0 is at the top left. Numbers advance to the right.' :
    'Declared inputs by compartment, before any model projection.';
  $('destination').textContent =
    `${grid ? 'Spatial' : 'Workbench'} · ${draft.inventory.length} entries · ${draft.schedule.length} stages`;
}

// A formal receipt and the world record have different sources and pins.
let handoff;
function forgetHandoff() {
  handoff = null;
  $('handoff').hidden = true;
  $('mapped').textContent = $('response').textContent = '';
}
function stockPanel() {
  forgetHandoff();
  const acid = family().materials.acid;
  $('molecule').hidden = !acid;
  if (!acid) return;
  const at = isField() ? Array.from({length: draft.system.nx * draft.system.ny}, (_,i) => i)
                       : [acid.compartment];
  const old = $('place').value;
  options($('place'),at,at.find(i => String(i) === old) ?? at[0],
          i => (isField() ? 'Cell ' : 'Vessel ') + i);
}
for (const key of ['place','dose','dose-unit']) $(key).oninput = forgetHandoff;
function transfer(operation) {
  forgetHandoff();
  return work('Checking the molecular input…',async () => {
    const {identity,phase} = family().materials.acid;
    const at = isField() ? Number($('place').value) : $('place').value;
    const amount = exactNumber($('dose').value.trim());
    if (amount === null) throw Error('Use a finite stock amount without decimal rounding.');
    const stock = {identity,phase,at,amount,unit:$('dose-unit').value};
    const body = JSON.stringify({schema:'vitriol-bridge/1',operation,
      initial:{acetic_acid:1,water:1},stock,world:draft});
    const reply = await request('run',body,'bridge');
    const ok = reply.data.decision === 'ADMITTED';
    if ((!ok && reply.data.decision !== 'NO_MODEL') || ok !== !!reply.data.world) {
      throw Error('Invalid transfer decision.');
    }
    const unit = names[stock.unit];
    $('response').textContent = ok ?
      'Verified input · ' + amount + ' ' + unit + ' at ' + at + '. Review before applying. No experiment has run.' :
      'NO_MODEL · An atom map cannot supply rates. Your draft is unchanged.';
    $('use-stock').hidden = !ok;
    $('mapped').textContent = JSON.stringify(reply.data,null,2);
    $('handoff').hidden = false;
    handoff = reply;
    return '';
  });
}
$('preview-stock').onclick = () => transfer('set_acid_stock');
$('ask-law').onclick = () => transfer('infer_rates');
$('use-stock').onclick = () => {
  if (!handoff?.data.world || job) return;
  draft = structuredClone(handoff.data.world);
  render();
  message('Acid stock updated. Check the full world before running.');
};
$('save-map').onclick = () => {
  if (handoff) download('handoff',handoff);
};

function changed() {
  stockPanel();
  accepted = null;
  $('status').className = 'badge';
  $('status').textContent = 'Unchecked';
  $('decisions').replaceChildren();
  $('draft').textContent = JSON.stringify(draft,null,2);
  controls();
  map();
  message();
}

function system() {
  const s = draft.system;
  const panel = $('geometry');
  panel.replaceChildren();
  if (!isField()) {
    const volumes = Object.keys(s.volumes_L).map(k =>
      number(k + ' volume (L)', 'volume-'+k, s.volumes_L, k, draft.family === 'calcite'));
    panel.append(container('trio', ...volumes));
    return;
  }
  const dimensions = el('details');
  const summary = el('summary', `${s.nx} × ${s.ny} grid · Change dimensions`);
  const size = {};
  for (const id of ['nx','ny']) {
    size[id] = el('input');
    Object.assign(size[id], {id,inputMode:'numeric',value:s[id],required:true});
  }
  const build = button('Create empty grid', () => {
    const nx = exactNumber(size.nx.value.trim()), ny = exactNumber(size.ny.value.trim());
    if (![nx,ny].every(n => Number.isInteger(n) && n > 0 && n <= 8) || nx*ny > 36) {
      return message('Use 1–8 rows and columns with at most 36 cells.', true);
    }
    Object.assign(s, {nx,ny, walls:[], valves:[], reactive_cells:[],
      inlet_mol_s: Array(nx*ny).fill(0), outlet_L_s: Array(nx*ny).fill(0)});
    draft.inventory = [];
    draft.schedule = [{steps:4,open:[]}];
    render();
  });
  build.id = 'build';
  dimensions.append(summary, container('grid-config', label('Columns',size.nx),
    label('Rows',size.ny),build),
    el('p','Creating a grid replaces the inventory, barriers, reactive cells, boundary rates and schedule.'));
  panel.append(dimensions);
  const tracer = draft.family === 'tracer';
  const transport = number(tracer ? 'A exchange (L/s)' : 'Bulk exchange (L/s)', 'ga', s.conductance_L_s, 'A');
  if (!tracer) {
    transport.addEventListener('input', () => {
      s.conductance_L_s.B = s.conductance_L_s.A;
      changed();
    });
  }
  panel.append(container('trio', number('Cell volume (L)','volume',s,'cell_volume_L'),
    number('Step size (s)','dt',s,'dt_s'), transport));
  if (tracer) {
    const kinetics = el('details');
    const cells = el('div');
    for (let i = 0; i < s.nx*s.ny; i++) {
      cells.append(toggle('Cell '+i,s.reactive_cells.includes(i), enabled => {
        s.reactive_cells = enabled ? [...s.reactive_cells,i] : s.reactive_cells.filter(k => k !== i);
      }));
    }
    kinetics.append(el('summary','Tracer rates & reactive cells'),
      container('pair',number('B exchange (L/s)','gb',s.conductance_L_s,'B'),
        number('S → A (s⁻¹)','kd',s,'dissolution_s')),
      container('pair',number('A → B (s⁻¹)','kf',s,'forward_s'),
        number('B → A (s⁻¹)','kr',s,'reverse_s')),
      el('p','Check cells for reversible A ⇌ B. Solid S can dissolve in every cell.'),cells);
    panel.append(kinetics);
  }
  const topology = pairs => pairs.map(pair => pair.join('–')).join(', ') || 'none';
  panel.append(el('p',`Walls ${topology(s.walls)} · Valves ${topology(s.valves)}. Fork the result in Spatial to edit faces and boundaries.`));
}

function stockRows() {
  const materials = family().materials;
  const keys = Object.keys(materials).filter(key => !materials[key].fixed);
  $('stocks').replaceChildren();
  $('material-hint').textContent = 'Declare each material once per location. Changing units reinterprets the number. Fixed stocks stay locked.';
  draft.inventory.forEach((entry, i) => {
    const item = materials[entry.material];
    const article = el('article');
    const material = choice('Material','material-'+i,entry,'material',
      item.fixed ? [entry.material] : keys, key => materials[key].label, () => {
        if (!isField()) entry.at = materials[entry.material].compartment;
        stockRows();
      });
    material.querySelector('select').disabled = item.fixed;
    const places = isField() ? Array.from({length:draft.system.nx*draft.system.ny},(_,n)=>n) : [item.compartment];
    const location = choice(isField() ? 'Cell' : 'Vessel','at-'+i,entry,'at',places,String);
    location.querySelector('select').disabled = places.length === 1;
    const units = choice('Unit','unit-'+i,entry,'unit',['mol','mmol','umol']);
    units.querySelector('select').disabled = item.fixed;
    const remove = button('×',() => {
      draft.inventory.splice(i,1);
      stockRows();
      changed();
    },'Remove material '+(i+1));
    remove.disabled = item.fixed;
    article.append(container('stock',material,location,number('Amount','amount-'+i,entry,'amount',item.fixed),units,remove),
      el('p',`${item.phase} · ${item.identity} · ${item.fixed ? 'Required stock' : `${item.min_mol}–${item.max_mol} mol`}`));
    $('stocks').append(article);
  });
  if (!draft.inventory.length) $('stocks').append(el('p','Empty inventory. Add a material and choose its location.'));
  $('add-stock').disabled = draft.inventory.length >= (isField() ? draft.system.nx*draft.system.ny : 1)*Object.keys(materials).length;
}

$('add-stock').onclick = () => {
  const materials = family().materials;
  const locations = isField() ? Array.from({length:draft.system.nx*draft.system.ny},(_,n)=>n) : [null];
  for (const where of locations) {
    for (const [material, item] of Object.entries(materials)) {
      const at = where ?? item.compartment;
      if (item.fixed || draft.inventory.some(e => e.at === at && e.material === material)) continue;
      draft.inventory.push({material,at,amount:null,unit:'mmol'});
      stockRows();
      changed();
      $('amount-'+(draft.inventory.length-1)).focus();
      return;
    }
  }
};


function stages() {
  const panel = $('stages'), grid = isField(), calcite = draft.family === 'calcite';
  panel.replaceChildren();
  $('timing').textContent = grid ? 'Up to four stages and 24 steps. Checked valves are open.' :
    'Up to three stages and 64 steps.' + (calcite ? ' The calcite cell is sealed.' : '');
  draft.schedule.forEach((stage, i) => {
    const article = el('article');
    const remove = button('×', () => {
      draft.schedule.splice(i,1);
      changed();
      stages();
    }, 'Remove stage '+(i+1));
    remove.disabled = draft.schedule.length === 1;
    if (grid) {
      article.append(container('two',number(`Stage ${i+1} steps`,'steps-'+i,stage,'steps'),remove));
      for (const edge of draft.system.valves) {
        const id = edge.join('–');
        article.append(toggle('Open '+id,stage.open.some(p => p.join('–') === id), open => {
          stage.open = stage.open.filter(p => p.join('–') !== id);
          if (open) stage.open.push(edge);
        }));
      }
    } else {
      const name = el('input');
      Object.assign(name,{value:stage.name,maxLength:24,required:true});
      name.oninput = () => { stage.name = name.value; changed(); };
      article.append(container('period',label(`Stage ${i+1} name`,name),
        number('Duration (s)','duration-'+i,stage,'duration_s'),
        number('Steps','steps-'+i,stage,'n_steps'),remove));
      if (!calcite) {
        article.append(container('pair',
          choice('Exchange','mode-'+i,stage,'transport_mode',['closed','membrane','bulk']),
          choice('Gas boundary','vent-'+i,stage,'vented',[false,true],v => v ? 'Vented' : 'Sealed')));
      }
    }
    panel.append(article);
  });
  $('add-stage').disabled = draft.schedule.length >= (grid ? 4 : 3);
}
$('add-stage').onclick = () => {
  const copy = structuredClone(draft.schedule.at(-1));
  if (isField()) copy.steps = 1;
  else {
    let n = draft.schedule.length+1;
    while (draft.schedule.some(stage => stage.name === 'Stage '+n)) n++;
    Object.assign(copy, {name:'Stage '+n,n_steps:1});
  }
  draft.schedule.push(copy);
  stages();
  changed();
};

function render() {
  options($('family'),Object.keys(families),draft.family,key => families[key].label);
  options($('model'),family().models,draft.model);
  options($('scheme'),isField() ? ['strang','lie','monolithic'] : ['strang','lie'],draft.system.scheme);
  $('domain').textContent = family().scope + (draft.family === 'acetate' ?
    ' Each analytical total is limited to 0.025 mol/L per cell.' : '');
  system();
  stockRows();
  stages();
  changed();
}
function load(key) {
  draft = structuredClone(families[key].example);
  render();
}
$('family').onchange = () => load($('family').value);
$('reset').onclick = () => draft ? load(draft.family) : start();
$('clear').onclick = () => {
  draft.inventory = draft.inventory.filter(e => family().materials[e.material].fixed);
  stockRows();
  changed();
};
$('model').onchange = () => { draft.model = $('model').value; changed(); };
$('scheme').onchange = () => { draft.system.scheme = $('scheme').value; changed(); };

$('check').onclick = () => {
  for (const field of document.querySelectorAll('#editor input:not(#nx):not(#ny):not(#dose)')) {
    if (!field.checkValidity()) {
      const parent = field.closest('details');
      if (parent) parent.open = true;
      field.reportValidity();
      return;
    }
  }
  work('Checking materials, units and model scope…',async () => {
    const raw = JSON.stringify(draft);
    const {data} = await request('check',raw);
    accepted = data.status === 'ADMITTED' ? raw : null;
    $('status').textContent = data.status;
    $('status').className = accepted ? 'pass' : 'fail';
    $('decisions').replaceChildren();
    for (const d of data.decisions) {
      const item = el('li');
      item.append(el('strong',d.status,d.status === 'PASS' ? 'good' : 'caution'),
        el('span',d.stage + ' · ' + d.detail));
      $('decisions').append(item);
    }
    if (data.target_schema) $('destination').textContent = `Admitted target · ${data.target_schema}`;
    if ($('review').getBoundingClientRect().top < 0) $('review').scrollIntoView();
    return '';
  });
};

function display(record) {
  const {world,verification:v} = record.data;
  const native = child(record);
  if (native.verification.record_sha256 !== v.native_record_sha256) throw Error('Child identifier mismatch.');
  const viewer = native.spec.schema === 'vitriol-field/1' ? 'Spatial' : 'Workbench';
  $('empty').hidden = true;
  $('record').hidden = $('disposition').hidden = false;
  $('disposition').textContent = v.disposition;
  $('title').textContent = families[world.family].label + ' · ' + (names[world.model] || world.model);
  $('summary').textContent = `${world.inventory.length} inventory entries · ${native.result.frames.length} frames`;
  $('claim').textContent = `Empirical support ${v.empirical} · Uncertainty ${v.uncertainty}`;
  $('digest').textContent = identity(record);
  $('open').textContent = 'Open in ' + viewer;
  $('receipt').textContent = JSON.stringify({world,verification:v,child:native.verification}, null, 2);
  last = record;
  $('completed').scrollIntoView({block:'nearest'});
}

$('run').onclick = () => {
  if (accepted !== JSON.stringify(draft)) {
    changed();
    return message('Check this draft again before running.', true);
  }
  work('Running the checked world…', async () => {
    const record = await request('run',accepted);
    display(record);
    return '';
  });
};

function loadResult(body, expected) {
  work('Replaying the saved world…', async () => {
    if (!body || new Blob([body]).size > LIMIT) throw Error('Missing record or file exceeds one MiB.');
    const record = await request('replay',body);
    if (expected && identity(record) !== expected) throw Error('World identifier mismatch.');
    display(record);
    return 'Replayed the result. Draft preserved.';
  });
}
$('replay').onclick = () => loadResult(last.raw,identity(last));
$('import').onclick = () => $('file').click();
$('file').onchange = () => {
  const file = $('file').files[0];
  $('file').value = '';
  if (file) loadResult(file);
};

$('open').onclick = () => work('Replaying the world to open its native record…',async () => {
  const native = await request('open', last.raw);
  if (identity(native) !== last.data.verification.native_record_sha256) throw Error('Child identifier mismatch.');
  const route = native.data.spec.schema === 'vitriol-field/1' ? '/field#world' : '/#world';
  sessionStorage.setItem('vitriol-world-open', native.raw);
  location.assign(route);
  return 'Opening the native record…';
});

$('save').onclick = () => {
  try {
    localStorage.setItem(PREFIX + identity(last), last.raw);
    message('Saved the last world in this browser.');
  } catch {
    message('Storage unavailable. Export the result to keep it.',true);
  }
};
$('export').onclick = () => download('world',last);
function download(prefix,record) {
  const link = el('a');
  link.download = prefix+'-'+identity(record).slice(0,12)+'.json';
  link.href = URL.createObjectURL(new Blob([record.raw],{type:'application/json'}));
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href),1000);
}
$('book').onclick = () => {
  try {
    $('saved').replaceChildren();
    for (const key of Object.keys(localStorage)) {
      const pin = key.slice(PREFIX.length);
      if (!key.startsWith(PREFIX) || !/^[a-f0-9]{64}$/.test(pin)) continue;
      const article = el('article');
      const open = button('Replay result',() => {
        $('notebook').close();
        loadResult(localStorage.getItem(key),pin);
      });
      const remove = button('Delete',() => {
        if (!confirm('Remove this saved result from the browser?')) return;
        localStorage.removeItem(key);
        article.remove();
      });
      article.append(el('code',pin),container('actions',open,remove));
      $('saved').append(article);
    }
    if (!$('saved').children.length) $('saved').append(el('p','The notebook is empty.'));
    $('notebook').showModal();
  } catch {
    message('Storage unavailable. Import an exported file for replay.',true);
  }
};
$('close').onclick = () => $('notebook').close();

function start() {
  work('Loading the local model registry…',async () => {
    families = (await request('catalog')).data.families;
    const target = location.hash.slice(1);
    load(['calcite','acetate','exchange','tracer'].includes(target) ? target : 'exchange');
    return '';
  });
}
start();
