'use strict';
const $ = id => document.getElementById(id);
const text = (name, value, cls) => {
  const el = document.createElement(name);
  if (value !== undefined) el.textContent = value;
  if (cls) el.className = cls;
  return el;
};
function button(label, action) {
  const el = text('button', label);
  el.type = 'button';
  el.onclick = action;
  return el;
}
const initial = {schema:'vitriol-sugar/1', water_g:50, sugar_g:120, temperature_c:20, steps:[]};
const display = number => Number(number.toFixed(3)).toString();
const grams = number => display(number) + ' g';
let catalog, cards, mixture, lookup, controller, comparison;
let view = 'mix', direction = 'from', sequence = [], branches = [], trail = [];
const current = record => record.data.result.frames.at(-1);
const digest = record => record.data.verification.record_sha256;
const savedAreas = ['mixture','explore'];
function notify(message, error=false) {
  $('message').textContent = message;
  $('status').classList.toggle('error', error);
  $('status').hidden = !message;
  $('cancel').textContent = controller ? 'Cancel' : mixture ? 'Dismiss' : 'Retry';
}
function switchMode(mode) {
  view = mode;
  $('mix-tab').setAttribute('aria-pressed',mode === 'mix');
  $('find-tab').setAttribute('aria-pressed',mode === 'find');
  $('mixture').hidden = mode !== 'mix';
  $('explore').hidden = mode !== 'find';
  $('save').disabled = !(mode === 'mix' ? mixture : lookup);
}
async function work(label, task) {
  if (controller) return;
  controller = new AbortController();
  for (const id of savedAreas) $(id).inert = true;
  document.querySelector('.switch').inert = document.querySelector('.archive').inert = true;
  notify(label);
  let answer = '', failed = false;
  try {
    answer = await task() || '';
  } catch (e) {
    answer = e.name === 'AbortError' ? 'Cancelled. Nothing was changed.' : e.message;
    failed = e.name !== 'AbortError';
  } finally {
    controller = null;
    for (const id of savedAreas) $(id).inert = !mixture;
    document.querySelector('.switch').inert = document.querySelector('.archive').inert = !mixture;
    notify(answer,failed);
    switchMode(view);
  }
}
async function request(op, body) {
  const signal = controller.signal;
  const res = await fetch('/api/'+op, body !== undefined ? {
    method:'POST', headers:{'Content-Type':'application/json','X-Vitriol':'1'},
    body:typeof body === 'string' ? body : JSON.stringify(body), signal
  } : {signal});
  const raw = await res.text();
  signal.throwIfAborted();
  if (raw.length > 1048576) throw Error('Result too large for the Playground.');
  const data = JSON.parse(raw);
  if (!res.ok) throw Error(data.error || 'I could not run that step. Try a smaller experiment.');
  return {data, raw};
}
$('cancel').onclick = () => controller ? controller.abort() : mixture ? notify('') : start();

