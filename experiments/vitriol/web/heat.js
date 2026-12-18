'use strict';

// Never draw from an imported file. A verified response supplies the frames,
// and the untouched canonical response text supplies downloads and replays.
const $ = id => document.getElementById(id);
const LIMIT = 1 << 20;
let draft, record, job, dirty = true;
let cell = 0, stage = 0, sample = 0;
const current = () => draft.stages[stage];
const frames = () => record.data.result.frames;
const fmt = (n, digits = 6) => Number(n.toPrecision(digits)).toString();
const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const value = (node, n, unit) => {
  node.textContent = n == null ? '—' : fmt(n) + ' ' + unit;
  node.title = n == null ? '' : String(n);
};
const button = (label, fn, cls) => {
  const b = el('button', label, cls);
  b.onclick = fn;
  return b;
};
const has = (list, key) => list.some(x => x.join() === key);
const except = (list, key) => list.filter(x => x.join() !== key);
const pair = key => key.split(',').map(Number);
const contact = bath => [bath.cell, bath.side].join(',');
// Native numeric inputs may rewrite the user's token before validation.
// Check decimal equality with the shortest JSON spelling before dispatch.
function decimal(token) {
  const match = /^([+-]?)([0-9]*)(?:[.]([0-9]*))?(?:e([+-]?[0-9]+))?$/i.exec(token);
  if (!match || !(match[2] || match[3])) return null;
  const digits = (match[2]+(match[3] || '')).replace(/^0+/, '');
  if (!digits) return '0';
  const tail = digits.replace(/0+$/, '');
  const power = Number(match[4] || 0) - (match[3]?.length || 0) + digits.length - tail.length;
  return (match[1] === '-' ? '-' : '') + tail + 'e' + power;
}
function numeric(input) {
  const text = input.value.trim();
  const number = text.length <= 64 ? Number(text) : NaN;
  const valid = Number.isFinite(number) && decimal(text) === decimal(String(number))
    && number >= Number(input.min) && number <= Number(input.max)
    && (input.step !== '1' || Number.isInteger(number));
  input.setCustomValidity(valid ? '' : 'Enter ' + (input.step === '1' ? 'an integer' : 'a number')
    + ' from '+input.min+' to '+input.max+' that round-trips without decimal changes.');
  return valid ? number : null;
}

function hasInvalid(x) {
  return x === null || (typeof x === 'object' && Object.values(x).some(hasInvalid));
}

function status(text = '', failed = false) {
  $('notice').hidden = failed || !text;
  $('failure').hidden = !failed;
  $(failed ? 'failure' : 'notice').textContent = text;
  if (failed && $('failure').getBoundingClientRect().top < 0) $('failure').scrollIntoView();
}

function controls() {
  $('upload').disabled = $('example').disabled = !!job;
  $('settings').disabled = !!job || !draft;
  $('run').disabled = !!job;
  $('run').textContent = draft ? 'Run model' : 'Retry example';
  $('replay').disabled = $('download').disabled = !!job || dirty;
  $('restore').hidden = !record || !dirty;
  $('restore').disabled = !!job;
  $('cancel').hidden = !job;
  $('scene').inert = $('history').inert = !!job;
  $('mode').textContent = !draft ? 'Loading' : dirty ? 'Draft' : 'Modeled';
  for (const id of ['timeline','traces','audit']) $(id).hidden = dirty;
  $('draft-note').hidden = !dirty;
}

async function request(route, body) {
  const opts = body === undefined ? {} : {
    method: 'POST', headers: {'Content-Type':'application/json','X-Vitriol':'1'}, body
  };
  const response = await fetch('/api/thermal-' + route, {...opts, signal: job.signal});
  const raw = await response.text();
  if (new Blob([raw]).size > LIMIT) throw Error('Response exceeds one MiB.');
  const data = JSON.parse(raw);
  if (!response.ok) throw Error(data.error || 'The model refused this request.');
  return {data, raw};
}

async function work(label, act) {
  if (job) return;
  job = new AbortController();
  controls();
  status(label);
  try {
    const result = await act();
    if (job.signal.aborted) throw Error('Cancelled.');
    accept(result);
    status(label === 'Verifying…' ? 'Verified by recomputing all thermal frames.' : '');
  } catch (e) {
    if (job.signal.aborted) status('Cancelled. No new result was accepted.');
    else status(e.message, true);
  } finally {
    job = null;
    controls();
  }
}

