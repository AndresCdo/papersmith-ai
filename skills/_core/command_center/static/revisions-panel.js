/* Revisions tab (odd/tasks/paper-revision-cycle.md): journal reviews per round (1 to 3), the analysis of
 * each review against the final judge's latest round, the iterable improvement plan, the iterations,
 * the submission and the base draft's evaluation.
 *
 * Endpoints: GET /api/revisions (rounds, draft); POST /api/revisions/review and /draft (base64 uploads);
 * GET /api/revisions/analysis?round=N; GET /api/revisions/plan; POST /api/revisions/plan with
 * {op: generate|add|edit|drop|approve, ...}; POST /api/revisions/submission; GET /api/revisions/draft-evaluation.
 * A refusal answers {ok: false, code, message}. Nothing is overwritten or removed. Every value is escaped.
 *
 * Public surface (window): refreshRevisionsPanel(), RevisionsPanel.{statusNote, versionLabel, uploadBody,
 * base64FromDataUrl, refusalText, analysisSummary, planItemLabel}.
 */
(function () {
  'use strict';

  const t = (key, vars) => (window.i18n ? window.i18n.t(key, vars) : key);
  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[c]);

  const REVIEW_ACCEPT = '.pdf,.md,.txt';
  const DRAFT_ACCEPT = '.pdf,.tex,.md,.docx';
  const STATUS_KEYS = {
    ok: 'revisions.status.ok',
    tool_missing: 'revisions.status.toolMissing',
    failed: 'revisions.status.failed',
    unsupported: 'revisions.status.unsupported',
    unreadable: 'revisions.status.unreadable',
  };

  let round = 1;            // the round the reviews form uploads to and the analysis reads
  let state = null;         // the last GET /api/revisions answer
  let cycle = { analysis: null, plan: null, iterations: [], evaluation: null, evaluationError: null };
  let notice = null;        // {tone: 'ok' | 'bad', text}
  let busy = false;

  /** The text the panel shows for a version's extraction status. */
  function statusNote(status) {
    return STATUS_KEYS[status] ? t(STATUS_KEYS[status]) : String(status ?? '');
  }

  /** A version number as v01, v02 ... */
  function versionLabel(number) {
    return 'v' + String(Number(number) || 0).padStart(2, '0');
  }

  /** The JSON body of an upload: a review carries its round and reviewer label, a draft only the file. */
  function uploadBody(kind, fields, filename, contentBase64) {
    if (kind === 'review') {
      return { round: fields.round, reviewer: fields.reviewer, filename, content_base64: contentBase64 };
    }
    return { filename, content_base64: contentBase64 };
  }

  /** The base64 part of a FileReader data URL (everything after the first comma). */
  function base64FromDataUrl(dataUrl) {
    const text = String(dataUrl ?? '');
    const comma = text.indexOf(',');
    return comma < 0 ? '' : text.slice(comma + 1);
  }

  /** What the panel says about a refused upload. */
  function refusalText(result) {
    return (result && (result.message || result.code)) || t('revisions.refused');
  }

  /** Counts of an analysis: observations covered by the judge, new to it, and unjudged (no judge round). */
  function analysisSummary(analysis) {
    const counts = { covered: 0, new: 0, unjudged: 0 };
    for (const reviewer of (analysis && analysis.reviewers) || []) {
      for (const observation of reviewer.observations || []) {
        if (observation.status === 'covered') counts.covered += 1;
        else if (observation.status === 'new') counts.new += 1;
        else counts.unjudged += 1;
      }
    }
    return counts;
  }

  /** One plan item's line: its id, status and where it comes from. */
  function planItemLabel(item) {
    const judge = item.judge_rank ? ` · judge #${item.judge_rank}` : '';
    return `${item.id} · ${item.status} · ${item.source}${judge}`;
  }

  function readFileBase64(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(base64FromDataUrl(reader.result));
      reader.onerror = () => reject(reader.error || new Error('the file could not be read'));
      reader.readAsDataURL(file);
    });
  }

  async function post(url, body) {
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(body),
    });
    const data = await response.json().catch(() => ({ ok: false, message: `HTTP ${response.status}` }));
    return response.ok ? data : { ...data, ok: false };
  }

  async function getJson(url) {
    const response = await fetch(url, { cache: 'no-store', headers: { Accept: 'application/json' } });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.message || `HTTP ${response.status}`);
    return data;
  }

  function versionRows(versions) {
    return (versions || []).map((version) => `
      <li class="revision-version">
        <strong>${esc(versionLabel(version.version))}</strong>
        <span>${esc(version.filename || t('revisions.unnamed'))}</span>
        <span class="panel__meta">${esc(version.uploaded_at || '')}</span>
        <span class="badge badge--info">${esc(statusNote(version.text_status))}</span>
        ${version.excerpt ? `<details><summary>${esc(t('revisions.excerpt'))}</summary><pre>${esc(version.excerpt)}</pre></details>` : ''}
      </li>`).join('');
  }

  function roundBody(current) {
    if (!current || current.reviewers.length === 0) {
      return `<p class="panel__empty">${esc(t('revisions.noReviews', { round }))}</p>`;
    }
    return current.reviewers.map((reviewer) => `
      <article class="revision-reviewer">
        <header><strong>${esc(reviewer.label)}</strong>
          <span class="panel__meta">${esc(t('revisions.versions', { count: reviewer.versions.length }))}</span></header>
        <ul>${versionRows(reviewer.versions)}</ul>
      </article>`).join('');
  }

  function analysisBody() {
    const analysis = cycle.analysis;
    if (!analysis) return '';
    const summary = analysisSummary(analysis);
    const reviewers = (analysis.reviewers || []).map((reviewer) => `
      <article class="revision-reviewer">
        <header><strong>${esc(reviewer.label)}</strong></header>
        ${reviewer.observations.length ? `<ul>${reviewer.observations.map((o) => `
          <li><span class="badge ${o.status === 'new' ? 'badge--warn' : o.status === 'covered' ? 'badge--ok' : 'badge--info'}">${esc(o.status)}</span>
            ${esc(o.text)}${o.judge_rank ? ` <span class="panel__meta">${esc(t('revisions.judgeRank', { rank: o.judge_rank, status: o.judge_status || '' }))}</span>` : ''}</li>`).join('')}</ul>`
          : `<p class="panel__empty">${esc(t('revisions.noObservations'))}</p>`}
      </article>`).join('');
    return `
      <p class="panel__meta">${esc(t('revisions.analysisBasis', { judge: analysis.judge_round ?? '—' }))}</p>
      <p>${esc(t('revisions.analysisSummary', summary))}</p>
      ${reviewers || `<p class="panel__empty">${esc(t('revisions.noReviews', { round }))}</p>`}`;
  }

  function planBody() {
    const plan = cycle.plan;
    if (!plan) return `<p class="panel__empty">${esc(t('revisions.noPlan'))}</p>`;
    const open = plan.items.filter((item) => item.status === 'open').length;
    const items = plan.items.map((item) => `
      <li>${esc(planItemLabel(item))}: ${esc(item.text)}
        ${item.status === 'open' && plan.status === 'draft'
          ? ` <button type="button" class="button" data-revisions-op="drop" data-item-id="${esc(item.id)}">${esc(t('revisions.drop'))}</button>` : ''}
      </li>`).join('');
    const editable = plan.status === 'draft';
    return `
      <p>${esc(t('revisions.planStatus', { status: plan.status, round: plan.round, open }))}</p>
      <ol>${items}</ol>
      ${editable ? `
      <form class="revisions__form" data-revisions-form="plan-add" aria-label="${esc(t('revisions.addItem'))}">
        <label>${esc(t('revisions.itemText'))}<input type="text" name="text" required></label>
        <button type="submit" class="button">${esc(t('revisions.addItemButton'))}</button>
      </form>
      <button type="button" class="button" data-revisions-op="approve" ${open ? '' : 'disabled'}>${esc(t('revisions.approve'))}</button>`
      : `<p class="panel__meta">${esc(t('revisions.approvedNote'))}</p>`}`;
  }

  function iterationsBody() {
    if (!cycle.iterations.length) return `<p class="panel__empty">${esc(t('revisions.noIterations'))}</p>`;
    return `<ul>${cycle.iterations.map((item) => `
      <li><strong>${esc(item.label === 'submission' ? t('revisions.submissionLabel') : `v${String(item.iteration).padStart(2, '0')}`)}</strong>
        <span class="panel__meta">${esc(item.created_at || '')}</span>
        <span>${esc(t('revisions.fileCount', { count: Object.keys(item.files || {}).length }))}</span>
        ${item.journal ? `<span>${esc(item.journal)}</span>` : ''}</li>`).join('')}</ul>`;
  }

  function judgmentBody(judgment) {
    const j = judgment || { status: 'none', problems: [] };
    const applied = j.status === 'applied' && j.scores;
    const buttons = `<p><button type="button" class="button" data-revisions-op="draft-packet" ${busy ? 'disabled' : ''}>${esc(t('revisions.judgePacket'))}</button>
      <button type="button" class="button" data-revisions-op="draft-plan" ${busy || !applied ? 'disabled' : ''}>${esc(t('revisions.judgePlan'))}</button></p>`;
    if (applied) {
      const judges = j.scores.judges;
      return `<p>${esc(t('revisions.judgeScores', { style: judges.style.score, aiUse: judges.ai_use.score, approval: judges.approval.score }))}</p>
      <p>${esc(t('revisions.judgeVerdict', { verdict: j.scores.final.verdict, reason: j.scores.final.reason }))}</p>${buttons}`;
    }
    const keys = { invalid: 'revisions.judgeInvalid', stale: 'revisions.judgeStale', unavailable: 'revisions.judgeUnavailable' };
    const note = `<p class="panel__meta">${esc(t(keys[j.status] || 'revisions.judgeNone'))}</p>`;
    const problems = (j.problems || []).length ? `<ul>${j.problems.map((item) => `<li>${esc(item)}</li>`).join('')}</ul>` : '';
    return `${note}${problems}${buttons}`;
  }

  function reconstructionBody(recon) {
    const r = recon || { status: 'none', problems: [] };
    if (r.status !== 'applied' || !r.artifacts) {
      const keys = { invalid: 'revisions.reconInvalid', stale: 'revisions.reconStale' };
      const problems = (r.problems || []).length ? `<ul>${r.problems.map((item) => `<li>${esc(item)}</li>`).join('')}</ul>` : '';
      return `<p class="panel__meta">${esc(t(keys[r.status] || 'revisions.reconNone'))}</p>${problems}`;
    }
    const tree = r.artifacts.problem_tree;
    const unclear = r.artifacts.unclear.map((item) => `<li>${esc(item.area)}: ${esc(item.reason)}</li>`).join('');
    return `<p>${esc(t('revisions.reconCounts', { central: t(tree.central_problem ? 'revisions.reconStated' : 'revisions.reconMissing'), causes: tree.causes.length, pillars: tree.pillars.length, hypotheses: tree.hypotheses.length }))}</p>
      ${unclear ? `<p>${esc(t('revisions.reconUnclear'))}</p><ul>${unclear}</ul>` : ''}`;
  }

  function evaluationBody() {
    if (cycle.evaluationError) return `<p class="panel__empty">${esc(cycle.evaluationError)}</p>`;
    const ev = cycle.evaluation;
    if (!ev) return '';
    return `
      <p>${esc(t('revisions.evalWords', { words: ev.words, format: ev.format || '' }))}</p>
      <p>${esc(t('revisions.evalFound', { sections: ev.sections_found.join(', ') || '—' }))}</p>
      <p>${esc(t('revisions.evalMissing', { sections: ev.sections_missing.join(', ') || '—' }))}</p>
      <p>${esc(t('revisions.evalType', { type: ev.paper_type.suggested || '—', confidence: ev.paper_type.confidence || '—' }))}</p>
      <p class="panel__meta">${esc(t('revisions.evalPending', { items: ev.pending.join(', ') }))}</p>
      ${judgmentBody(ev.judgment)}
      ${reconstructionBody(ev.reconstruction)}`;
  }

  function render() {
    const host = document.getElementById('revisionsPanel');
    if (!host) return;
    const current = state ? state.rounds.find((item) => item.round === round) : null;
    const draft = state ? state.draft : { versions: [], latest: null };
    const noticeHtml = notice
      ? `<p class="banner banner--${notice.tone === 'ok' ? 'ok' : 'bad'}" role="status">${esc(notice.text)}</p>` : '';
    const dis = busy ? 'disabled' : '';
    host.innerHTML = `
      ${noticeHtml}
      <div class="revisions__head">
        <button type="button" class="button" data-revisions-refresh="1" ${dis}>${esc(t('revisions.refresh'))}</button>
      </div>
      <h3>${esc(t('revisions.reviewsTitle'))}</h3>
      <div class="revisions__rounds" role="tablist" aria-label="${esc(t('revisions.roundLabel'))}">
        ${[1, 2, 3].map((number) => `
          <button type="button" role="tab" class="tab-nav__btn ${number === round ? 'active' : ''}"
                  aria-selected="${number === round}" data-revisions-round="${number}">
            ${esc(t('revisions.round', { round: number }))}
          </button>`).join('')}
      </div>
      <div class="revisions__body">${state ? roundBody(current) : `<p class="panel__empty">${esc(t('revisions.loading'))}</p>`}</div>
      <form class="revisions__form" data-revisions-form="review" aria-label="${esc(t('revisions.uploadReviewAria', { round }))}">
        <label>${esc(t('revisions.reviewerLabel'))}
          <input type="text" name="reviewer" required placeholder="${esc(t('revisions.reviewerPlaceholder'))}"></label>
        <label>${esc(t('revisions.reviewFile', { formats: REVIEW_ACCEPT }))}
          <input type="file" name="file" accept="${REVIEW_ACCEPT}" required></label>
        <button type="submit" class="button" ${dis}>${esc(t('revisions.uploadReview', { round }))}</button>
      </form>

      <h3>${esc(t('revisions.analysisTitle'))}</h3>
      <p><button type="button" class="button" data-revisions-op="analyze" ${dis}>${esc(t('revisions.analyze', { round }))}</button>
         <button type="button" class="button" data-revisions-op="generate" ${dis}>${esc(t('revisions.generate', { round }))}</button></p>
      ${analysisBody()}

      <h3>${esc(t('revisions.planTitle'))}</h3>
      ${planBody()}

      <h3>${esc(t('revisions.iterationsTitle'))}</h3>
      ${iterationsBody()}
      <form class="revisions__form" data-revisions-form="submission" aria-label="${esc(t('revisions.submissionAria'))}">
        <label>${esc(t('revisions.journal'))}<input type="text" name="journal"></label>
        <label>${esc(t('revisions.note'))}<input type="text" name="note"></label>
        <button type="submit" class="button" ${dis}>${esc(t('revisions.recordSubmission'))}</button>
      </form>

      <h3>${esc(t('revisions.draftTitle'))}</h3>
      <p class="panel__meta">${esc(t('revisions.draftHint'))}</p>
      ${draft.versions.length ? `<ul>${versionRows(draft.versions)}</ul>` : `<p class="panel__empty">${esc(t('revisions.noDraft'))}</p>`}
      <form class="revisions__form" data-revisions-form="draft" aria-label="${esc(t('revisions.uploadDraftAria'))}">
        <label>${esc(t('revisions.draftFile', { formats: DRAFT_ACCEPT }))}
          <input type="file" name="file" accept="${DRAFT_ACCEPT}" required></label>
        <button type="submit" class="button" ${dis}>${esc(t('revisions.uploadDraft'))}</button>
      </form>
      ${evaluationBody()}`;
  }

  async function loadCycle() {
    try {
      const plan = await getJson('/api/revisions/plan');
      cycle.plan = plan.plan;
      cycle.iterations = plan.iterations || [];
    } catch (err) {
      notice = { tone: 'bad', text: t('revisions.loadFailed', { error: err.message || String(err) }) };
    }
    try {
      cycle.evaluation = await getJson('/api/revisions/draft-evaluation');
      cycle.evaluationError = null;
    } catch (err) {
      cycle.evaluation = null;
      cycle.evaluationError = err.message ? t('revisions.evalUnavailable', { reason: err.message }) : null;
    }
  }

  async function refreshRevisionsPanel() {
    try {
      state = await getJson('/api/revisions');
      notice = null;
    } catch (err) {
      notice = { tone: 'bad', text: t('revisions.loadFailed', { error: err.message || String(err) }) };
    }
    await loadCycle();
    render();
  }

  function fail(result) {
    notice = { tone: 'bad', text: refusalText(result) };
    render();
  }

  async function runPlanOp(op, extra) {
    busy = true;
    render();
    const result = await post('/api/revisions/plan', { op, round, ...extra });
    busy = false;
    if (!result.ok) return fail(result);
    notice = { tone: 'ok', text: t('revisions.opDone', { op }) };
    if (op === 'analyze') cycle.analysis = result.result;
    if (op === 'approve') notice = { tone: 'ok', text: t('revisions.approvedText', { iteration: result.result.iteration }) };
    await refreshRevisionsPanel();
  }

  async function runDraftJudgment(op) {
    busy = true;
    render();
    const result = await post('/api/revisions/draft-judgment', { op });
    busy = false;
    if (!result.ok) return fail(result);
    notice = { tone: 'ok', text: t('revisions.judgeDone', { op }) };
    await refreshRevisionsPanel();
  }

  async function analyzeRound() {
    busy = true;
    render();
    try {
      cycle.analysis = await getJson(`/api/revisions/analysis?round=${round}`);
      notice = { tone: 'ok', text: t('revisions.analyzed', { round }) };
    } catch (err) {
      notice = { tone: 'bad', text: err.message || String(err) };
    }
    busy = false;
    render();
  }

  async function submitForm(form) {
    const kind = form.dataset.revisionsForm;
    if (kind === 'plan-add') {
      const text = String(form.querySelector('input[name="text"]').value || '').trim();
      if (text) await runPlanOp('add', { text });
      return;
    }
    if (kind === 'submission') {
      busy = true;
      render();
      const result = await post('/api/revisions/submission', {
        journal: String(form.querySelector('input[name="journal"]').value || ''),
        note: String(form.querySelector('input[name="note"]').value || ''),
      });
      busy = false;
      if (!result.ok) return fail(result);
      notice = { tone: 'ok', text: t('revisions.submissionDone') };
      await refreshRevisionsPanel();
      return;
    }
    const input = form.querySelector('input[type="file"]');
    const file = input && input.files ? input.files[0] : null;
    if (!file) return;
    busy = true;
    render();
    let result;
    try {
      const contentBase64 = await readFileBase64(file);
      const fields = kind === 'review'
        ? { round, reviewer: String(form.querySelector('input[name="reviewer"]').value || '').trim() }
        : {};
      result = await post(kind === 'review' ? '/api/revisions/review' : '/api/revisions/draft',
        uploadBody(kind, fields, file.name, contentBase64));
    } catch (err) {
      result = { ok: false, message: err.message || String(err) };
    }
    busy = false;
    if (result.ok) {
      notice = { tone: 'ok', text: kind === 'review' ? t('revisions.stored', { round }) : t('revisions.draftStored') };
      form.reset();
      await refreshRevisionsPanel();
    } else {
      fail(result);
    }
  }

  document.addEventListener('click', (event) => {
    const target = event.target;
    const roundButton = target && target.closest && target.closest('[data-revisions-round]');
    if (roundButton) {
      round = Number(roundButton.dataset.revisionsRound);
      cycle.analysis = null; // an analysis belongs to the round it was made for
      render();
      return;
    }
    const refresh = target && target.closest && target.closest('[data-revisions-refresh]');
    if (refresh) {
      void refreshRevisionsPanel();
      return;
    }
    const op = target && target.closest && target.closest('[data-revisions-op]');
    if (!op || busy) return;
    const name = op.dataset.revisionsOp;
    if (name === 'analyze') void analyzeRound();
    else if (name === 'generate') void runPlanOp('generate', {});
    else if (name === 'approve') void runPlanOp('approve', { label: 'iteration' });
    else if (name === 'drop') void runPlanOp('drop', { id: op.dataset.itemId });
    else if (name === 'draft-packet') void runDraftJudgment('packet');
    else if (name === 'draft-plan') void runDraftJudgment('plan');
  });

  document.addEventListener('submit', (event) => {
    const form = event.target && event.target.closest && event.target.closest('[data-revisions-form]');
    if (!form) return;
    event.preventDefault();
    if (!busy) void submitForm(form);
  });

  window.refreshRevisionsPanel = refreshRevisionsPanel;
  window.RevisionsPanel = {
    statusNote, versionLabel, uploadBody, base64FromDataUrl, refusalText, analysisSummary, planItemLabel,
  };
})();
