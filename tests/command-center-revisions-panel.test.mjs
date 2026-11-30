// The dashboard's Revisions tab (revisions-panel.js, odd/tasks/paper-revision-cycle.md, S1-S4): the pure
// decisions behind it (status notes, version labels, the upload body each form sends, the base64 part of
// a data URL and the text shown for a refusal). Runs the shipped sources in node with a stub DOM.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const STATIC = new URL('../skills/_core/command_center/static/', import.meta.url);
const read = (name) => readFileSync(new URL(name, STATIC), 'utf8');

function load() {
  const window = {};
  const document = { addEventListener: () => {}, getElementById: () => null };
  const context = { window, document, FileReader: function FileReader() {}, fetch: () => Promise.reject(new Error('no network')) };
  for (const file of ['i18n/en.js', 'i18n/es.js', 'i18n.js', 'revisions-panel.js']) vm.runInNewContext(read(file), context);
  return window.RevisionsPanel;
}

const plain = (value) => JSON.parse(JSON.stringify(value));

test('each extraction status has a readable note, and an unknown one is shown as it came', () => {
  const { statusNote } = load();
  assert.equal(statusNote('ok'), 'text extracted');
  assert.match(statusNote('tool_missing'), /converter is not installed/);
  assert.equal(statusNote('weird'), 'weird');
});

test('versions are labelled v01, v02 ... so the first upload is never confused with a later one', () => {
  const { versionLabel } = load();
  assert.equal(versionLabel(1), 'v01');
  assert.equal(versionLabel(12), 'v12');
  assert.equal(versionLabel(undefined), 'v00');
});

test('a review upload carries its round, reviewer label, file name and base64 content', () => {
  const { uploadBody } = load();
  assert.deepEqual(plain(uploadBody('review', { round: 2, reviewer: 'Jurado A' }, 'informe.md', 'aGk=')), {
    round: 2, reviewer: 'Jurado A', filename: 'informe.md', content_base64: 'aGk=',
  });
});

test('a draft upload carries only the file name and its base64 content', () => {
  const { uploadBody } = load();
  assert.deepEqual(plain(uploadBody('draft', {}, 'tesis.tex', 'eA==')), { filename: 'tesis.tex', content_base64: 'eA==' });
});

test('the base64 part of a FileReader data URL drops the media prefix', () => {
  const { base64FromDataUrl } = load();
  assert.equal(base64FromDataUrl('data:text/markdown;base64,IyBSZXZpZXc='), 'IyBSZXZpZXc=');
  assert.equal(base64FromDataUrl('no-comma-here'), '');
});

test('a refusal shows the server message, then its code, then a generic line', () => {
  const { refusalText } = load();
  assert.equal(refusalText({ ok: false, code: 'UNSUPPORTED_FORMAT', message: 'draft.odt is not one of: .docx, .md' }), 'draft.odt is not one of: .docx, .md');
  assert.equal(refusalText({ ok: false, code: 'INVALID_ROUND' }), 'INVALID_ROUND');
  assert.equal(refusalText({ ok: false }), 'The upload was not stored.');
});

test('the analysis counts covered, new and unjudged observations across reviewers', () => {
  const { analysisSummary } = load();
  const analysis = {
    reviewers: [
      { observations: [{ status: 'covered' }, { status: 'new' }] },
      { observations: [{ status: 'no judge round' }, { status: 'new' }] },
    ],
  };
  assert.deepEqual(plain(analysisSummary(analysis)), { covered: 1, new: 2, unjudged: 1 });
  assert.deepEqual(plain(analysisSummary(null)), { covered: 0, new: 0, unjudged: 0 });
});

test('a plan item shows its id, status and source, with the judge rank when it has one', () => {
  const { planItemLabel } = load();
  assert.equal(planItemLabel({ id: 'p1', status: 'open', source: 'reviewer:r1', judge_rank: null }), 'p1 · open · reviewer:r1');
  assert.equal(planItemLabel({ id: 'p2', status: 'open', source: 'judge:3', judge_rank: 3 }), 'p2 · open · judge:3 · judge #3');
});
