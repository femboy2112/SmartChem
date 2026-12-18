'use strict';

// The field script owns draft, completed result, networking and cancellation.
// Keep a verified stage prefix separate from both editable and complete data.
(() => {
  const KEY = 'vitriol.tracer-pause.1';
  const SCHEMA = 'vitriol-field-progress/1';
  const hash = /^[0-9a-f]{64}$/;
  const ui = name => $('restart-' + name);
  $('canvas').append(ui('template').content.cloneNode(true));
  let paused, saved = false;

  function remember(raw) {
    try {
      if (raw) sessionStorage.setItem(KEY, raw);
      else sessionStorage.removeItem(KEY);
      saved = !!raw;
      return true;
    } catch {
      // If a write failed, the previous copy may still be present.
      return false;
    }
  }

  function controls() {
    const tracer = draft && isTracer(draft);
    ui('group').disabled = $('inputs').disabled;
    ui('start').hidden = !!paused;
    ui('help').hidden = !!paused;
    ui('start').disabled = !tracer || !!paused || saved;
    ui('help').textContent = tracer ?
      'Start with the current draft. Paused work stays separate from the last complete result.' :
      'Only synthetic tracer drafts support stage checkpoints.';
    ui('recover').hidden = !saved;
    ui('clear').hidden = !paused && !saved;
    ui('paused').hidden = !paused;
  }

  function report(text) {
    ui('info').textContent = text;
    controls();
    return text;
  }

  function keep(response, expected) {
    const {schema,status,completed,total,checkpoint,sha256} = response.data;
    if (schema !== SCHEMA || status !== 'PAUSED' || !hash.test(sha256)
        || !Number.isInteger(completed) || completed < 1 || completed >= total
        || total !== checkpoint?.spec?.stages?.length || !isTracer(checkpoint.spec)) {
      throw Error('Expected a verified, incomplete tracer checkpoint.');
    }
    if (expected && expected !== sha256) throw Error('Checkpoint pin mismatch. Prior state preserved.');
    const s = checkpoint.spec;
    paused = response;
    ui('state').textContent = 'Paused · '+completed+' of '+total+' stages complete';
    ui('progress').max = total;
    ui('progress').value = completed;
    ui('description').textContent = s.nx+' × '+s.ny+' cells · '+s.scheme+' · '+s.dt_s+' s step';
    ui('pin').textContent = sha256;
    ui('spec').textContent = JSON.stringify(s,null,2);
    ui('expected').value = '';
    return report(remember(response.raw) ?
      'Saved in this tab. Download the pause before closing the tab.' :
      'Tab storage failed. Download this pause now. Any older tab copy may be stale.');
  }

  async function advance(body) {
    const response = await request('advance',body);
    if (job.signal.aborted) return 'Cancelled. Prior state preserved.';
    const {schema,status,completed,total,record_json:raw} = response.data;
    if (schema !== SCHEMA) throw Error('Unexpected stage response.');
    if (status === 'CANCELLED') return report('Cancelled. Prior state preserved.');
    if (status === 'PAUSED') return keep(response);
    if (status !== 'COMPLETE' || completed !== total || typeof raw !== 'string') {
      throw Error('Expected a complete stage result.');
    }
    // Only the worker returns a complete canonical record. Imported checkpoint
    // files always take the separate, prefix-verifying path below.
    const next = {raw, data:JSON.parse(raw)};
    if (!isTracer(next.data.spec) || !hash.test(idOf(next))
        || (paused && next.data.verification.spec_sha256 !== paused.data.checkpoint.context.spec_sha256)) {
      throw Error('Returned result does not match the tracer request.');
    }
    const notice = accept(next);
    paused = null;
    const cleared = remember(null);
    return report('All '+total+' stages complete. '+(notice || 'Draft preserved.')+
      (cleared ? '' : ' Could not clear the old tab copy.'));
  }

  ui('start').onclick = () => {
    if (paused || saved || !draft || !isTracer(draft)) return;
    if (!valid(all('#inputs input[type=number]:not(#nx):not(#ny)'))) return;
    const body = JSON.stringify({spec:draft, stages:1, checkpoint:null});
    work('Computing stage 1…',() => advance(body));
  };
  ui('load').onclick = () => {
    if (!paused) return;
    setDraft(paused.data.checkpoint.spec);
    show(true);
    message('Loaded the paused inputs. Resume to advance one stage.');
  };
  function sameInputs(a,b) {
    if (Object.is(a,b)) return true;
    if (!a || !b || typeof a !== 'object' || typeof b !== 'object'
        || Array.isArray(a) !== Array.isArray(b)) return false;
    const keys = Object.keys(a);
    return keys.length === Object.keys(b).length &&
      keys.every(k => Object.hasOwn(b,k) && sameInputs(a[k],b[k]));
  }
  ui('resume').onclick = () => {
    if (!paused) return;
    if (!sameInputs(draft,paused.data.checkpoint.spec)) {
      return message('Draft differs from this checkpoint. Load paused inputs before resuming.',true);
    }
    if (!valid(all('#inputs input[type=number]:not(#nx):not(#ny)'))) return;
    // Preserve the canonical prefix, including Python float spellings.
    const body = JSON.stringify({resume:paused.raw, pin:paused.data.sha256});
    work('Advancing the paused tracer experiment…',() => advance(body));
  };
  ui('download').onclick = () => {
    if (!paused) return;
    const link = elem('a');
    link.download = 'tracer-pause-'+paused.data.sha256.slice(0,12)+'.json';
    link.href = URL.createObjectURL(new Blob([paused.raw],{type:'application/json'}));
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href),2000);
  };
  ui('clear').onclick = () => {
    paused = null;
    ui('expected').value = '';
    message(report(remember(null) ? 'Pause discarded. Draft and result preserved.' :
      'Tab copy could not be removed. Check browser storage.'));
  };

  function verify(file) {
    work('Recomputing the saved tracer stages…',async () => {
      const expected = ui('expected').value.trim().toLowerCase();
      if (expected && !hash.test(expected)) throw Error('Expected a 64-digit hexadecimal SHA-256.');
      const body = file || sessionStorage.getItem(KEY);
      if (!body) throw Error('No saved pause found.');
      if (new Blob([body]).size > LIMIT) throw Error('Pause exceeds one MiB.');
      const checked = await request('verify',body);
      if (job.signal.aborted) return 'Cancelled. Prior state preserved.';
      return 'Prefix verified. '+keep(checked,expected);
    });
  }
  ui('import').onclick = () => ui('file').click();
  ui('file').onchange = () => {
    const file = ui('file').files[0];
    ui('file').value = '';
    if (file) verify(file);
  };
  ui('recover').onclick = () => verify();
  try { saved = sessionStorage.getItem(KEY) !== null; } catch { /* downloads still work */ }
  if (saved) {
    $('restart').open = true;
    report('A tab copy is available. Verify it before resuming.');
  }
  // Mirror the composer's disabled state during every worker job.
  const observer = new MutationObserver(controls);
  observer.observe($('inputs'),{attributes:true,attributeFilter:['disabled']});
  observer.observe($('domain'),{childList:true});
  controls();
})();
