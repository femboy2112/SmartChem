"use strict";

// The server owns all scientific results. Keep its exact bytes across storage,
// downloads and replay. A parsed object is only a view (JSON numbers can change).
const $ = id => document.getElementById(id);
const all = selector => Array.from(document.querySelectorAll(selector));
const make = (name, text, className) => {
  const e = document.createElement(name);
  if (text != null) e.textContent = text;
  if (className) e.className = className;
  return e;
};
const svg = (name, attrs, text) => {
  const e = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(attrs)) e.setAttribute(key, value);
  if (text != null) e.textContent = text;
  return e;
};
const icons = {
  lab: "M8 3h8m-6 0v7L4 20q0 1 1 1h14q1 0 1-1l-6-10V3M8 15h8",
  network: "M9 2h6v6H9zM2 16h6v6H2zm14 0h6v6h-6zM12 8v4m-7 4v-4h14v4",
  import: "M12 16V3m-5 5 5-5 5 5M4 15v5h16v-5",
  export: "M12 3v13m-5-5 5 5 5-5M4 15v5h16v-5",
  book: "M5 3h15v18H5q-2 0-2-2V5q0-2 2-2zm-2 15q0-2 2-2h15M8 3v13",
  fork: "M5 20V5m-3 3 3-3 3 3M5 17q0-4 7-4t7-5V4m-3 3 3-3 3 3",
  replay: "M3 5v6h6M3 11a9 9 0 1 1 2 7m7-11v5l3 2",
  reset: "M3 5v6h6M3 11a9 9 0 1 1 2 7",
  save: "M5 3h14v18l-7-4-7 4z",
  plot: "M3 3v18h18M6 15l4-5 4 3 6-8",
  layers: "M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5",
  balance: "M12 4v17m-5 0h10M3 6h18M6 6l-4 9q4 4 8 0zM18 6l-4 9q4 4 8 0z",
  page: "M5 2h10l4 4v16H5zM9 9h6m-6 4h6m-6 4h4",
  settings: "M3 6h5m4 0h9M3 18h9m4 0h5M8 3v6h4V3zm4 12v6h4v-6z",
  stop: "M5 5h14v14H5z",
  play: "M6 3v18l15-9z",
};
for (const button of all("[data-icon]")) {
  const icon = svg("svg", {viewBox: "0 0 24 24", "aria-hidden": true});
  icon.append(svg("path", {
    d: icons[button.dataset.icon], fill: "none", stroke: "currentColor",
    "stroke-width": 1.8, "stroke-linejoin": "round", "stroke-linecap": "round",
  }));
  button.prepend(icon);
}

function row(...children) {
  const node = make("div", null, "row");
  node.append(...children);
  return node;
}
function table(head, rows) {
  const wrapper = make("div", null, "scroll");
  const element = make("table");
  const header = element.createTHead().insertRow();
  for (const label of head) header.append(make("th", label));
  const body = element.createTBody();
  for (const values of rows) {
    const tr = body.insertRow();
    for (const value of values) tr.insertCell().textContent = value ?? "—";
  }
  wrapper.append(element);
  return wrapper;
}
function details(title, value) {
  const panel = make("details");
  panel.append(make("summary", title), make("pre", JSON.stringify(value, null, 2)));
  return panel;
}
function fmt(value, digits = 5) {
  if (!Number.isFinite(value)) return "—";
  return String(Number(value.toPrecision(digits)));
}
function message(id, text) {
  $(id).textContent = text;
  $(id).hidden = !text;
}
const isCalcite = spec => spec.world === "calcite_closed_dissolution";
const short = digest => digest.slice(0, 12);
const digest = record => record.verification.record_sha256;
const label = record => record.spec.model + " · " + short(digest(record));
const presets = [];
let draft, current, rawRecord, baseline, request, dirty = false;