// Contents reflect model amounts. The drawing deliberately has no volume ticks.
function glassPicture(portion) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox','0 0 200 185');
  svg.setAttribute('aria-hidden','true');
  function shape(tag, attrs) {
    const el = document.createElementNS(svg.namespaceURI,tag);
    for (const [k,v] of Object.entries(attrs)) el.setAttribute(k,v);
    svg.append(el);
  }
  const {water_g:w, dissolved_g:d, crystals_g:c} = portion;
  shape('ellipse',{cx:100,cy:166,rx:77,ry:10,fill:'#d2e5de'});
  shape('path',{d:'M30 26 H170 L162 147 Q161 164 145 164 H55 Q39 164 38 147 Z',fill:'#fcfffe'});
  if (w) {
    const level = 132 - 72*Math.min(1, Math.sqrt((w+d)/240));
    shape('path',{d:'M40 '+level+' H160 L155 145 Q154 157 143 157 H57 Q46 157 45 145 Z',fill:'#88dbd2'});
    shape('ellipse',{cx:100,cy:level,rx:60,ry:7,fill:'#c2f1e9',stroke:'#5cb8ab','stroke-width':2});
    const count = d ? Math.max(1,Math.min(34,Math.round(15*d/w))) : 0;
    for(let i=0;i<count;i++) {
      shape('circle',{cx:54+(i*29)%91,cy:level+10+((i*41+18)%73)/73*(137-level),r:2.4,fill:'#09746b'});
    }
  }
  if (c) {
    const count = Math.max(2,Math.min(32,Math.ceil(3*Math.sqrt(c))));
    for(let i=0;i<count;i++) {
      const row=Math.floor(i/8), x=57+12*(i%8)+row%2*3, y=149-11*row;
      shape('rect',{x:x-5,y:y-5,width:10,height:10,rx:1,fill:i%2?'#ffe297':'#f6bc4c',
        stroke:'#85540a','stroke-width':1.3,transform:'rotate('+(i*23%44-19)+' '+x+' '+y+')'});
    }
  }
  shape('path',{d:'M31 26 L38 147 Q39 164 55 164 H145 Q161 164 162 147 L169 26',fill:'none',stroke:'#315964','stroke-width':4});
  shape('path',{d:'M49 44 L53 113',fill:'none',stroke:'#fff','stroke-linecap':'round','stroke-width':6});
  shape('ellipse',{cx:100,cy:25,rx:72,ry:9,fill:'#eafaf6',stroke:'#315964','stroke-width':3});
  return svg;
}
function glass(portion, kind) {
  const el = text('div',undefined,'glass '+kind);
  const facts = text('div'), dl = text('dl');
  facts.append(text('div',kind==='saved'?'Set aside':kind==='only'?'Your glass':'Working glass','portion'),
    text('div',portion.temperature_c+' °C','temp'),dl);
  for (const [key, name] of [['water_g','Water'],['dissolved_g','Dissolved sugar'],['crystals_g','Crystals']]) {
    const value = text('dd',grams(portion[key]));
    value.dataset.amount = key;
    dl.append(text('dt',name),value);
  }
  el.append(glassPicture(portion),facts);
  return el;
}
function description(step) {
  if (step.op === 'temperature') return step.value+' °C';
  if (step.op === 'separate') return 'Take '+step.keep;
  if (step.op === 'swap') return 'Switch glasses';
  if (step.op === 'recombine') return 'Mix back';
  return '+ '+grams(step.value)+' '+step.op;
}
function totals(frame) {
  const all = [frame.active,frame.saved].filter(Boolean);
  return {water:all.reduce((n,g)=>n+g.water_g,0),sugar:all.reduce((n,g)=>n+g.dissolved_g+g.crystals_g,0),
    crystals:all.reduce((n,g)=>n+g.crystals_g,0)};
}
function compare() {
  $('difference').hidden = !comparison;
  if (!comparison || !mixture) return;
  const before = totals(current(comparison)), now = totals(current(mixture));
  const same = display(now.water)===display(before.water) && display(now.sugar)===display(before.sugar);
  $('difference').replaceChildren(
    text('strong','Crystals across both portions'),
    text('div','Kept: '+grams(before.crystals)+' · Now: '+grams(now.crystals)),
    text('div',same?'Same total amounts of water and sugar.':'The two experiments contain different starting or added amounts.'),
    button('Clear comparison',()=>{comparison=null;compare();}));
}
function remember(record) {
  if (!record) return;
  branches = [record,...branches.filter(r=>digest(r)!==digest(record))].slice(0,6);
}
function paint() {
  const {spec,result} = mixture.data;
  const n = spec.steps.length, state = current(mixture), a = state.active;
  const before = result.frames.at(-2);
  const last = spec.steps.at(-1);
  $('glasses').replaceChildren(glass(a, state.saved?'active':'only'));
  if (state.saved) $('glasses').append(glass(state.saved,'saved'));
  $('pair').hidden = !state.saved;
  $('split').hidden = !!state.saved;
  const canSplit = a.crystals_g > 0 && a.water_g > 0;
  $('liquid').disabled = $('crystals').disabled = !canSplit;
  $('reason').textContent = state.saved ?
    'The other glass stays as it was. Mixing brings both portions to the working temperature.' :
    canSplit ? 'Take one part to explore. The other stays beside it. We assume a perfect separation.' :
    !a.water_g ? 'Add water to the dry crystals to make a liquid.' :
    'There are no crystals to separate. Try cooling or adding sugar.';
  $('hint').textContent = a.water_g && !a.dissolved_g && !a.crystals_g ? 'There’s only water here. What if you add sugar?' : !a.water_g ? 'What if you add some water to these crystals?' :
    a.crystals_g ? 'Can you get the little gold crystals to dissolve?' :
    'The sugar is still here. Can you get crystals to appear?';
  let message;
  if (!last) message = 'Gold pieces are solid sugar. Green dots show sugar dissolved in water.';
  else if (last.op === 'separate') message = 'You kept the '+last.keep+'. The other part is safe in the second glass.';
  else if (last.op === 'swap') message = 'Now you can change the other portion.';
  else {
    const delta = totals(state).crystals-totals(before).crystals;
    message = Math.abs(delta)<0.0005 ? 'The amount of solid sugar stayed the same.' :
      grams(Math.abs(delta))+(delta>0?' more sugar is now solid.':' less sugar is solid now.');
    if (last.op==='sugar') message = 'Added '+grams(last.value)+' sugar. '+message;
  }
  $('change').textContent = message;
  $('temperature').replaceChildren(...catalog.sugar.temperatures_c.filter(t=>t!==a.temperature_c)
    .map(t=>new Option(t+' °C',t)));
  $('temperature').value = a.temperature_c < 50 ? '50' : '10';
  heatLabel();
  $('count').textContent = n+' / 24 steps';
  $('undo').disabled = n===0;
  $('redo').disabled = n>=sequence.length;
  $('steps').replaceChildren(...[null,...sequence].map((step,i)=>{
    const item=text('li');
    const action = button(i ? i+' · '+description(step) : 'Start',()=>jump(i));
    action.setAttribute('aria-pressed',i===n);
    item.append(action);
    return item;
  }));
  $('branches').replaceChildren();
  if (branches.length) {
    $('branches').append(text('p','Earlier paths · last six in this tab. Save a file to keep one.'));
    for (const r of branches) {
      const steps = r.data.spec.steps;
      $('branches').append(button((steps.length ? description(steps.at(-1)) : 'Start')+' · '+
        grams(totals(current(r)).crystals)+' solid · '+digest(r).slice(0,6),()=>restore(r)));
    }
  }
  const total = totals(state);
  $('balance').textContent = 'Across both portions: '+grams(total.water)+' water and '+grams(total.sugar)+' sugar.';
  $('record').textContent = JSON.stringify(mixture.data,null,2);
  compare();
}
function heatLabel() {
  $('heat').textContent = Number($('temperature').value)>current(mixture).active.temperature_c?'Warm up':'Cool down';
}
function setMixture(record, full, keepOld) {
  if (keepOld) remember(mixture);
  mixture = record;
  sequence = full || record.data.spec.steps;
  paint();
}
function jump(n) {
  if (!mixture || n===mixture.data.spec.steps.length) return;
  work('Checking this step…',async()=>{
    const target = {...mixture.data.spec,steps:sequence.slice(0,n)};
    const at = await request('sugar-run',target);
    if (n<sequence.length && mixture.data.spec.steps.length===sequence.length) remember(mixture);
    setMixture(at,sequence,false);
  });
}
function restore(record) {
  work('Replaying the earlier path…',async()=>{
    const checked = await request('sugar-replay',record.raw);
    if (digest(checked)!==digest(record)) throw Error('This path no longer matches your earlier record.');
    setMixture(checked,null,true);
  });
}
function step(next) {
  if (!mixture) return;
  const spec = mixture.data.spec;
  if (spec.steps.length===24) return notify('This experiment has 24 steps. Choose an earlier one or start again.',true);
  work('Checking the new mixture…',async()=>{
    const result = await request('sugar-run',{...spec,steps:[...spec.steps,next]});
    setMixture(result,null,false);
  });
}
function number(id,lo,hi) {
  const raw = $(id).value;
  if (!/^[0-9]+$/.test(raw) || Number(raw)<lo || Number(raw)>hi) {
    throw Error('Enter a whole number of grams from '+lo+' to '+hi+'.');
  }
  return Number(raw);
}
$('restart').onclick = () => work('Setting up a new glass…',async()=>{
  const next = await request('sugar-run',{...initial,water_g:number('start-water',0,500),sugar_g:number('start-sugar',0,500)});
  setMixture(next,null,true);
  $('new').open=false;
});
$('temperature').onchange = heatLabel;
$('heat').onclick = ()=>step({op:'temperature',value:Number($('temperature').value)});
for (const op of ['sugar','water']) $(op).onclick = ()=>{
  try { step({op,value:number('grams',1,100)}); } catch(e) {notify(e.message,true);}
};
for (const keep of ['liquid','crystals']) $(keep).onclick = ()=>step({op:'separate',keep});
$('swap').onclick = ()=>step({op:'swap'});
$('join').onclick = ()=>step({op:'recombine'});
$('undo').onclick = ()=>jump(mixture.data.spec.steps.length-1);
$('redo').onclick = ()=>jump(mixture.data.spec.steps.length+1);
$('pin').onclick = ()=>{comparison=mixture;compare();};