function accept(result) {
  record = result;
  draft = structuredClone(record.data.spec);
  dirty = false;
  cell = stage = sample = 0;
  $('frame').max = frames().length - 1;
  $('nx').value = draft.nx;
  $('ny').value = draft.ny;
  numeric($('nx'));
  numeric($('ny'));
  $('edge').replaceChildren();
  $('channel').replaceChildren();
  const channels = new Map([['net','All baths · net']]);
  for (const item of draft.stages) {
    for (const bath of item.baths) {
      channels.set('bath:' + contact(bath), 'Bath · cell ' + bath.cell + ' ' + bath.side);
    }
  }
  for (const {tail,head} of frames()[0].faces) {
    channels.set('face:' + [tail,head], 'Face · ' + tail + ' → ' + head);
  }
  for (const [id,label] of channels) $('channel').add(new Option(label,id));
  if (channels.size > 1) $('channel').selectedIndex = 1;
  editor();
  const {verification:v,result:r} = record.data;
  $('evidence').textContent = [v.parameters,v.empirical].join(' · ');
  value($('residual'),r.max_cell_residual_J,'J');
  value($('estimate'),r.state_error_estimate_K,'K');
  $('source-pin').textContent = v.source_sha256;
  $('record-pin').textContent = v.record_sha256;
  $('receipt').textContent = JSON.stringify({spec:draft, verification:v, ledgers:r.ledgers},null,2);
  $('balances').replaceChildren();
  for (const entry of r.ledgers) {
    const tr = el('tr');
    tr.append(el('td',entry.stage + 1));
    for (const name of ['change_J','external_J','residual_J','tolerance_J']) {
      const td = el('td',fmt(entry[name]));
      td.title = entry[name];
      tr.append(td);
    }
    $('balances').append(tr);
  }
  render();
}

function budget() {
  const total = draft.stages.reduce((sum,x) => sum + x.steps,0);
  $('budget').textContent = total + ' / 24 steps';
  $('add-stage').disabled = total >= 24 || draft.stages.length >= 4;
}
function edit(rebuild = false) {
  dirty = true;
  status();
  if (rebuild) editor();
  budget();
  controls();
  render();
}