function setBusy(busy) {
  $("inputs").disabled = busy || !draft;
  $("run").disabled = busy || !draft;
  $("run").hidden = busy;
  $("cancel").hidden = !busy;
  for (const e of all("#tools button:not(#jump)")) e.disabled = busy || !current;
  for (const id of ["open", "notebook", "clear", "compiler"]) $(id).disabled = busy;
}
function updateStatus(status) {
  const note = dirty && current ? "Draft changed. Plots and record tools still refer to " + label(current) + "." : "";
  message("notice", [status, note].filter(Boolean).join(" "));
}
async function fetchText(path, data, signal) {
  const options = data === undefined ? {} : {
    method: "POST", headers: {"Content-Type": "application/json", "X-Vitriol": "1"},
    body: data, signal,
  };
  const response = await fetch("/api/" + path, options);
  const text = await response.text();
  if (!response.ok) throw new Error(JSON.parse(text).error || "Request refused");
  return text;
}
async function execute(raw, compare = false, pin = null) {
  if (request) return;
  message("failure", "");
  request = new AbortController();
  setBusy(true);
  updateStatus(raw == null ? "Running local simulation and resolution check…" : "Replaying record against local sources…");
  try {
    const bytes = await fetchText(raw == null ? "run" : "replay", raw ?? JSON.stringify(draft), request.signal);
    const record = JSON.parse(bytes);
    if (pin !== null && digest(record) !== pin) throw new Error("Saved record identifier mismatch.");
    if (compare) {
      if (record.spec.world !== current.spec.world) throw new Error("Compare records from the same system.");
      baseline = record;
    } else {
      current = record;
      rawRecord = bytes;
      if (raw != null) baseline = null;
      edit(record.spec);
      dirty = false;
    }
    workspace(false);
    renderResults();
    updateStatus(raw == null ? "" : "Replay matched " + label(record) + ".");
    if (matchMedia("(max-width: 800px)").matches && window.scrollY > $("observations").offsetTop) {
      $("observations").scrollIntoView();
    }
  } catch (error) {
    if (request.signal.aborted) {
      updateStatus("Canceled. No new record was loaded.");
    } else {
      updateStatus("");
      message("failure", "No new result. " + error.message);
    }
  } finally {
    request = null;
    setBusy(false);
  }
}

