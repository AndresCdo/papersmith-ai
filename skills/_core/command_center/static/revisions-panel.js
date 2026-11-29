/* Revisions tab (odd/tasks/paper-revision-cycle.md): the journal reviews per round (1 to 3) and the
 * base draft (paper, thesis or document).
 *
 * GET /api/revisions lists every round with its reviewers and their versions, and the draft's
 * versions. POST /api/revisions/review and POST /api/revisions/draft store an upload as a new
 * version from a JSON body with base64 content; a refusal answers {ok: false, code, message}.
 * Nothing is overwritten or removed. Every value is escaped before insertion.
 *
 * Public surface (window): refreshRevisionsPanel(), RevisionsPanel.{statusNote, versionLabel,
 * uploadBody, base64FromDataUrl, refusalText}.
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

  let round = 1;            // the round the reviews form uploads to
  let state = null;         // the last GET /api/revisions answer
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

  function render() {
    const host = document.getElementById('revisionsPanel');
    if (!host) return;
    const current = state ? state.rounds.find((item) => item.round === round) : null;
    const draft = state ? state.draft : { versions: [], latest: null };
    const noticeHtml = notice
      ? `<p class="banner banner--${notice.tone === 'ok' ? 'ok' : 'bad'}" role="status">${esc(notice.text)}</p>` : '';
    host.innerHTML = `
      ${noticeHtml}
      <div class="revisions__head">
        <button type="button" class="button" data-revisions-refresh="1" ${busy ? 'disabled' : ''}>${esc(t('revisions.refresh'))}</button>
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
        <button type="submit" class="button" ${busy ? 'disabled' : ''}>${esc(t('revisions.uploadReview', { round }))}</button>
      </form>
      <h3>${esc(t('revisions.draftTitle'))}</h3>
      <p class="panel__meta">${esc(t('revisions.draftHint'))}</p>
      ${draft.versions.length ? `<ul>${versionRows(draft.versions)}</ul>` : `<p class="panel__empty">${esc(t('revisions.noDraft'))}</p>`}
      <form class="revisions__form" data-revisions-form="draft" aria-label="${esc(t('revisions.uploadDraftAria'))}">
        <label>${esc(t('revisions.draftFile', { formats: DRAFT_ACCEPT }))}
          <input type="file" name="file" accept="${DRAFT_ACCEPT}" required></label>
        <button type="submit" class="button" ${busy ? 'disabled' : ''}>${esc(t('revisions.uploadDraft'))}</button>
      </form>`;
  }

  async function refreshRevisionsPanel() {
    try {
      const response = await fetch('/api/revisions', { cache: 'no-store' });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      state = await response.json();
      notice = null;
    } catch (err) {
      notice = { tone: 'bad', text: t('revisions.loadFailed', { error: err.message || String(err) }) };
    }
    render();
  }

  async function submitForm(form) {
    const kind = form.dataset.revisionsForm;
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
      notice = { tone: 'bad', text: refusalText(result) };
      render();
    }
  }

  document.addEventListener('click', (event) => {
    const roundButton = event.target && event.target.closest && event.target.closest('[data-revisions-round]');
    if (roundButton) {
      round = Number(roundButton.dataset.revisionsRound);
      render();
      return;
    }
    const refresh = event.target && event.target.closest && event.target.closest('[data-revisions-refresh]');
    if (refresh) void refreshRevisionsPanel();
  });

  document.addEventListener('submit', (event) => {
    const form = event.target && event.target.closest && event.target.closest('[data-revisions-form]');
    if (!form) return;
    event.preventDefault();
    if (!busy) void submitForm(form);
  });

  window.refreshRevisionsPanel = refreshRevisionsPanel;
  window.RevisionsPanel = { statusNote, versionLabel, uploadBody, base64FromDataUrl, refusalText };
})();