// Chemistry is computed in the worker. The page selects already checked edges.
let plan;
function choose(key) { search(cards.get(key).name); }
function chip(id) { return button(cards.get(id).name,()=>choose(id)); }
function selected() { return lookup.data.result.matches[0]; }
function stock(report) {
  return Object.entries(report).map(([id,n])=>n+' × '+cards.get(id).name).join(' + ') || 'None';
}
function edges() {
  const key = selected();
  const result = lookup.data.result;
  const input = result.paths.filter(p=>p.inputs.includes(key));
  const output = result.paths.filter(p=>p.outputs.includes(key));
  const available = direction==='into' ? output : input;
  for (const [id,n,label] of [['from',input.length,'What can it lead to?'],['into',output.length,'What leads to it?']]) {
    $(id).setAttribute('aria-pressed',direction===id);
    $(id).textContent = label+' ('+n+')';
  }
  const box=$('equations');
  box.replaceChildren();
  if (!available.length) box.append(text('p','No checked links in this direction. The collection is small. This does not mean the reaction is impossible.'));
  else box.append(text('p',direction==='into'?'Choose an ingredient to trace it back another step.':'Choose a product to keep going.'));
  for (const edge of available) {
    const card = text('section',undefined,'path'), equation=text('div',undefined,'equation');
    card.append(text('h3',edge.label),equation);
    for (const [side,ids] of [['into',edge.inputs],['from',edge.outputs]]) {
      if (side==='from') equation.append(text('span','→','arrow'));
      ids.forEach((id,i)=>{
        if (i) equation.append(text('span','+'));
        if (id===key) equation.append(text('span',cards.get(id).name,'current'));
        else if (side===direction) {
          const action=button(cards.get(id).name,()=>extend(edge.id,id));
          action.dataset.follow=id;
          equation.append(action);
        } else equation.append(text('span',cards.get(id).name));
      });
    }
    const summary = text('details');
    summary.append(text('summary','Where did the atoms go?'),text('p',
      'Every one of the '+edge.proof.atom_map.length+' mapped atoms has a partner on the other side. The map is one possible assignment.'),
      text('pre',JSON.stringify(edge.proof,null,2)));
    card.append(summary);
    box.append(card);
  }
}
function chooseDirection(value) {
  if (direction!==value) {
    direction=value;
    edges();
    showPlan();
  }
}
$('into').onclick=()=>chooseDirection('into');
$('from').onclick=()=>chooseDirection('from');
function showPlan() {
  const el=$('joint');
  el.hidden=!plan;
  if (!plan) return;
  const spec=plan.data.spec;
  // Clicks can connect partners that share no atoms. Only the checked
  // events have chemical arrows, in forward order even on a backward walk.
  const steps=text('ol',undefined,'chain');
  const side=ids=>ids.map(id=>cards.get(id).name).join(' + ');
  for (const edge of plan.data.result.paths) {
    steps.append(text('li',side(edge.inputs)+' → '+side(edge.outputs)));
  }
  el.replaceChildren(text('h2','My path'),
    text('p','Each line shows one whole step. The names you clicked can be part of the same step without sharing any atoms.','small'),
    steps,
    text('p','Including every partner, this sequence needs at least these starting copies:'),
    text('strong',stock(plan.data.result.required)),text('p','At the end the count is:'),
    text('strong',stock(plan.data.result.final)));
  const buttons=text('div',undefined,'chips');
  buttons.append(button('Back one link',back),button('Start here instead',()=>choose(selected())));
  el.append(buttons,text('p','This is a count of molecules in a formal drawing. It gives no rates, yields or instructions.','small'));
  if (spec.direction!==direction) el.append(text('p','Choosing the other direction starts a new path from here.'));
}
function showLookup(record, selectedPlan=null, preferred=null) {
  lookup=record;
  plan=selectedPlan;
  const {result,spec}=record.data;
  const matches=result.matches, known=matches.length===1;
  $('identity').hidden=false;
  $('molecule-proof').hidden=false;
  $('query').value=spec.query;
  $('match').textContent=known?'In the collection':matches.length?'More than one match':'Outside the collection';
  $('material').textContent=known ? cards.get(selected()).name : matches.length ? 'Which one?' : 'No checked match';
  $('explain').textContent=result.message;
  $('choices').replaceChildren(...(known?[]:matches.map(chip)));
  $('mol-detail').textContent='';
  $('links').replaceChildren();
  const formula = result.composition;
  $('composition').hidden = !formula;
  $('composition').replaceChildren();
  if (formula) {
    if (!known) {
      $('material').textContent = formula.formula;
      $('match').textContent = 'Composition only';
    }
    for (const [symbol,n] of Object.entries(formula.atoms)) {
      const tile = text('div');
      tile.append(text('strong',n+' × '+symbol),text('div',formula.names[symbol]));
      $('composition').append(tile);
    }
    const mass = formula.molar_mass_g_mol;
    $('composition').append(text('p',mass===null?'No standard mass available for all elements.':
      'Approximate molar mass: '+mass+' g/mol, using standard atomic weights.'));
  }
  $('path-data').textContent=JSON.stringify(selectedPlan?.data || record.data,null,2);
  $('routes').hidden=!known || !result.paths.length;
  if (known) {
    const key=selected(), m=cards.get(key);
    $('mol-detail').textContent=m.formula+(m.smiles?' · SMILES '+m.smiles:'');
    if (key==='sucrose'||key==='water') {
      $('links').append(button('Try sugar and water',()=>changeTab('mix')));
    }
    if (key!=='water' && key!=='sucrose') {
      const why=text('details');
      why.append(text('summary','What if I heat or separate this?'),
        text('p','This collection has no model for warming or separating '+m.name+
          '. We would need to know what else is present and how the mixture behaves. You can try a different example with sugar and water.'),
        button('Open the sugar example',()=>changeTab('mix')));
      $('links').append(why);
    }
    if (key==='sodium_bicarbonate') $('choices').append(chip('bicarbonate'));
    const example={calcite:'calcite',acetic_acid:'acetate',sodium_bicarbonate:'exchange',bicarbonate:'exchange'}[key];
    if (example) {
      const link=text('a','Open a separate example in the full lab');
      link.href='/create#'+example;
      link.rel='noopener';
      link.target='_blank';
      const p=text('p');
      p.append(link);
      $('links').append(p);
    }
    trail=[...trail.filter(i=>i!==key),key].slice(-10);
    $('visits').replaceChildren(...trail.map(chip));
    $('trail').hidden=false;
    direction=preferred || (result.paths.some(p=>p.inputs.includes(key))?'from':'into');
    edges();
  }
  showPlan();
  switchMode('find');
}
async function ask(query) {
  return request('discover-run',{schema:'vitriol-discover/1',query});
}
function search(query) {
  work('Checking the local collection…',async()=>showLookup(await ask(query.trim())));
}
async function showCheckedPlan(record) {
  const s=record.data.spec;
  const tip=s.steps.at(-1).next;
  const hit=await ask(cards.get(tip).name);
  if (hit.data.result.matches.length!==1 || hit.data.result.matches[0]!==tip) throw Error('The next molecule does not match this path.');
  showLookup(hit,record,s.direction);
}
function extend(path,next) {
  const prior=plan?.data.spec;
  const source=prior?.direction===direction ? prior :
    {schema:'vitriol-discover-plan/1',start:selected(),direction,steps:[]};
  if (source.steps.length>=8) return notify('This path already has eight links. Start a new one here.',true);
  work('Checking the atom maps and the whole path…',async()=>{
    const updated=await request('plan-run',{...source,steps:[...source.steps,{path,next}]});
    await showCheckedPlan(updated);
    $('joint').scrollIntoView({block:'nearest'});
  });
}
function back() {
  const s=plan.data.spec;
  if (s.steps.length===1) return choose(s.start);
  work('Checking the shorter path…',async()=>{
    await showCheckedPlan(await request('plan-run',{...s,steps:s.steps.slice(0,-1)}));
  });
}
$('lookup').onsubmit=e=>{e.preventDefault();search($('query').value);};
$('random').onclick=()=>{
  const ids=[...cards.keys()].filter(id=>id!==lookup?.data.result.matches[0]);
  choose(ids[Math.floor(Math.random()*ids.length)]);
};
function changeTab(mode) {
  switchMode(mode);
  notify('');
  if (mode==='find') $('query').focus();
}
$('mix-tab').onclick=()=>changeTab('mix');
$('find-tab').onclick=()=>changeTab('find');
$('save').onclick=()=>{
  const record=view==='mix'?mixture:plan||lookup;
  if (!record) return;
  const a=text('a');
  a.href=URL.createObjectURL(new Blob([record.raw],{type:'application/json'}));
  a.download='smartchem-'+(view==='mix'?'glass':plan?'path':'lookup')+'-'+digest(record).slice(0,12)+'.json';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),2000);
};
$('open').onclick=()=>$('file').click();
$('file').onchange=()=>{
  const file=$('file').files[0];
  $('file').value='';
  if (!file) return;
  work('Replaying your saved file…',async()=>{
    if (!file.size || file.size>1048576) throw Error('Choose a Playground JSON file up to 1 MiB.');
    // The browser looks at the type only. The worker sees the original bytes,
    // including duplicate keys, and regenerates the complete receipt.
    const raw=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(await file.arrayBuffer());
    let schema;
    try { schema=JSON.parse(raw)?.spec?.schema; } catch { throw Error('That is not a valid JSON file.'); }
    if (schema===initial.schema) {
      const record=await request('sugar-replay',raw);
      setMixture(record,null,true);
      switchMode('mix');
    } else if (schema==='vitriol-discover/1') {
      showLookup(await request('discover-replay',raw));
    } else if (schema==='vitriol-discover-plan/1') {
      await showCheckedPlan(await request('plan-replay',raw));
    } else throw Error('Choose a file saved in Simple mode.');
    return 'Checked and reopened. Use the record pin to identify the original.';
  });
};
function start() {
  work('Getting the glasses ready…',async()=>{
    catalog=(await request('play-catalog')).data;
    cards=new Map(catalog.paths.materials.map(m=>[m.id,m]));
    $('names').replaceChildren(...[...cards.values()].map(m=>new Option(m.formula,m.name)));
    $('library').replaceChildren(...[...cards.keys()].map(chip));
    $('suggest').replaceChildren(...['water','sucrose','acetic_acid','fumarate','sodium_bicarbonate','calcite'].map(chip));
    $('source').textContent='Solubility table: '+catalog.sugar.source+'.';
    setMixture(await request('sugar-run',initial),null,false);
    if (location.hash==='#paths') switchMode('find');
  });
}
switchMode('mix');
start();