function editor() {
  $('capacity').value = draft.capacity_J_K;
  $('conductance').value = draft.conductance_W_K;
  $('dt').value = draft.dt_s;
  $('steps').value = current().steps;
  $('start').value = draft.initial_K[cell];
  for (const id of ['capacity','conductance','dt','steps','start']) numeric($(id));
  const old = $('edge').value;
  $('edge').replaceChildren();
  const sites = new Map();
  const {nx, ny} = draft;
  for (let i=0; i<nx*ny; i++) {
    const x = i % nx, y = Math.floor(i/nx);
    const edge = j => $('edge').add(new Option(i+' → '+j, [i,j].join()));
    const site = side => sites.set(i+','+side, 'Cell '+i+' · '+side);
    if (x < nx-1) edge(i+1); else site('E');
    if (y < ny-1) edge(i+nx); else site('S');
    if (x === 0) site('W');
    if (y === 0) site('N');
  }
  if ([...$('edge').options].some(o => o.value === old)) $('edge').value = old;
  $('edge-controls').hidden = !$('edge').value;
  updateBarrier();

  const tabs = $('stage-tabs');
  tabs.replaceChildren();
  draft.stages.forEach((item,i) => {
    const b = button(String(i+1),() => {
      if (dirty) {
        stage = i;
        editor();
        render();
      } else move(frames().findIndex(f => f.stage === i));
    });
    b.setAttribute('aria-pressed',i === stage);
    b.setAttribute('aria-label','Stage '+(i+1));
    tabs.append(b);
  });
  const add = button('+',() => {
    draft.stages.push({steps:1,open:[],baths:[]});
    stage = draft.stages.length-1;
    edit(true);
  });
  add.id = 'add-stage';
  add.setAttribute('aria-label','Add stage');
  tabs.append(add);
  $('remove-stage').disabled = draft.stages.length === 1;
  budget();

  $('valves').replaceChildren();
  for (const p of draft.valves) {
    const box = el('input');
    box.type = 'checkbox';
    box.checked = has(current().open,p.join());
    box.onchange = () => {
      current().open = box.checked ? [...current().open,p] : except(current().open,p.join());
      edit();
    };
    const label = el('label',undefined,'inline');
    label.append(box,'Open valve '+p.join('–'));
    $('valves').append(label);
  }

  const occupied = new Set(current().baths.map(contact));
  const free = [...sites.keys()].find(k => !occupied.has(k));
  $('add-bath').disabled = !free;
  $('add-bath').onclick = () => {
    const [i,side] = free.split(',');
    current().baths.push({cell:Number(i), side, temperature_K:298.15, conductance_W_K:0.5});
    edit(true);
  };
  $('baths').replaceChildren();
  current().baths.forEach((bath,i) => {
    const article = el('article');
    const row = el('div',undefined,'row');
    const select = el('select');
    select.setAttribute('aria-label','Bath '+(i+1)+' exterior face');
    for (const [k,name] of sites) {
      if (!occupied.has(k) || k === contact(bath)) select.add(new Option(name,k));
    }
    select.value = contact(bath);
    select.onchange = () => {
      const [id,side] = select.value.split(',');
      bath.cell = Number(id);
      bath.side = side;
      edit(true);
    };
    row.append(select,button('Remove',() => { current().baths.splice(i,1); edit(true); },'link'));
    const inputs = el('div',undefined,'pair');
    for (const [key,label,low,high] of [
      ['temperature_K','Bath (K)',278.15,318.15], ['conductance_W_K','Link (W/K)',0.01,1]
    ]) {
      const wrap = el('label',label);
      const input = el('input');
      Object.assign(input,{type:'text',inputMode:'decimal',autocomplete:'off',min:low,max:high,step:'any',required:true,value:bath[key]});
      input.setAttribute('aria-label','Bath '+(i+1)+' '+label);
      input.oninput = () => { bath[key] = numeric(input); edit(); };
      wrap.append(input);
      inputs.append(wrap);
    }
    article.append(row,inputs);
    $('baths').append(article);
  });
}

function updateBarrier() {
  const edge = $('edge').value;
  $('barrier').value = has(draft.walls,edge) ? 'wall' : has(draft.valves,edge) ? 'valve' : 'open';
}

function map(frame) {
  const t = frame ? frame.temperature_K : draft.initial_K;
  $('cells').style.setProperty('--nx',draft.nx);
  const tiles = t.map((n,i) => {
    const b = button('',() => {
      cell = i;
      $('start').value = draft.initial_K[i];
      numeric($('start'));
      render();
      $('cell-'+i).focus({preventScroll:true});
    },'tile');
    b.id = 'cell-'+i;
    b.setAttribute('aria-pressed',cell === i);
    const number = Number.isFinite(n) && (!!frame || (n >= 278.15 && n <= 318.15));
    const label = number ? n.toFixed(2) + ' K' : 'Check K';
    b.title = 'Cell '+i+' · '+(number ? n+' K' : 'invalid draft');
    b.append(el('span','Cell '+i),el('strong',label));
    if (number) {
      const a = [248,246,239], z = n < 298.15 ? [131,184,242] : [255,162,117];
      const rgb = a.map((v,j) => Math.round(v+(z[j]-v)*Math.abs(n-298.15)/20));
      b.style.setProperty('--tile','rgb('+rgb.join()+')');
    }
    return b;
  });
  for (const bath of current().baths) {
    const m = el('b',undefined,bath.side);
    m.title = bath.side+' bath · '+bath.temperature_K+' K';
    tiles[bath.cell].append(m);
  }
  for (const [a,b] of [...draft.walls,...draft.valves]) {
    const key = [a,b].join();
    const wall = has(draft.walls,key), open = has(current().open,key);
    const direction = b === a+1 && draft.nx !== 1 ? 'right' : 'down';
    const mark = el('i',wall ? '' : open ? '◇' : '◆',direction+(wall ? ' wall' : ''));
    mark.title = a+' → '+b+' · '+(wall ? 'Wall' : open ? 'Valve open' : 'Valve closed');
    tiles[a].append(mark);
  }
  $('cells').replaceChildren(...tiles);
  $('selected-label').textContent = $('probe').textContent = 'Cell '+cell;
  value($('reading'),t[cell],'K');
  $('energy').textContent = frame ? 'Energy '+fmt(frame.energy_J[cell])+' J' : 'Initial temperature';
}