// Editable copies never mutate the current experiment or its baseline.
function presetFor(spec) {
  return presets.find(p => p.spec.world === spec.world && p.spec.schedule[0].name === spec.schedule[0].name)
    || presets.find(p => p.spec.world === spec.world);
}
function edit(spec) {
  draft = structuredClone(spec);
  const fixed = isCalcite(draft);
  const preset = presetFor(draft);
  $("preset").value = preset.title;
  if (!current || spec === current.spec) $("title").textContent = preset.title;
  $("description").textContent = preset.description;
  const models = fixed ? [["nominal", "Nominal"], ["phreeqc_effective", "PHREEQC effective"]]
    : [["ideal", "Ideal"], ["davies", "Davies"]];
  $("model").replaceChildren(...models.map(([key, text]) => new Option(text, key)));
  $("model").value = draft.model;
  $("scheme").value = draft.scheme;
  $("vessels").replaceChildren(row(make("h3", "Vessels"), make("span", draft.temperature_K + " K")));
  const vessels = make("div", null, "fields");
  $("vessels").append(vessels);
  for (const name of fixed ? ["cell"] : ["A", "B", "gas"]) {
    const volume = draft.volumes_L[name];
    if (fixed) {
      vessels.append(make("p", "Closed cell · " + volume + " L"));
    } else {
      const title = name === "gas" ? "Headspace" : "Vessel " + name;
      vessels.append(numberField(title + " (L)", volume, 0.5, 2, n => { draft.volumes_L[name] = n; }));
    }
    const contents = draft.initial.filter(i => i.compartment === name);
    for (const item of contents) {
      if (item.species === "Na+" || (fixed && item.phase !== "solid")) continue;
      const pair = item.species === "HCO3-" && contents.find(i => i.species === "Na+");
      const title = pair ? "B · Na⁺, HCO₃⁻ each" : item.species;
      vessels.append(numberField(title + " (mol)", item.amount_mol, fixed ? 0.001 : 0, 0.05, n => {
        item.amount_mol = n;
        if (pair) pair.amount_mol = n;
      }));
    }
  }
  editSchedule();
}
function editSchedule() {
  const fixed = isCalcite(draft);
  const schedule = $("schedule");
  schedule.replaceChildren(row(make("h3", "Boundary schedule"), make("span", "≤ 64 steps")));
  function changeStageCount(add) {
    if (add) {
      if (!$("editor").reportValidity()) return;
      let n = draft.schedule.length + 1;
      while (draft.schedule.some(p => p.name === "Stage " + n)) n++;
      draft.schedule.push({...draft.schedule.at(-1), name: "Stage " + n});
    } else draft.schedule.pop();
    editSchedule();
    dirty = true;
    updateStatus("");
  }
  for (const phase of draft.schedule) {
    const fields = make("div", null, "fields");
    fields.append(
      numberField("Duration (s)", phase.duration_s, 0.1, fixed ? 6000 : 60, n => { phase.duration_s = n; }),
      numberField("Steps", phase.n_steps, 1, 64, n => { phase.n_steps = n; }, "1"),
    );
    if (!fixed) {
      fields.append(
        selectField("Exchange", phase.transport_mode, ["closed", "membrane", "bulk"], v => { phase.transport_mode = v; }),
        selectField("Gas boundary", phase.vented ? "vented" : "sealed", ["sealed", "vented"], v => { phase.vented = v === "vented"; }),
      );
    }
    if (draft.schedule.length > 1) $("schedule").append(make("h4", phase.name));
    schedule.append(fields);
  }
  const controls = make("div", null, "actions");
  for (const [condition, title, add] of [[draft.schedule.length < 3, "Add stage", true],
                                         [draft.schedule.length > 1, "Remove last", false]]) {
    if (!condition) continue;
    const button = make("button", title, "link");
    button.type = "button";
    button.onclick = () => changeStageCount(add);
    controls.append(button);
  }
  schedule.append(controls);
}
function numberField(title, value, min, max, change, step = "any") {
  const wrapper = make("label", title);
  const field = make("input");
  Object.assign(field, {type: "number", value, min, max, required: true, step});
  field.oninput = () => {
    const n = field.valueAsNumber;
    const underflow = n === 0 && /[1-9]/.test(field.value.split(/[eE]/)[0]);
    field.setCustomValidity(underflow ? "Amount too small to represent. Enter zero explicitly or increase the amount." : "");
    if (!underflow) change(n);
  };
  wrapper.append(field);
  return wrapper;
}
function selectField(title, value, choices, change) {
  const wrapper = make("label", title);
  const field = make("select");
  for (const key of choices) field.add(new Option(key, key));
  field.value = value;
  field.onchange = () => change(field.value);
  wrapper.append(field);
  return wrapper;
}
function loadPreset() {
  const next = presets.find(p => p.title === $("preset").value);
  edit(next.spec);
  dirty = true;
  updateStatus("");
}
$("jump").onclick = () => $("preset").focus();
$("editor").oninput = () => { dirty = true; updateStatus(""); };
$("editor").onsubmit = event => { event.preventDefault(); execute(); };
$("cancel").onclick = () => request?.abort();
$("reset").onclick = $("preset").onchange = loadPreset;
$("model").onchange = e => { draft.model = e.target.value; };
$("scheme").onchange = e => { draft.scheme = e.target.value; };
$("replay").onclick = () => execute(rawRecord);
$("fork").onclick = () => {
  baseline = current;
  edit(current.spec);
  dirty = false;
  updateStatus("Fork ready. Edit the setup and run to compare with " + label(current) + ".");
  renderResults();
  $("model").focus();
};
$("clear").onclick = () => { baseline = null; updateStatus(""); renderResults(); };
$("export").onclick = () => {
  const link = make("a");
  link.href = URL.createObjectURL(new Blob([rawRecord], {type: "application/json"}));
  link.download = "smartchem-" + short(digest(current)) + ".json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};
$("open").onclick = () => $("import").click();
$("import").onchange = async event => {
  const file = event.target.files[0];
  event.target.value = "";
  if (!file) return;
  try {
    if (file.size > 1024 * 1024) throw new Error("File exceeds 1 MiB.");
    await execute(file);
  } catch (e) { message("failure", e.message); }
};

// Saved records are untrusted inputs. Neither metadata nor simulated observations
// from storage are used as evidence before replay.
const prefix = "vitriol/1/";
$("save").onclick = () => {
  try {
    localStorage.setItem(prefix + digest(current), rawRecord);
    updateStatus("Saved " + label(current) + " in this browser’s notebook.");
  } catch { message("failure", "Browser storage unavailable or full. Export a portable copy."); }
};
function library() {
  const saved = $("saved");
  saved.replaceChildren();
  try {
    for (const key of Object.keys(localStorage).filter(k => k.startsWith(prefix))) {
      const bytes = localStorage.getItem(key);
      const article = make("article");
      const controls = make("div", null, "actions");
      for (const name of ["Open", "Compare", "Remove"]) {
        const button = make("button", name);
        button.disabled = name === "Compare" && !current;
        button.onclick = () => {
          if (name === "Remove") {
            if (confirm("Remove this local copy?")) { localStorage.removeItem(key); library(); }
          } else {
            $("library").close();
            execute(bytes, name === "Compare", key.slice(prefix.length));
          }
        };
        controls.append(button);
      }
      let title;
      try {
        const spec = JSON.parse(bytes).spec;
        title = presetFor(spec).title + " · " + spec.model;
      } catch { title = "Unreadable record"; }
      article.append(make("h3", title), make("p", short(key.slice(prefix.length)) + " · Awaiting replay"), controls);
      saved.append(article);
    }
    if (!saved.childElementCount) saved.append(make("p", "No saved records. Run an experiment, then choose Save."));
  } catch { saved.replaceChildren(make("p", "Browser storage unavailable.")); }
}
$("notebook").onclick = () => { library(); $("library").showModal(); };

// Sampled observations only. No interpolated values, fitted curves or clipping.
const palette = ["#00877c", "#6a54d5", "#db6824", "#2875bf", "#b73369", "#63771b"];
const metrics = {
  concentrations_mol_L: "Concentration (mol/L)",
  amounts_mol: "Amount (mol)",
  pH_activity: "pH (activity)",
  ionic_strength_M: "Ionic strength (mol/L)",
};
let traces = [];
function values(frame) {
  const field = $("metric").value;
  if (field in frame) return frame[field];
  return Object.fromEntries(Object.entries(frame.derived)
    .filter(([, result]) => Number.isFinite(result[field]))
    .map(([key, result]) => [key, result[field]]));
}
function selectTraces() {
  const keys = Object.keys(values(current.result.frames.at(-1)));
  const defaults = isCalcite(current.spec)
    ? ["cell/Ca+2", "cell/HCO3-", "cell/CO3-2"]
    : ["A/HAc", "B/Ac-", "A/CO2(aq)"];
  traces = defaults.filter(k => keys.includes(k));
  if (!traces.length) traces = keys.slice(0, 3);
  draw();
}
$("metric").onchange = selectTraces;
$("series").onclick = () => {
  $("choices").replaceChildren();
  for (const key of Object.keys(values(current.result.frames.at(-1)))) {
    const wrapper = make("label", key);
    const input = make("input");
    input.type = "checkbox";
    input.checked = traces.includes(key);
    input.onchange = () => {
      const next = input.checked ? [...traces, key] : traces.filter(k => k !== key);
      if (next.length && next.length <= palette.length) {
        traces = next;
        draw();
      } else input.checked = !input.checked;
    };
    wrapper.prepend(input);
    $("choices").append(wrapper);
  }
  $("picker").showModal();
};

function draw() {
  const container = $("plot");
  const width = container.clientWidth, height = container.clientHeight;
  if (!width || !current || !traces.length) return;
  const frames = current.result.frames;
  const reference = baseline && baseline.spec.world === current.spec.world ? baseline.result.frames : [];
  const plot = svg("svg", {width, height, role: "img", "aria-label": $("metric").selectedOptions[0].text + " over time in seconds"});
  const points = [...frames, ...reference].flatMap(f => traces.map(t => values(f)[t])).filter(Number.isFinite);
  const min = Math.min(0, ...points), max = Math.max(0, ...points);
  const span = max - min || 1;
  const lastTime = Math.max(frames.at(-1).time_s, reference.at(-1)?.time_s || 0);
  const x = time => 68 + time / lastTime * (width - 88);
  const y = n => height - 34 - (n - min) / span * (height - 50);
  const line = (x1, y1, x2, y2, stroke = "#dfe7ed") => svg("line", {x1, y1, x2, y2, stroke});
  const tick = (x, y, text, anchor) => svg("text", {x, y, "text-anchor": anchor}, text);
  for (let i = 0; i <= 5; i++) {
    const value = min + i * span / 5;
    plot.append(line(x(0), y(value), x(lastTime), y(value)), tick(59, y(value) + 4, fmt(value, 3), "end"));
  }
  const ticks = width < 500 ? 3 : 5;
  for (let i = 0; i <= ticks; i++) {
    const time = i * lastTime / ticks;
    plot.append(tick(x(time), height - 9, fmt(time, 3) + " s", "middle"));
  }
  for (const [series, isRef] of [[reference, true], [frames, false]]) {
    traces.forEach((trace, i) => {
      let path = "", previous;
      const markers = svg("g", {fill: "white", stroke: palette[i], "stroke-width": 1.4});
      for (const frame of series) {
        const n = values(frame)[trace];
        if (!Number.isFinite(n)) { previous = null; continue; }
        const command = previous?.phase_index === frame.phase_index ? "L" : "M";
        path += command + x(frame.time_s) + " " + y(n);
        markers.append(svg("circle", {cx: x(frame.time_s), cy: y(n), r: 2}));
        previous = frame;
      }
      if (!path) return;
      plot.append(svg("path", {
        d: path, fill: "none", stroke: palette[i], "stroke-width": isRef ? 1.8 : 2.5,
        "stroke-dasharray": isRef ? "5 4" : "none", opacity: isRef ? 0.76 : 1,
      }));
      if (!isRef) plot.append(markers);
    });
  }
  const cursor = svg("g", {});
  plot.append(cursor);
  function readFrame() {
    const frame = frames[$("frame").valueAsNumber];
    const base = reference.find(f => f.time_s === frame.time_s && f.phase === frame.phase);
    const selectedX = x(frame.time_s);
    $("index").textContent = (frame.index + 1) + "/" + frames.length;
    $("time").textContent = fmt(frame.time_s, 6) + " s";
    $("sample-note").textContent = frame.phase + " · Points are samples. Lines connect them within each stage. " +
      (reference.length ? "Dashed traces show the baseline. Readouts compare identical times and stage names only." : "");
    $("legend").replaceChildren();
    cursor.replaceChildren(line(selectedX, 7, selectedX, height - 31, "#7c94a7"));
    traces.forEach((trace, i) => {
      const value = values(frame)[trace];
      if (Number.isFinite(value)) cursor.append(svg("circle", {cx: selectedX, cy: y(value), r: 4, fill: palette[i], stroke: "white"}));
      const item = make("div");
      const title = make("h4", trace.replace("/", " · "));
      const dot = svg("svg", {width: 10, height: 10, "aria-hidden": true});
      dot.append(svg("circle", {cx: 5, cy: 5, r: 5, fill: palette[i]}));
      title.prepend(dot);
      item.append(title, make("output", fmt(value)));
      if (reference.length) item.append(make("small", "Baseline " + (base ? fmt(values(base)[trace]) : "—")));
      $("legend").append(item);
    });
  }
  function scrub(event) {
    const px = event.clientX - plot.getBoundingClientRect().left;
    let index = 0;
    for (let i = 1; i < frames.length; i++) {
      if (Math.abs(x(frames[i].time_s) - px) < Math.abs(x(frames[index].time_s) - px)) index = i;
    }
    $("frame").value = index;
    readFrame();
  }
  plot.onpointerdown = scrub;
  plot.onpointermove = event => { if (event.buttons === 1) scrub(event); };
  $("frame").oninput = readFrame;
  readFrame();
  container.replaceChildren(plot);
}
new ResizeObserver(draw).observe($("plot"));
for (const tab of all("[data-tab]")) tab.onclick = () => {
  for (const item of all("[data-tab]")) {
    item.setAttribute("aria-pressed", String(item === tab));
    $(item.dataset.tab).hidden = item !== tab;
  }
  draw();
};

function renderPhases(result) {
  const panel = $("phases");
  const sample = make("select");
  sample.setAttribute("aria-label", "Inventory sample");
  result.frames.forEach((frame, i) => sample.add(new Option(frame.phase + " · " + fmt(frame.time_s, 6) + " s", i)));
  sample.value = result.frames.length - 1;
  const inventory = make("div");
  sample.onchange = () => {
    const frame = result.frames[sample.value];
    inventory.replaceChildren(table(["Vessel / species", "Phase", "Amount (mol)", "Aqueous (mol/L)"],
      Object.entries(frame.amounts_mol).map(([key, n]) => [key, result.phases[key], fmt(n, 8), fmt(frame.concentrations_mol_L[key], 8)])),
      details("Derived observations", frame.derived));
  };
  sample.onchange();
  panel.replaceChildren(make("h2", "Sampled inventory"), sample, inventory,
    make("p", "Samples retain signed solver values. End-of-stage adjustments are recorded separately."),
    details("Numerical adjustments · " + result.stitch_events.length, result.stitch_events),
    details("Final inventory after adjustments (mol)", result.stitched_final));
}
function renderBalance(result) {
  const panel = $("balance");
  panel.replaceChildren(make("h2", "Conservation by stage"),
    details("Structural accounting · " + result.structural_conservation.law, result.structural_conservation));
  for (const r of result.receipts) {
    panel.append(make("h3", r.phase), make("p", r.execution_identity_basis + " · Minimum inventory " + fmt(r.min_inventory) + " mol"),
      make("p", "Positivity · " + r.positivity_verdict, r.min_inventory < 0 ? "caution" : "good"));
    if (Object.keys(r.negative_minima).length) {
      panel.append(table(["Vessel / species", "Signed negative minimum (mol)"], Object.entries(r.negative_minima)));
    }
    panel.append(table(["Component", "Max residual", "Tolerance", "Numerical verdict"],
        Object.entries(r.component_resolution).map(([key, v]) =>
          [key, fmt(r.component_max_residual[key]), fmt(r.component_tolerance[key]), v])),
      make("p", "Signed totals in mol. Charge uses mol of elementary charge."),
      table(["Component", "Raw change", "External flux"],
        Object.keys(r.raw_material_change).map(key =>
          [key, fmt(r.raw_material_change[key]), fmt(r.external_flux[key])])));
    const water = r.implicit_water;
    if (water) {
      panel.append(make("h3", "Implicit water · inferred"),
        make("p", "H, O and charge changes start after the initial equilibrium projection in each stage. The legacy reservoir field already includes external flux. Charge balance is approximate."),
        table(["Element", "Start projection (mol)", "Change minus flux (mol)"],
          ["H", "O"].map(key =>
            [key, fmt(water.start_projection_mol[key]), fmt(water.inferred_after_start_mol[key])])),
        make("p", water.basis + " No independent water flux measurement.", "caution"));
    }
    panel.append(make("p", r.charge_balance_claim), details("Stage receipt", r));
  }
}
function renderEvidence(record) {
  const {result, verification} = record;
  const panel = $("evidence");
  panel.replaceChildren(make("h2", "Verification receipt"),
    make("p", result.api_version + " · " + result.admitted_tier),
    make("code", "Record SHA-256 · " + digest(record)),
    details("Verification and source pins", verification),
    details("Experiment specification", record.spec),
    details("Compiler material bindings", result.materials),
    details("Claim scope and limitations", result.validation_ladder),
    details("Model, run and observation identities", result.identities),
    make("h3", "Parameters and sources"));
  for (const p of result.provenance) {
    const entry = make("details");
    entry.append(make("summary", p.name + " · " + p.value + " " + p.unit + " · " + p.tier), make("p", p.source));
    panel.append(entry);
  }
  const raw = make("details");
  raw.append(make("summary", "Complete experiment record"), make("pre", rawRecord));
  panel.append(raw);
}
function renderResults() {
  const {result, verification, spec} = current;
  $("results").hidden = false;
  $("comparison").hidden = !baseline;
  if (baseline) {
    const shared = baseline.spec.world === spec.world;
    $("compared").textContent = shared
      ? "Current " + label(current) + " vs baseline " + label(baseline) + " · dashed"
      : "Different systems. Select a record from the same system to compare.";
  }
  $("record-id").textContent = label(current);
  $("frame").max = result.frames.length - 1;
  $("frame").value = $("frame").max;
  const previousMetric = $("metric").value;
  $("metric").replaceChildren();
  for (const [key, name] of Object.entries(metrics)) {
    if (key in result.frames[0] || result.frames.some(f => Object.values(f.derived).some(d => key in d))) {
      $("metric").add(new Option(name, key));
    }
  }
  if (Array.from($("metric").options).some(o => o.value === previousMetric)) $("metric").value = previousMetric;
  selectTraces();
  renderPhases(result);
  renderBalance(result);
  renderEvidence(current);
  const diags = $("diagnostics");
  diags.replaceChildren();
  function diagnostic(title, value, note, className) {
    const item = make("div");
    item.append(make("h4", title), make("strong", value, className), make("small", note));
    diags.append(item);
  }
  const balanced = result.receipts.every(r => r.material_balance_closed &&
    Object.values(r.component_resolution).every(v => v === "VERIFIED_WITHIN_RESOLUTION"));
  diagnostic("Material balance", balanced ? "Within resolution" : "Inspect verdicts",
    "Declared components only", balanced ? "good" : "caution");
  diagnostic("State error estimate", fmt(verification.state_error_estimate_mol, 4) + " mol",
    "Doubled-step difference");
  diagnostic("Parameter uncertainty", verification.uncertainty, "Assumed kinetic rates", "caution");
  diagnostic("Empirical validation", verification.empirical, "Model output only", "caution");
  const minimum = Math.min(...result.receipts.map(r => r.min_inventory));
  if (minimum < 0) {
    diags.append(make("p", "Signed minimum " + fmt(minimum) +
      " mol. See Conservation for positivity limits and Phases for numerical adjustments.", "caution"));
  }
}

function workspace(formal) {
  if (formal) message("failure", "");
  $("formal").hidden = !formal;
  $("lab").hidden = formal;
  $("compiler").setAttribute("aria-pressed", String(formal));
  $("workbench").setAttribute("aria-pressed", String(!formal));
}
function renderSearch(sets) {
  function choose() {
    const item = sets.find(s => s.water === ($("stock").value === "yes")
      && s.search.work_limit === Number($("budget").value));
    const {search, routes} = item;
    const menu = $("route");
    menu.replaceChildren(...routes.map((r, i) => new Option(r.edges.map(e => e.label).join(" → "), i)));
    menu.value = String(routes.length - 1);
    $("search-status").textContent = search.status + " · " + search.work + " attempts · depth " + search.depth
      + (search.status === "INCOMPLETE" ? " · More routes may exist." : " · Within this registry only.");
    menu.onchange = () => renderGraph(routes[Number(menu.value)], search);
    menu.onchange();
  }
  $("stock").onchange = $("budget").onchange = choose;
  choose();
}
function renderGraph(graph, search) {
  const nodes = new Map(graph.nodes.map(n => [n.id, n]));
  const panel = $("graph"), inspector = $("graph-detail");
  $("graph-title").textContent = graph.title;
  $("scope").textContent = graph.scope;
  panel.replaceChildren(make("h2", "Mapped events"),
    make("p", "Select a molecule to inspect its identity or an arrow to trace its atoms."));
  function select(button, ...children) {
    for (const item of all("#graph button")) item.setAttribute("aria-pressed", String(item === button));
    inspector.replaceChildren(...children);
  }
  function side(ids) {
    const group = make("div");
    for (const id of ids) {
      const node = nodes.get(id);
      const button = make("button", node.label);
      button.append(make("code", node.smiles));
      button.onclick = () => select(button,
        make("h2", node.label), make("code", node.smiles),
        make("p", "Charge " + node.charge + " · Configuration " + node.configuration),
        make("h3", "Marked identity"), make("code", node.identity),
        make("h3", "Lost on legacy projection"), make("p", node.legacy.losses.join(", ") || "No listed losses"),
        details("Legacy projection receipt", node.legacy),
        details("Atom and bond declarations", node));
      group.append(button);
    }
    return group;
  }
  graph.edges.forEach((edge, index) => {
    const event = make("div", null, "event");
    const arrow = make("button", "→", "arrow");
    arrow.setAttribute("aria-label", "Atom map for " + edge.label);
    arrow.onclick = () => select(arrow, make("h2", edge.label),
      make("p", "Atom indices start at zero in the displayed molecule order."),
      table(["Input atom", "Output atom", "Charge change"], edge.atom_map.map((v, i) => [i, v, edge.charge_shifts[i]])),
      make("h3", "Bond edits"), table(["Atom", "Atom", "Order before", "Order after"], edge.bond_edits),
      make("h3", "Evidence digest"), make("code", edge.evidence));
    event.append(side(edge.inputs), arrow, side(edge.outputs));
    panel.append(make("h3", (index + 1) + ". " + edge.label), event);
  });
  panel.append(make("h3", "Round trip · " + (graph.round_trip ? "Exact" : "Unresolved")),
    table(["Identity", "Initial count", "Final count"], graph.nodes.map(n => [n.label, graph.initial[n.id] ?? 0, graph.final[n.id] ?? 0])),
    details("Minimum joint stock", graph.required),
    details("Bounded search receipt", search),
    details("Complete formal record", graph));
  panel.querySelector("button").click();
}
$("compiler").onclick = async () => {
  workspace(true);
  if ($("graph").querySelector("button")) return;
  $("graph").textContent = "Checking the marked history…";
  setBusy(true);
  try {
    renderSearch(JSON.parse(await fetchText("graph")));
  } catch {
    $("graph").textContent = "The marked demonstration is unavailable in this source tree.";
  } finally { setBusy(false); }
};
$("workbench").onclick = () => workspace(false);

async function start() {
  setBusy(true);
  try {
    presets.push(...JSON.parse(await fetchText("demos")));
    for (const demo of presets) $("preset").add(new Option(demo.title, demo.title));
    edit(presets[0].spec);
    await execute();
  } catch (error) {
    setBusy(false);
    message("notice", "");
    message("failure", "Cannot load the local experiments. " + error.message);
  }
}
start();