function move(i) {
  if (job || dirty || i < 0 || i >= frames().length) return;
  sample = i;
  if (stage !== frames()[i].stage) {
    stage = frames()[i].stage;
    editor();
  }
  render();
}

function flow(f) {
  const [kind,key] = $('channel').value.split(':');
  if (kind === 'net') return {transfer_J:f.external_J};
  return kind === 'bath' ? f.baths.find(b => contact(b) === key)
    : f.faces.find(x => [x.tail,x.head].join() === key);
}

function render() {
  const f = dirty ? null : frames()[sample];
  map(f);
  if (!f) return;
  $('frame').value = sample;
  $('event').textContent = 'Stage '+(f.stage+1)+' · '+f.side;
  $('time').textContent = fmt(f.time_s)+' s';
  $('position').textContent = 'Sample '+(sample+1)+' of '+frames().length;
  $('back').disabled = sample === 0;
  $('next').disabled = sample === frames().length-1;
  [...$('balances').children].forEach((row,i) => row.classList.toggle('current',i === stage));
  const contact = flow(f);
  value($('transfer'),contact?.transfer_J,'J');
  value($('power'),contact?.power_W,'W');
  const face = $('channel').value.startsWith('face:');
  $('sign').textContent = face
    ? ({OPEN:'Open', WALL:'Insulating wall', VALVE_OPEN:'Open valve', VALVE_CLOSED:'Closed valve'})[contact.state]
      +' · Positive in the arrow direction. J over the previous interval, W at this sample.'
    : 'Positive into cells. J over the previous interval. W is instantaneous for a single bath. Gaps mark inactive baths.';
  const temperatures = [], heat = [];
  $('samples').replaceChildren();
  frames().forEach((frame,i) => {
    const reading = flow(frame);
    const temp = frame.temperature_K[cell];
    temperatures.push(temp);
    heat.push(reading?.transfer_J);
    const tr = el('tr');
    tr.append(el('td', i+1));
    for (const n of [temp, reading?.transfer_J, reading?.power_W]) {
      const td = el('td', n == null ? '—' : fmt(n));
      if (n != null) td.title = n;
      tr.append(td);
    }
    $('samples').append(tr);
  });
  plot('temperatures',temperatures,'K');
  plot('heats',heat,'J');
}

function plot(id,series,unit) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox','0 0 300 142');
  svg.setAttribute('role','img');
  svg.setAttribute('aria-label',unit === 'J' ? 'Heat by sample in joules' : 'Temperature by sample in kelvin');
  function draw(tag,attrs,label) {
    const node = document.createElementNS(svg.namespaceURI,tag);
    for (const [name,v] of Object.entries(attrs)) node.setAttribute(name,v);
    if (label !== undefined) node.textContent = label;
    svg.append(node);
    return node;
  }
  const points = series.filter(Number.isFinite);
  const bars = unit === 'J';
  if (bars) points.push(0);
  let low = Math.min(...points), high = Math.max(...points);
  if (high-low < 1e-7) { low -= 0.1; high += 0.1; }
  const spacing = 228/series.length;
  const x = i => 61+(i+0.5)*spacing;
  const y = n => 113-(n-low)/(high-low)*99;
  const levels = bars && high > 0 && low < 0 ? [low,0,high] : [low,high];
  for (const v of levels) {
    draw('line',{x1:60,x2:290,y1:y(v),y2:y(v),stroke:v === 0 ? '#879cad' : '#dae4eb'});
    if (v !== 0 || Math.min(y(0)-14,113-y(0)) > 11 || low === 0 || high === 0) {
      const label = fmt(v,5);
      draw('text',{x:55,y:y(v)+4,'text-anchor':'end'},label.length > 8 ? v.toExponential(1) : label);
    }
  }
  draw('line',{x1:x(sample),x2:x(sample),y1:8,y2:118,stroke:'#9cbeb6','stroke-width':1.5});
  series.forEach((v,i) => {
    if (!Number.isFinite(v)) return;
    const color = bars ? (v < 0 ? '#2464a5' : '#b3521e') : '#007267';
    if (bars) draw('line',{x1:x(i),x2:x(i),y1:y(0),y2:y(v),stroke:color,
                           'stroke-width':Math.min(10,0.63*spacing)});
    const marker = draw('circle',{cx:x(i),cy:y(v),r:i===sample ? 4 : 2.5,fill:color});
    marker.setAttribute('data-value',v);
    const hit = draw('rect',{x:x(i)-spacing/2,y:6,width:spacing,height:115,fill:'transparent','data-index':i});
    const title = document.createElementNS(svg.namespaceURI,'title');
    title.textContent = 'Sample '+(i+1)+' · '+v+' '+unit;
    hit.append(title);
    hit.onclick = () => move(i);
  });
  const ticks = Math.ceil(series.length/7);
  series.forEach((v,i) => {
    if (i%ticks===0) draw('text',{x:x(i),y:135,'text-anchor':'middle'},i+1);
  });
  $(id).replaceChildren(svg);
}

for (const [id,key] of [['capacity','capacity_J_K'],['conductance','conductance_W_K'],['dt','dt_s']]) {
  $(id).oninput = () => { draft[key] = numeric($(id)); edit(); };
}
$('start').oninput = () => { draft.initial_K[cell] = numeric($('start')); edit(); };
$('steps').oninput = () => { current().steps = numeric($('steps')); edit(); };
$('edge').onchange = updateBarrier;
$('barrier').onchange = () => {
  const key = $('edge').value;
  draft.walls = except(draft.walls,key);
  draft.valves = except(draft.valves,key);
  for (const st of draft.stages) st.open = except(st.open,key);
  if ($('barrier').value === 'wall') draft.walls.push(pair(key));
  if ($('barrier').value === 'valve') draft.valves.push(pair(key));
  edit(true);
};
$('remove-stage').onclick = () => {
  draft.stages.splice(stage,1);
  stage = Math.min(stage,draft.stages.length-1);
  edit(true);
};
for (const id of ['nx','ny']) $(id).oninput = () => numeric($(id));
$('new-grid').onclick = () => {
  const nx = numeric($('nx')), ny = numeric($('ny'));
  if (!nx || !ny || !$('nx').checkValidity() || !$('ny').checkValidity() || nx*ny > 36) {
    return status('Use 1–8 rows and columns and at most 36 cells.',true);
  }
  Object.assign(draft,{nx,ny,initial_K:Array(nx*ny).fill(298.15),walls:[],valves:[],
                       stages:[{steps:4,open:[],baths:[]}]});
  cell = stage = 0;
  edit(true);
};

$('frame').oninput = () => move(Number($('frame').value));
$('back').onclick = () => move(sample-1);
$('next').onclick = () => move(sample+1);
$('channel').onchange = render;
$('restore').onclick = () => { status(); accept(record); controls(); };
$('cancel').onclick = () => job?.abort();

function demo() {
  work('Loading thermal example…',async () => {
    const example = await request('example');
    return request('run',example.raw);
  });
}
$('example').onclick = demo;
$('run').onclick = () => {
  if (!draft) return demo();
  const invalid = $('settings').querySelector('input:invalid:not(#nx):not(#ny)');
  if (invalid) {
    status(invalid.validationMessage,true);
    return invalid.reportValidity();
  }
  if (hasInvalid(draft)) return status('A cell or stage has an invalid value. Correct the draft before running.',true);
  work('Computing all samples…',() => request('run',JSON.stringify(draft)));
};
$('replay').onclick = () => work('Verifying…',() => request('replay',record.raw));
$('download').onclick = () => {
  if (dirty || job) return;
  const link = el('a');
  link.download = 'smartchem-heat-'+record.data.verification.record_sha256.slice(0,12)+'.json';
  link.href = URL.createObjectURL(new Blob([record.raw],{type:'application/json'}));
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href),3000);
};
$('upload').onclick = () => $('file').click();
$('file').onchange = () => {
  const file = $('file').files[0];
  $('file').value = '';
  if (!file) return;
  work('Verifying…',async () => {
    if (file.size > LIMIT) throw Error('File exceeds one MiB.');
    const raw = new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(await file.arrayBuffer());
    return request('replay',raw);
  });
};
demo();
