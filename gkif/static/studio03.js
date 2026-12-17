'use strict';

// All source and model text enters the DOM through textContent. No remote assets.
const $ = id => document.getElementById(id);
const make = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined && text !== null) node.textContent = String(text);
  if (cls) node.className = cls;
  return node;
};
const text = (id, value) => { $(id).textContent = value === undefined || value === null ? '—' : String(value); };
const fmt = value => Number(value || 0).toLocaleString();
const short = (value, n = 12) => String(value || '').slice(0, n);
const json = value => JSON.stringify(value, null, 2);
const label = value => String(value || '').replaceAll('_', ' ');
const activeStatuses = new Set(['queued', 'running', 'starting', 'cancelling', 'cancel_requested']);
const isActive = job => activeStatuses.has(String(job?.status || '').toLowerCase());
const jobID = job => job?.job_id || job?.id || '';
const isRatified = schema => ['accepted', 'ratified', 'released'].includes(schema?.status);
const safeArray = value => Array.isArray(value) ? value : [];
const errorText = value => typeof value === 'string' ? value : value?.message || (value ? json(value) : '');
const state = {
  view: 'overview', status: null, schemas: [], candidates: [], candidateTotal: 0,
  candidateOffset: 0, selectedSchema: null, selectedCandidate: null,
  schemasSignature: '', queueSignature: '', polling: false, model: null,
  jobs: [], selectedJob: '', runs: [], selectedRun: null, lastEvidence: null,
  schemaParent: null, schemaSnapshot: null, manualSnapshot: null, publishSnapshot: null,
  graph: {layer: 'domain', scope: 'all', data: {nodes: [], edges: []}, nodes: [], edges: [],
    points: new Map(), selected: '', filter: '', zoom: 1, panX: 0, panY: 0,
    ticks: 0, autoFit: true, epoch: 0, signature: '', lastFetch: 0},
};
const views = {
  overview: ['CAPTURE → PROPOSE → REVIEW', 'Learning workspace', 'Build a reviewable model from your Markdown. Automatic proposals never carry authority.'],
  schemas: ['DEFINITIONS BEFORE AUTHORITY', 'Schema review', 'Ratify the exact vocabulary, scope and route contracts. Extraction cannot silently extend it.'],
  assertions: ['SOURCE MEANING · IDENTITY · SCOPE', 'Assertion review', 'Inspect the full evidence and keep every qualification. Review declares source fidelity, not operational truth.'],
  graph: ['DOMAIN / EVIDENCE / INVESTIGATION', 'Graph explorer', 'Watch structure appear. A connected graph does not establish correctness or completeness.'],
  investigations: ['PINNED RELEASES · REPRODUCIBLE PATHS', 'Investigations', 'Execute declared contracts over published reviewed statements. Missing obligations stay visible.'],
  search: ['LEXICAL RETRIEVAL · EXACT CAPTURE', 'Search evidence', 'Find captured Markdown passages with line ranges and hashes. Retrieval remains navigation.'],
};

let token = new URLSearchParams(location.hash.slice(1)).get('token') || '';
try {
  token = token || sessionStorage.getItem('gkif03-token') || '';
  if (token) sessionStorage.setItem('gkif03-token', token);
  history.replaceState(null, '', location.pathname);
} catch (_) { /* Private browsing can disable session storage. */ }
function reviewerLabel() {
  try { return sessionStorage.getItem('gkif03-reviewer-label') || ''; } catch (_) { return ''; }
}
function rememberReviewer(value) {
  try { sessionStorage.setItem('gkif03-reviewer-label', value); } catch (_) { /* Optional convenience. */ }
}

async function api(path, params = {}, method = 'GET', body = null) {
  const query = method === 'GET' && Object.keys(params).length ? '?' + new URLSearchParams(params) : '';
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 45000);
  try {
    const headers = {'X-GKIF-Token': token};
    if (method !== 'GET') headers['Content-Type'] = 'application/json';
    const response = await fetch(path + query, {
      method, headers, body: method === 'GET' ? null : json(body || {}),
      cache: 'no-store', credentials: 'same-origin', signal: controller.signal,
    });
    const result = await response.json();
    if (!response.ok) throw new Error(errorText(result.error) || 'HTTP ' + response.status);
    return result;
  } catch (error) {
    if (error.name === 'AbortError') throw new Error('The local request timed out. Check the server; no decision was assumed to succeed.');
    throw error;
  } finally { clearTimeout(timer); }
}
const post = (path, body = {}) => api(path, {}, 'POST', body);
let messageTimer = null;
function notify(message, type = 'error', persistent = false) {
  const target = $('message');
  target.textContent = message;
  target.className = 'message ' + type;
  target.hidden = false;
  const dialog = document.querySelector('dialog[open]');
  if (dialog) {
    let feedback = dialog.querySelector('.dialog-feedback');
    if (!feedback) {
      feedback = make('p', null, 'dialog-feedback');
      feedback.setAttribute('role', 'status'); dialog.append(feedback);
    }
    feedback.className = 'dialog-feedback ' + (type === 'success' ? 'inline-success' : 'inline-error');
    feedback.textContent = message;
  }
  clearTimeout(messageTimer);
  if (!persistent) messageTimer = setTimeout(() => { target.hidden = true; }, type === 'error' ? 16000 : 8000);
}
function report(error) { notify(error.message || String(error)); }
function openDialog(id) {
  const dialog = $(id);
  for (const feedback of dialog.querySelectorAll('.dialog-feedback')) feedback.remove();
  dialog.showModal();
}
async function buttonTask(button, action) {
  const disabled = button.disabled;
  button.disabled = true;
  try { return await action(); } catch (error) { report(error); return null; }
  finally { if (button.isConnected) button.disabled = disabled; }
}
function badge(value, type) {
  return make('span', label(value), 'pill ' + (type || String(value || '').toLowerCase()));
}
function section(parent, title) {
  const node = make('section', null, 'detail-section');
  node.append(make('h3', title)); parent.append(node); return node;
}
function details(parent, title, payload) {
  const node = make('details', null, 'technical');
  node.append(make('summary', title), make('pre', json(payload))); parent.append(node); return node;
}
function table(parent, headers, rows) {
  const element = make('table', null, 'definition-table');
  const head = make('thead'), tr = make('tr');
  for (const header of headers) tr.append(make('th', header));
  head.append(tr); element.append(head);
  const body = make('tbody');
  for (const row of rows) {
    const r = make('tr'); for (const cell of row) r.append(make('td', cell)); body.append(r);
  }
  element.append(body); parent.append(element); return element;
}
function actionButton(labelText, action, cls = 'subtle') {
  const button = make('button', labelText, cls);
  button.type = 'button'; button.onclick = action; return button;
}
function empty(parent, title, explanation) {
  const node = make('div', null, 'empty-state');
  node.append(make('h2', title), make('p', explanation)); parent.replaceChildren(node);
}
function field(parent, title, options = {}) {
  const id = 'field-' + Math.random().toString(36).slice(2);
  const caption = make('label', title); caption.htmlFor = id;
  const input = make(options.multiline ? 'textarea' : 'input');
  input.id = id; input.name = options.name || id;
  if (options.multiline) input.rows = options.rows || 3;
  else input.type = options.type || 'text';
  input.value = options.value || '';
  input.required = Boolean(options.required);
  input.maxLength = options.maxLength || 4000;
  input.autocomplete = 'off';
  if (options.placeholder) input.placeholder = options.placeholder;
  if (options.readOnly) input.readOnly = true;
  parent.append(caption, input);
  if (options.help) parent.append(make('p', options.help, 'field-help'));
  return input;
}
function checkbox(parent, caption) {
  const row = make('label', null, 'check-row');
  const input = make('input'); input.type = 'checkbox';
  row.append(input, make('span', caption)); parent.append(row); return input;
}

async function setView(view) {
  if (!views[view]) return;
  state.view = view;
  for (const [name] of Object.entries(views)) $('view-' + name).hidden = name !== view;
  for (const item of $('navigation').querySelectorAll('[data-view]')) {
    item.classList.toggle('active', item.dataset.view === view);
    if (item.dataset.view === view) item.setAttribute('aria-current', 'page');
    else item.removeAttribute('aria-current');
  }
  const [kicker, title, description] = views[view];
  text('view-kicker', kicker); text('view-title', title); text('view-description', description);
  try {
    if (view === 'schemas') { await loadSchemas(); if (state.selectedSchema) await selectSchema(state.selectedSchema); }
    if (view === 'assertions') { await loadCandidates(); if (state.selectedCandidate) await selectCandidate(state.selectedCandidate); }
    if (view === 'graph') { sizeGraph(); await loadGraph(true); }
    if (view === 'investigations') { await loadSchemas(); await loadRuns(); }
  } catch (error) { report(error); }
}
$('navigation').addEventListener('click', event => {
  const button = event.target.closest('[data-view]'); if (button) setView(button.dataset.view);
});
for (const button of document.querySelectorAll('[data-open-view]')) button.onclick = () => setView(button.dataset.openView);
for (const button of document.querySelectorAll('[data-close-dialog]')) button.onclick = () => $(button.dataset.closeDialog).close();

function renderStatus(status) {
  const counts = status.governance?.counts || {}, corpus = status.corpus || {};
  const snapshot = status.current?.snapshot || '';
  text('connection', 'Connected'); $('connection').className = 'pill reviewed';
  text('version', 'v' + (status.version || '0.3'));
  text('mount-name', status.mount?.path || 'No directory mounted');
  $('mount-name').title = status.mount?.path || '';
  text('snapshot-label', snapshot ? 'Snapshot ' + short(snapshot, 18) : 'No captured snapshot');
  text('footer-snapshot', snapshot ? 'Snapshot ' + short(snapshot) : 'No snapshot');
  text('trust-notice', status.trust_notice || status.governance?.notice || '');
  text('metric-docs', fmt(corpus.documents)); text('metric-passages', fmt(corpus.passages) + ' passages');
  text('metric-candidates', fmt(counts.candidates)); text('metric-accepted', fmt(counts.accepted));
  text('metric-stale', fmt(counts.stale) + ' stale · ' + fmt(counts.withdrawn) + ' withdrawn');
  text('metric-published', fmt(counts.published));
  const release = status.governance?.published_release;
  text('metric-release', release ? (status.governance.release_stale ? 'STALE · ' : status.governance.review_outdated ? 'REVIEW CHANGED · ' : 'Release ') + short(release) : 'No reviewed release');
  text('nav-schemas', fmt(counts.pending_schemas)); text('nav-pending', fmt(counts.pending));
  $('open-publish').disabled = !snapshot || status.index?.running;
  $('unmounted').hidden = Boolean(status.mount?.configured);
  const jobRunning = state.jobs.some(isActive);
  $('reindex').disabled = !status.mount?.configured || status.index?.running || jobRunning;
  const index = status.index || {};
  text('index-progress', index.error || (index.running ? 'Indexing · ' : '') + label(index.stage || 'idle') +
    (index.documents !== undefined ? ' · ' + fmt(index.documents) + ' documents' : ''));
  text('live-label', index.running || jobRunning ? 'Live progress · 2 s polling' : 'Local state · 2 s polling');
  if (corpus.error) notify(corpus.error, 'error', true);
  const recent = $('recent-work'); recent.replaceChildren();
  if (counts.pending_schemas) recent.append(actionButton(fmt(counts.pending_schemas) + ' schema proposals to review', () => setView('schemas')));
  if (counts.pending) recent.append(actionButton(fmt(counts.pending) + ' candidate assertions to review', () => setView('assertions')));
  if (counts.stale) recent.append(make('span', fmt(counts.stale) + ' candidates need source-change attention', 'pill amber'));
  if (!counts.candidates && snapshot) recent.append(make('p', 'No typed candidates yet. That is an honest coverage signal. Lexical evidence is available now.', 'small muted'));
  updateLearningControls();
  updateContractOptions();
}

async function refresh(force = false) {
  if (state.polling || !token) return;
  state.polling = true;
  try {
    const result = await api('/api/status');
    const previousSnapshot = state.status?.current?.snapshot;
    state.status = result;
    state.jobs = safeArray(result.jobs);
    renderStatus(result);
    renderJobs();
    const signature = json([result.current?.snapshot, result.governance?.counts, result.governance?.published_release]);
    if (force || signature !== state.schemasSignature) {
      state.schemasSignature = signature;
      await loadSchemas();
      if (state.view === 'assertions') await loadCandidates();
    }
    if (previousSnapshot && previousSnapshot !== result.current?.snapshot) {
      notify('A new source snapshot is active. Review pages keep their expected revisions; reload before deciding.', 'neutral');
    }
    const selected = state.jobs.find(job => jobID(job) === state.selectedJob);
    if (!state.selectedJob || (!selected && state.jobs.length)) {
      state.selectedJob = jobID(state.jobs.find(isActive) || state.jobs[0]);
    }
    if (state.selectedJob) await loadJob(state.selectedJob, false);
    if (state.view === 'graph' && (force || Date.now() - state.graph.lastFetch > 3500)) await loadGraph();
  } catch (error) {
    text('connection', 'Unavailable'); $('connection').className = 'pill amber';
    notify(error.message, 'error', true);
  } finally { state.polling = false; }
}

function updateLearningControls() {
  const running = state.jobs.some(isActive);
  const hasModel = Boolean($('model-select').value);
  $('start-learning').disabled = !state.status?.current?.snapshot || state.status?.index?.running || running || !hasModel;
  $('cancel-job').hidden = !state.jobs.some(job => jobID(job) === state.selectedJob && isActive(job));
  const extract = $('learning-mode').value === 'extract';
  $('extract-schema-field').hidden = !extract;
  $('discovery-budget-field').hidden = extract;
  $('extract-schema').required = extract;
  $('discovery-budget').required = !extract;
}

async function loadModel(refreshHealth = false) {
  try {
    const result = await api('/api/model', refreshHealth ? {refresh: '1'} : {});
    state.model = result;
    const select = $('model-select'), old = select.value;
    const models = safeArray(result.models);
    select.replaceChildren(new Option(models.length ? 'Select an installed model' : 'No installed local model', ''));
    for (const model of models) {
      const name = model.name || model.model;
      if (!name) continue;
      const option = new Option(name + (model.local === false ? ' · unavailable' : ''), name);
      option.disabled = model.local === false;
      option.title = model.reason || model.digest || '';
      select.append(option);
    }
    const available = models.filter(model => model.local !== false).map(model => model.name || model.model);
    select.value = available.includes(old) ? old : available.includes(result.default_model) ? result.default_model :
      available.length === 1 ? available[0] : '';
    const reachable = result.service_available === true || result.ok;
    text('model-health', result.ok && available.length ?
      available.length + ' local models available. Select a model; no download or remote fallback occurs.' : reachable ?
        (errorText(result.error) || 'Ollama is reachable, but no eligible local model is installed.') + ' Provision a local model separately, then refresh.' :
        (errorText(result.error) || 'Ollama is unavailable.') + ' Start the local service. Manual review and lexical search remain available.');
    text('sidebar-model', reachable ? 'Ollama reachable · ' + available.length + ' eligible local models' : 'Ollama unavailable · manual mode works');
    text('model-details', json(result)); updateLearningControls();
  } catch (error) {
    text('model-health', error.message); text('sidebar-model', 'Model check failed');
    $('model-select').replaceChildren(new Option('Local model unavailable', '')); updateLearningControls();
  }
}
$('refresh-model').onclick = () => buttonTask($('refresh-model'), () => loadModel(true));
$('model-select').onchange = updateLearningControls;
$('learning-mode').onchange = updateLearningControls;
$('reindex').onclick = () => buttonTask($('reindex'), async () => {
  await post('/api/reindex'); notify('Index build started for the fixed mount.', 'success'); await refresh(true);
});
$('learning-form').onsubmit = async event => {
  event.preventDefault();
  await buttonTask($('start-learning'), async () => {
    const mode = $('learning-mode').value;
    const output = await post('/api/learn', {
      model: $('model-select').value, mode,
      schema_id: mode === 'extract' ? $('extract-schema').value : null,
      max_passages: Number($('passage-budget').value),
      discovery_passages: Number($('discovery-budget').value || 24),
    });
    state.selectedJob = jobID(output);
    notify('Learning job started. Every result remains an unreviewed candidate.', 'success');
    await refresh(true);
  });
  updateLearningControls();
};

function renderJobs() {
  const list = $('job-list'); list.replaceChildren();
  if (!state.jobs.length) { list.append(make('p', 'No recorded jobs.', 'muted small')); return; }
  for (const job of state.jobs.slice(0, 15)) {
    const row = actionButton('', async () => {
      state.selectedJob = jobID(job); await loadJob(state.selectedJob, true); updateLearningControls();
    }, 'compact-row');
    const name = make('span', label(job.mode || 'learning') + ' · ' + short(jobID(job)), 'row-text');
    name.append(make('small', job.model || job.created_at || 'Recorded local job'));
    row.append(name, badge(job.status || 'recorded')); list.append(row);
  }
}
function numericFields(value, prefix = '', depth = 0) {
  const fields = [];
  if (!value || typeof value !== 'object' || depth > 2) return fields;
  for (const [key, val] of Object.entries(value)) {
    if (typeof val === 'number' && Number.isFinite(val)) fields.push([label(prefix + key), val]);
    else if (val && typeof val === 'object' && !Array.isArray(val)) fields.push(...numericFields(val, prefix + key + ' ', depth + 1));
  }
  return fields;
}
async function loadJob(id, showError = true) {
  if (!id) return;
  try {
    const job = await api('/api/job', {id});
    if (state.selectedJob !== id) return;
    text('job-title', label(job.phase || job.status || 'Recorded job'));
    text('job-description', (job.model || 'Local proposer') + ' · ' + label(job.mode || 'learning') + ' · ' + short(id));
    const progress = job.progress || {}, coverage = job.coverage || {};
    const statPairs = [
      ['indexed passages', coverage.total ?? progress.total ?? 0],
      ['selected passages', coverage.selected ?? progress.selected ?? 0],
      ['completed passages', coverage.completed ?? progress.completed ?? 0],
      ['failed requests', coverage.failed ?? progress.failed ?? 0],
      ['unprocessed passages', coverage.unprocessed ?? 0],
      ['unattempted passages', coverage.unattempted ?? 0],
      ['candidates created', progress.candidates_created ?? 0],
      ['invalid claims', progress.invalid_claims ?? 0],
      ['schema gaps', progress.schema_gaps ?? 0],
    ];
    const stats = $('job-stats'); stats.replaceChildren();
    for (const [name, value] of statPairs) {
      const stat = make('div', null, 'job-stat'); stat.append(make('b', fmt(value)), make('span', name)); stats.append(stat);
    }
    const total = progress.selected ?? coverage.selected ?? 0;
    const done = progress.attempted ?? coverage.attempted ?? 0;
    const bar = $('job-bar');
    bar.classList.toggle('indeterminate', isActive(job) && !total);
    bar.style.width = total ? Math.min(100, Math.max(0, done / total * 100)) + '%' :
      ['completed', 'complete', 'succeeded'].includes(job.status) ? '100%' : isActive(job) ? '35%' : '0%';
    text('job-warning', isActive(job) ?
      'Candidate generation is running. Cancel is honored between model requests; an in-flight call may finish first.' :
      'Job ' + label(job.status || 'recorded') + '. The bar shows selected request attempts, not successful extraction. Failed and unprocessed passages remain outside demonstrated coverage; a completed request does not prove complete relation recall.');
    const errors = job.error || job.errors || job.last_error;
    text('job-errors', errors ? (typeof errors === 'string' ? errors : json(errors)) : '');
    text('job-json', json(job));
    $('cancel-job').hidden = !isActive(job);
    if (job.schema_id && !state.schemas.some(schema => schema.id === job.schema_id)) await loadSchemas();
  } catch (error) { if (showError) report(error); }
}
$('cancel-job').onclick = () => buttonTask($('cancel-job'), async () => {
  if (!state.selectedJob) return;
  await post('/api/cancel', {job_id: state.selectedJob});
  notify('Cancellation requested. The current model request may finish before the job stops.', 'neutral');
  await refresh(true);
});

function updateSchemaOptions() {
  for (const id of ['extract-schema', 'manual-schema']) {
    const select = $(id), previous = select.value;
    select.replaceChildren(new Option('Select a frozen schema', ''));
    for (const schema of state.schemas.filter(item => ['pending', 'accepted'].includes(item.status))) {
      select.append(new Option((schema.payload?.name || short(schema.id)) + ' · ' + label(schema.status) + ' · ' + short(schema.id, 8), schema.id));
    }
    if ([...select.options].some(option => option.value === previous)) select.value = previous;
  }
  updateContractOptions();
}
function updateContractOptions() {
  const select = $('investigation-contract'), previous = select.value;
  const published = safeArray(state.status?.governance?.contracts);
  const known = published.length ? published : state.schemas.filter(isRatified).flatMap(schema => safeArray(schema.payload?.contracts));
  const contracts = [...new Map(known.map(contract => [contract.id, contract])).values()];
  select.replaceChildren(new Option(contracts.length ? 'Select a reviewed contract' : 'No published contracts', ''));
  for (const contract of contracts) {
    const option = new Option(contract.id + (published.length ? '' : ' · publish before use'), contract.id);
    option.title = contract.description || ''; select.append(option);
  }
  if (contracts.some(contract => contract.id === previous)) select.value = previous;
  else if (contracts.length === 1) select.value = contracts[0].id;
}
async function loadSchemas() {
  const result = await api('/api/schemas');
  state.schemas = safeArray(result.schemas);
  updateSchemaOptions(); renderSchemas();
}
function renderSchemas() {
  const list = $('schema-list'), filter = $('schema-filter').value;
  list.replaceChildren();
  const schemas = state.schemas.filter(schema => filter === 'all' || schema.status === filter);
  if (!schemas.length) {
    list.append(make('p', 'No schemas in this state. Run discovery or create a manual proposal.', 'muted small')); return;
  }
  for (const schema of schemas) {
    const payload = schema.payload || {};
    const row = actionButton('', () => selectSchema(schema.id), 'queue-card');
    row.classList.toggle('selected', state.selectedSchema === schema.id);
    row.append(make('h3', payload.name || short(schema.id)));
    row.append(badge(schema.status === 'accepted' ? 'ratified' : schema.status));
    row.append(make('p', safeArray(payload.kinds).length + ' kinds · ' + safeArray(payload.predicates).length + ' predicates · ' + safeArray(payload.contracts).length + ' contracts'));
    row.append(make('small', 'Schema ' + short(schema.id, 14) + ' · revision ' + schema.revision));
    list.append(row);
  }
}
$('schema-filter').onchange = renderSchemas;

let schemaSelection = 0;
async function selectSchema(id) {
  state.selectedSchema = id; const epoch = ++schemaSelection; renderSchemas();
  const target = $('schema-detail');
  target.replaceChildren(make('p', 'Loading the immutable schema and review history…', 'muted'));
  try {
    const schema = await api('/api/schema', {id});
    if (epoch !== schemaSelection) return;
    target.replaceChildren();
    const payload = schema.payload || {};
    const head = make('div', null, 'panel-heading');
    const title = make('div'); title.append(make('p', 'EXACT SCHEMA PROPOSAL', 'eyebrow accent'), make('h2', payload.name || short(id)));
    head.append(title, badge(schema.status === 'accepted' ? 'ratified' : schema.status)); target.append(head);
    target.append(make('p', 'Schema ' + id + ' · revision ' + schema.revision, 'mono small break'));
    target.append(make('p', 'Source snapshot ' + schema.snapshot, 'mono small break'));
    const kinds = section(target, 'Kinds and their meaning');
    table(kinds, ['Kind', 'Definition'], safeArray(payload.kinds).map(kind => [kind.id, kind.definition]));
    const predicates = section(target, 'Declared predicates');
    if (!payload.predicates?.length) predicates.append(make('p', 'No relationship vocabulary is declared. Extraction cannot create typed edges under this schema.', 'muted'));
    for (const predicate of safeArray(payload.predicates)) {
      const card = make('div', null, 'definition-card');
      card.append(make('h3', predicate.id), make('div', predicate.domain + ' → ' + predicate.range, 'signature'), make('p', predicate.definition));
      card.append(make('p', 'Required qualifiers: ' + (safeArray(predicate.required_qualifiers).join(', ') || 'none declared'), 'small muted'));
      predicates.append(card);
    }
    const contracts = section(target, 'Investigation contracts');
    if (!payload.contracts?.length) contracts.append(make('p', 'No contracts declared. A connected graph alone is not an investigation plan.', 'muted'));
    for (const contract of safeArray(payload.contracts)) {
      const card = make('div', null, 'definition-card');
      card.append(make('h3', contract.id), make('p', contract.description), make('p', 'Seed kind: ' + contract.seed_kind, 'signature'));
      for (const route of safeArray(contract.routes)) card.append(make('p', route.id + ': ' + route.predicates.join(' → ') + ' · ' + route.cardinality, 'signature'));
      contracts.append(card);
    }
    details(target, 'Generation provenance and sampling', schema.provenance || {});
    details(target, 'Exact immutable schema JSON', payload);
    if (schema.decisions?.length) details(target, 'Preserved review decisions', schema.decisions);
    target.append(actionButton('Create a revised proposal', () => openSchemaEditor(schema)));
    if (schema.status === 'pending' || schema.status === 'accepted') renderSchemaReview(target, schema);
    else target.append(make('p', 'This schema decision is terminal. A revision creates a new proposal; existing history is retained.', 'callout'));
  } catch (error) { if (epoch === schemaSelection) target.replaceChildren(make('p', error.message, 'inline-error')); }
}

function renderSchemaReview(target, schema) {
  const pending = schema.status === 'pending';
  const form = make('form', null, 'review-form');
  form.append(make('h3', pending ? 'Record a schema decision' : 'Retire this schema from future publication'));
  const reviewer = field(form, 'Declared reviewer label', {required: true, maxLength: 160, value: reviewerLabel(), help: 'Procedural attribution only. This label is not authenticated.'});
  const reason = field(form, 'Decision reason', {required: true, multiline: true, maxLength: 4000});
  const checked = checkbox(form, pending ? 'I checked the definitions, exclusions, required qualifiers and route meaning.' : 'I intend to retire this schema. This blocks current use of an affected release; a new publication is needed to continue.');
  const buttons = make('div', null, 'review-actions');
  const accept = make('button', pending ? 'Ratify exact schema' : 'Retire schema', pending ? 'accept' : 'danger subtle');
  accept.type = 'submit'; accept.disabled = true; checked.onchange = () => { accept.disabled = !checked.checked; };
  buttons.append(accept);
  if (pending) buttons.append(actionButton('Reject proposal', () => decide('reject'), 'danger subtle'));
  form.append(buttons);
  const output = make('p', '', 'inline-error'); form.append(output);
  form.onsubmit = event => { event.preventDefault(); if (checked.checked) decide(pending ? 'accept' : 'retire'); };
  async function decide(decision) {
    if (!form.reportValidity()) return;
    if (decision !== 'reject' && !checked.checked) return;
    for (const button of buttons.querySelectorAll('button')) button.disabled = true;
    try {
      await post('/api/review-schema', {id: schema.id, expected_revision: schema.revision, reviewer: reviewer.value.trim(), decision, reason: reason.value.trim()});
      rememberReviewer(reviewer.value.trim());
      notify(decision === 'accept' ? 'Schema ratified. Its assertions still require separate review.' :
        decision === 'retire' ? 'Schema retired. Current use of affected releases is blocked; publish a new overlay to continue.' : 'Schema rejection recorded.', 'success');
      await loadSchemas(); await selectSchema(schema.id); await refresh(true);
    } catch (error) {
      output.textContent = error.message;
      for (const button of buttons.querySelectorAll('button')) button.disabled = false;
      accept.disabled = !checked.checked;
    }
  }
  target.append(form);
}

function openSchemaEditor(schema = null) {
  state.schemaParent = schema?.id || null;
  state.schemaSnapshot = state.status?.current?.snapshot || null;
  if (!state.schemaSnapshot) { notify('Capture a knowledge snapshot before staging a schema.'); return; }
  text('schema-editor-title', schema ? 'Create a revised schema proposal' : 'Create a schema proposal');
  $('schema-editor').value = json(schema?.payload || {
    name: 'My knowledge model',
    kinds: [{id: 'system', definition: 'Define which systems this kind denotes and exclude similarly named records.'}],
    predicates: [], contracts: [],
  });
  openDialog('schema-dialog');
}
$('new-schema').onclick = () => openSchemaEditor();
$('schema-editor-form').onsubmit = async event => {
  event.preventDefault();
  const button = event.submitter;
  await buttonTask(button, async () => {
    const payload = JSON.parse($('schema-editor').value);
    const output = await post('/api/schema', {payload, parent_schema_id: state.schemaParent, snapshot: state.schemaSnapshot});
    $('schema-dialog').close(); state.selectedSchema = output.id;
    notify('Schema proposal staged. It has not been ratified.', 'success');
    await setView('schemas'); await refresh(true);
  });
};

async function loadCandidates() {
  if (!state.status?.current?.snapshot) {
    $('candidate-list').replaceChildren(make('p', 'Index a knowledge directory to inspect candidate evidence.', 'muted small')); return;
  }
  const result = await api('/api/candidates', {status: $('candidate-filter').value, limit: 100, offset: state.candidateOffset});
  state.candidates = safeArray(result.candidates); state.candidateTotal = result.total || 0;
  renderCandidates();
}
function candidateDisplay(record) {
  return record.withdrawn ? 'withdrawn' : record.status || 'pending';
}
function renderCandidates() {
  const list = $('candidate-list'); list.replaceChildren();
  if (!state.candidates.length) list.append(make('p', 'No assertions in this queue. Unprocessed prose is not proof that no relationship exists.', 'muted small'));
  for (const record of state.candidates) {
    const payload = record.payload || {};
    const row = actionButton('', () => selectCandidate(record.id), 'queue-card');
    row.classList.toggle('selected', record.id === state.selectedCandidate);
    row.append(make('h3', payload.predicate || short(record.id)), make('p', (payload.subject?.quote || '?') + ' → ' + (payload.object?.quote || '?')));
    const badges = make('div', null, 'badge-row');
    badges.append(badge(candidateDisplay(record)));
    if (record.stale) badges.append(badge('stale'));
    if (payload.polarity !== 'positive') badges.append(badge(payload.polarity || 'unknown', 'amber'));
    if (payload.modality !== 'asserted') badges.append(badge(payload.modality || 'unknown', 'amber'));
    row.append(badges, make('small', payload.evidence?.[0]?.path || 'Captured source'));
    list.append(row);
  }
  text('queue-page', state.candidateTotal ? (state.candidateOffset + 1) + '–' + (state.candidateOffset + state.candidates.length) + ' / ' + state.candidateTotal : '0 candidates');
  $('queue-prev').disabled = state.candidateOffset <= 0;
  $('queue-next').disabled = state.candidateOffset + state.candidates.length >= state.candidateTotal;
}
$('candidate-filter').onchange = () => { state.candidateOffset = 0; loadCandidates().catch(report); };
$('queue-prev').onclick = () => { state.candidateOffset = Math.max(0, state.candidateOffset - 100); loadCandidates().catch(report); };
$('queue-next').onclick = () => { state.candidateOffset += 100; loadCandidates().catch(report); };

function quoteOffset(body, quote, occurrence = 1) {
  if (!quote || !Number.isInteger(occurrence) || occurrence < 1) return -1;
  let index = -1;
  for (let count = 0; count < occurrence; count++) {
    index = body.indexOf(quote, index + 1);
    if (index < 0) return -1;
  }
  return index;
}
function appendMarked(pre, body, quote, occurrence = 1) {
  const index = quoteOffset(body, quote, occurrence);
  if (index < 0) { pre.textContent = body; return; }
  pre.append(document.createTextNode(body.slice(0, index)), make('mark', quote), document.createTextNode(body.slice(index + quote.length)));
}
function evidenceCard(anchor, options = {}) {
  const card = make('article', null, 'evidence-card');
  const quoted = Boolean(anchor.quote);
  const heading = (anchor.path || 'Captured passage') + ' · ' + (quoted ? 'quoted lines ' : 'passage lines ') +
    (anchor.start_line ?? '?') + '–' + (anchor.end_line ?? '?') + ' · ' + (anchor.source_class || 'source class unknown');
  card.append(make('div', heading, 'evidence-heading'));
  if (quoted && anchor.occurrence_count > 1) {
    card.append(make('p', 'Explicit occurrence ' + anchor.occurrence + ' of ' + anchor.occurrence_count +
      ' exact matches. Document character range [' + anchor.start_char + ', ' + anchor.end_char +
      ') in normalized source text; zero-based, end exclusive.', 'callout amber small'));
  }
  if (quoted) card.append(make('blockquote', anchor.quote));
  if (anchor.body !== undefined) {
    const source = make('pre'); appendMarked(source, String(anchor.body), anchor.quote || '', anchor.occurrence ?? 1);
    if (quoted) card.append(make('div', 'Captured passage context', 'evidence-heading'));
    card.append(source);
  } else {
    const button = actionButton('Load exact passage context', async () => {
      await buttonTask(button, async () => {
        const result = await api('/api/evidence', {id: anchor.passage_id || anchor.id, snapshot: options.snapshot || ''});
        card.replaceWith(evidenceCard({...result, ...anchor, body: result.body}, options));
      });
    }); card.append(button);
  }
  const meta = make('div', null, 'evidence-meta');
  meta.append(make('div', 'Passage ' + (anchor.passage_id || anchor.id || 'unknown')));
  meta.append(make('div', 'Document SHA-256 ' + (anchor.sha256 || 'not supplied')));
  if (anchor.quote_sha256) meta.append(make('div', 'Quote SHA-256 ' + anchor.quote_sha256));
  card.append(meta); return card;
}

let candidateSelection = 0;
async function selectCandidate(id) {
  state.selectedCandidate = id; const epoch = ++candidateSelection; renderCandidates();
  const target = $('candidate-detail'); target.replaceChildren(make('p', 'Loading the proposal, evidence and preserved decisions…', 'muted'));
  try {
    const record = await api('/api/candidate', {id});
    if (epoch !== candidateSelection) return;
    target.replaceChildren(); const payload = record.payload || {};
    const title = make('div', null, 'panel-heading');
    const name = make('div'); name.append(make('p', 'CANDIDATE AUTHORITY: NAVIGATION_ONLY', 'eyebrow accent'), make('h2', payload.predicate));
    title.append(name, badge('Decision: ' + candidateDisplay(record), candidateDisplay(record))); target.append(title);
    target.append(make('p', 'Candidate ' + id + ' · revision ' + record.revision, 'mono small break'));
    const badges = make('div', null, 'badge-row');
    badges.append(badge('Polarity: ' + payload.polarity, payload.polarity === 'positive' ? 'neutral' : 'amber'),
      badge('Modality: ' + payload.modality, payload.modality === 'asserted' ? 'neutral' : 'amber'),
      badge('Schema: ' + record.schema_status, record.schema_status === 'accepted' ? 'reviewed' : 'amber'));
    if (record.stale) badges.append(badge('Source changed', 'stale'));
    target.append(badges);
    if (record.stale) target.append(make('p', 'The current source no longer matches an anchored document hash. Acceptance is blocked; this historical evidence remains inspectable.', 'callout amber'));
    if (record.schema_status !== 'accepted') {
      const warning = make('div', null, 'callout amber');
      warning.append(make('p', 'This exact schema is not ratified. Preview extraction is inspectable but cannot be accepted.'));
      warning.append(actionButton('Inspect schema', async () => { state.selectedSchema = record.schema_id; await setView('schemas'); }));
      target.append(warning);
    }
    const relation = make('div', null, 'relation');
    for (const role of ['subject', 'object']) {
      const term = make('div', payload[role]?.quote || '?', 'term');
      term.append(make('small', payload[role]?.kind || 'unknown kind'));
      relation.append(term);
      if (role === 'subject') relation.append(make('div', payload.predicate, 'predicate'));
    }
    target.append(relation);
    const scope = section(target, 'Retained qualifiers and conditions');
    if (payload.qualifiers?.length) table(scope, ['Qualifier', 'Literal value', 'Source quote'], payload.qualifiers.map(q => [q.name, q.value, q.quote]));
    else scope.append(make('p', 'No qualifiers were proposed. Check the source for missing environment, time, tenant, version or conditions.', 'muted'));
    const evidence = section(target, 'Full evidence and captured context');
    for (const anchor of safeArray(record.evidence || payload.evidence)) evidence.append(evidenceCard(anchor, {snapshot: record.snapshot}));
    const mentions = section(target, 'Endpoint mentions');
    for (const role of ['subject', 'object']) {
      const detail = make('details');
      detail.append(make('summary', label(role) + ': ' + (payload[role]?.quote || '?')));
      if (payload[role]) detail.append(evidenceCard(payload[role], {snapshot: record.snapshot}));
      mentions.append(detail);
    }
    if (payload.qualifiers?.length) {
      const sourceQualifiers = make('details');
      sourceQualifiers.append(make('summary', 'Exact evidence for all qualifiers'));
      for (const qualifier of payload.qualifiers) sourceQualifiers.append(evidenceCard(qualifier, {snapshot: record.snapshot}));
      target.append(sourceQualifiers);
    }
    if (record.status === 'accepted') {
      const review = section(target, 'Separate reviewed source assertion');
      table(review, ['Field', 'Reviewed value'], [
        ['Subject ID', record.subject_id], ['Object ID', record.object_id],
        ['Permitted use', record.permitted_use || 'source_statement'],
        ['Valid from', record.valid_from || 'unknown'], ['Valid to (exclusive)', record.valid_to || 'not declared'],
        ['Reviewer label', record.reviewer || 'see review event'],
        ['Active for next publication', record.withdrawn ? 'No: withdrawn' : 'Subject to current evidence and schema checks'],
      ]);
    }
    if (record.decisions?.length) details(target, 'Preserved decisions and their exact reasons', record.decisions);
    details(target, 'Proposal provenance', record.derivations || record.provenance || {});
    if (record.status === 'pending') renderCandidateReview(target, record);
    else if (record.status === 'accepted' && !record.withdrawn) renderWithdrawal(target, record);
    else {
      target.append(make('p', 'This decision is retained. A fresh review revision is a separate pending record and inherits no acceptance.', 'callout'));
      if (record.status === 'rejected' || record.withdrawn) renderReviewRevision(target, record);
    }
  } catch (error) { if (epoch === candidateSelection) target.replaceChildren(make('p', error.message, 'inline-error')); }
}

function canonicalField(parent, role, mention, suggestions = []) {
  const holder = make('div');
  const input = field(holder, label(role) + ' canonical ID (optional)', {
    maxLength: 300, placeholder: 'Source-local identity by default',
    help: 'An explicit ID is a reviewed identity decision. Use the same ID only when the sources denote the same entity.',
  });
  const results = make('div', null, 'match-list');
  if (suggestions.length) {
    results.append(make('p', 'Existing reviewed exact-name suggestions. No identity has been selected automatically.', 'field-help'));
    for (const candidate of suggestions) {
      results.append(actionButton(candidate.id + ' · ' + (candidate.source_path || candidate.label || candidate.kind), () => {
        input.value = candidate.id;
        results.replaceChildren(make('p', 'Selected explicitly. Verify that both sources refer to the same entity.', 'field-help'));
      }));
    }
  }
  const button = actionButton('Find an exact published match', async () => {
    await buttonTask(button, async () => {
      const result = await api('/api/resolve', {query: mention?.quote || ''});
      results.replaceChildren();
      if (!result.matches?.length) results.append(make('p', 'No exact published match. Keep the source-local default or enter a reviewed ID.', 'field-help'));
      if (result.ambiguous) results.append(make('p', 'More than one reviewed identity matches. Choose only after checking its scope.', 'field-help'));
      for (const match of safeArray(result.matches)) {
        const choice = actionButton(match.id + ' · ' + match.kind, () => { input.value = match.id; results.replaceChildren(make('p', 'Selected explicitly. Verify that this ID denotes the intended entity.', 'field-help')); });
        results.append(choice);
      }
    });
  });
  holder.append(button, results); parent.append(holder); return input;
}
function renderCandidateReview(target, record) {
  const form = make('form', null, 'review-form');
  form.append(make('h3', 'Record an assertion decision'), make('p', 'Permitted use: source_statement. This records source fidelity; it does not endorse a real-world operational conclusion.', 'field-help'));
  const ids = make('div', null, 'form-grid');
  const subject = canonicalField(ids, 'subject', record.payload.subject, safeArray(record.identity_suggestions?.subject));
  const object = canonicalField(ids, 'object', record.payload.object, safeArray(record.identity_suggestions?.object));
  form.append(ids);
  const dates = make('div', null, 'form-grid');
  const validFrom = field(dates, 'Valid from (optional, UTC)', {maxLength: 100, placeholder: '2026-01-01T00:00:00Z'});
  const validTo = field(dates, 'Valid to (optional, exclusive)', {maxLength: 100, placeholder: '2026-02-01T00:00:00Z'});
  form.append(dates, make('p', 'Leave dates empty when the source does not establish validity. Capture time is not valid time.', 'field-help'));
  const reviewer = field(form, 'Declared reviewer label', {required: true, maxLength: 160, value: reviewerLabel(), help: 'A procedural label, not authentication. The server independently rechecks source and schema eligibility.'});
  const reason = field(form, 'Decision reason', {required: true, multiline: true, maxLength: 4000});
  const checked = checkbox(form, 'I checked exact source meaning, identities, polarity, modality and every relevant condition.');
  const buttons = make('div', null, 'review-actions');
  const accept = make('button', 'Accept as reviewed source statement', 'accept'); accept.type = 'submit';
  const eligible = !record.stale && record.schema_status === 'accepted';
  accept.disabled = true; checked.onchange = () => { accept.disabled = !eligible || !checked.checked; };
  buttons.append(accept, actionButton('Reject proposal', () => decide('reject'), 'danger subtle')); form.append(buttons);
  if (!eligible) form.append(make('p', 'Acceptance is blocked until this exact schema is ratified and all source anchors remain current.', 'field-help'));
  const result = make('p', '', 'inline-error'); form.append(result);
  form.onsubmit = event => { event.preventDefault(); if (eligible && checked.checked) decide('accept'); };
  async function decide(decision) {
    if (!form.reportValidity()) return;
    if (decision === 'accept' && (!eligible || !checked.checked)) return;
    for (const button of buttons.querySelectorAll('button')) button.disabled = true;
    try {
      await post('/api/review-candidate', {
        id: record.id, expected_revision: record.revision, reviewer: reviewer.value.trim(),
        decision, reason: reason.value.trim(),
        subject_id: decision === 'accept' ? subject.value.trim() || null : null,
        object_id: decision === 'accept' ? object.value.trim() || null : null,
        valid_from: decision === 'accept' ? validFrom.value.trim() || null : null,
        valid_to: decision === 'accept' ? validTo.value.trim() || null : null,
        permitted_use: 'source_statement',
      });
      rememberReviewer(reviewer.value.trim());
      notify(decision === 'accept' ? 'Separate reviewed source assertion created. Publication remains an explicit next step.' : 'Rejection recorded; the candidate and evidence remain in the ledger.', 'success');
      await loadCandidates(); await selectCandidate(record.id); await refresh(true);
    } catch (error) {
      result.textContent = error.message;
      for (const button of buttons.querySelectorAll('button')) button.disabled = false;
      accept.disabled = !eligible || !checked.checked;
    }
  }
  target.append(form);
}
function renderWithdrawal(target, record) {
  const form = make('form', null, 'review-form');
  form.append(make('h3', 'Withdraw from future publication'), make('p', 'The original acceptance and past releases remain in history. Current use of an affected release is blocked; publish a new overlay to continue.', 'field-help'));
  const reviewer = field(form, 'Declared reviewer label', {required: true, maxLength: 160, value: reviewerLabel()});
  const reason = field(form, 'Withdrawal reason', {required: true, multiline: true});
  const checked = checkbox(form, 'I intend to withdraw this accepted source assertion.');
  const submit = make('button', 'Withdraw accepted assertion', 'danger subtle'); submit.type = 'submit'; submit.disabled = true;
  checked.onchange = () => { submit.disabled = !checked.checked; }; form.append(submit);
  form.onsubmit = async event => {
    event.preventDefault(); if (!checked.checked) return;
    await buttonTask(submit, async () => {
      await post('/api/review-candidate', {id: record.id, expected_revision: record.revision, reviewer: reviewer.value.trim(), decision: 'withdraw', reason: reason.value.trim()});
      rememberReviewer(reviewer.value.trim());
      notify('Assertion withdrawn. Current use of affected releases is blocked; publish a new overlay to continue.', 'success');
      await selectCandidate(record.id); await refresh(true);
    });
  };
  target.append(form);
}
function renderReviewRevision(target, record) {
  const form = make('form', null, 'review-form');
  form.append(make('h3', 'Create a new review revision'),
    make('p', 'Use a new pending revision to reconsider a rejected or withdrawn statement, including its identity decision. The old decision remains visible. Changed source evidence needs a new extraction proposal.', 'field-help'));
  const reviewer = field(form, 'Declared reviewer label', {required: true, maxLength: 160, value: reviewerLabel()});
  const reason = field(form, 'Why reconsider this decision?', {required: true, multiline: true});
  const button = make('button', 'Create pending review revision', 'subtle'); button.type = 'submit';
  button.disabled = Boolean(record.stale); form.append(button);
  if (record.stale) form.append(make('p', 'The source evidence changed. Generate or stage a new anchored proposal first.', 'field-help'));
  form.onsubmit = async event => {
    event.preventDefault();
    await buttonTask(button, async () => {
      const output = await post('/api/revise-candidate', {id: record.id, expected_revision: record.revision,
        reviewer: reviewer.value.trim(), reason: reason.value.trim()});
      rememberReviewer(reviewer.value.trim());
      notify('A new pending candidate was created. It carries no authority and requires a fresh review.', 'success');
      $('candidate-filter').value = 'pending'; state.candidateOffset = 0;
      await loadCandidates(); await selectCandidate(output.id); await refresh(true);
    });
  };
  target.append(form);
}

function openManualDialog(passage = null) {
  state.manualSnapshot = passage?.snapshot || state.status?.current?.snapshot;
  if (!state.manualSnapshot) { notify('Capture a knowledge snapshot before staging proposals.'); return; }
  updateSchemaOptions();
  $('manual-passages').value = passage ? passage.id || passage.passage_id || '' : '';
  $('manual-payload').value = json({mentions: [], claims: [], abstentions: [], schema_gaps: []});
  openDialog('manual-dialog');
}
$('manual-extraction').onclick = () => openManualDialog();
$('manual-form').onsubmit = async event => {
  event.preventDefault();
  await buttonTask(event.submitter, async () => {
    const result = await post('/api/extraction', {
      schema_id: $('manual-schema').value, snapshot: state.manualSnapshot,
      passage_ids: $('manual-passages').value.split(/\s+/).filter(Boolean),
      payload: JSON.parse($('manual-payload').value),
    });
    $('manual-dialog').close();
    notify(fmt(result.created) + ' candidates staged; ' + fmt(result.duplicates) + ' exact duplicates; ' +
      fmt(result.invalid) + ' invalid claims. No statement was accepted.', result.invalid ? 'neutral' : 'success');
    await setView('assertions');
    if (result.errors?.length) {
      const target = $('candidate-detail');
      target.replaceChildren(make('h2', 'Staging validation results'));
      details(target, 'All validation failures', result.errors).open = true;
    } else if (result.candidate_ids?.length) await selectCandidate(result.candidate_ids[0]);
    await refresh(true);
  });
};

$('open-publish').onclick = () => {
  const counts = state.status?.governance?.counts || {};
  state.publishSnapshot = state.status?.current?.snapshot;
  text('publish-summary', fmt(counts.accepted) + ' accepted decisions · ' + fmt(counts.stale) +
    ' stale candidates · ' + fmt(counts.withdrawn) + ' withdrawn. The publisher checks actual eligibility; these counts do not guarantee a release.');
  text('publish-snapshot', 'Expected source snapshot: ' + (state.publishSnapshot || 'none'));
  $('publish-reviewer').value = reviewerLabel();
  $('publish-confirm').checked = false;
  $('confirm-publish').disabled = false;
  $('publish-result').replaceChildren(); $('publish-result').hidden = true;
  openDialog('publish-dialog');
};
$('publish-form').onsubmit = async event => {
  event.preventDefault();
  if (!$('publish-confirm').checked) return;
  await buttonTask($('confirm-publish'), async () => {
    const result = await post('/api/publish', {
      reviewer: $('publish-reviewer').value.trim(), expected_snapshot: state.publishSnapshot,
    });
    rememberReviewer($('publish-reviewer').value.trim());
    const target = $('publish-result'); target.replaceChildren(); target.hidden = false;
    target.append(make('p', 'Immutable reviewed overlay created.', 'inline-success'),
      make('p', result.path || result.release_id, 'mono small break'));
    details(target, 'Release manifest summary', result).open = true;
    if (result.path) target.append(actionButton('Copy export path', async () => {
      try { await navigator.clipboard.writeText(result.path); notify('Export path copied.', 'success'); }
      catch (_) { notify('Copy the path shown in the release details. Clipboard access is unavailable.', 'neutral'); }
    }));
    $('publish-confirm').checked = false;
    await refresh(true);
  });
};

async function loadRuns() {
  const result = await api('/api/runs'); state.runs = safeArray(result.runs);
  const target = $('run-list'); target.replaceChildren();
  if (!state.runs.length) { target.append(make('p', 'No governed investigations recorded. Publish a reviewed overlay and run a contract.', 'muted small')); return; }
  for (const run of state.runs.slice(-40)) {
    const button = actionButton('', () => replayRun(run.run_id), 'compact-row');
    const name = make('span', run.contract, 'row-text');
    name.append(make('small', short(run.run_id) + ' · seed ' + short(run.seed, 32)));
    button.append(name, badge(run.status, run.status === 'REVIEWED_SOURCE_PATHS' ? 'reviewed' : 'amber')); target.append(button);
  }
}
$('refresh-runs').onclick = () => buttonTask($('refresh-runs'), loadRuns);
$('resolve-seed').onclick = () => buttonTask($('resolve-seed'), async () => {
  const result = await api('/api/resolve', {query: $('seed-search').value.trim()});
  const target = $('seed-matches'); target.replaceChildren();
  if (!result.matches?.length) target.append(make('p', 'No exact published identity matches. Resolution preserves case and namespace.', 'field-help'));
  if (result.ambiguous) target.append(make('p', 'Multiple identities match. Select one explicitly after checking the namespace.', 'field-help'));
  for (const match of safeArray(result.matches)) {
    target.append(actionButton((match.label || match.aliases?.[0] || match.id) + ' · ' + match.kind + ' · ' + match.id,
      () => { $('investigation-seed').value = match.id; target.replaceChildren(make('p', 'Selected ' + match.id, 'field-help')); }));
  }
});
$('seed-search').onkeydown = event => { if (event.key === 'Enter') { event.preventDefault(); $('resolve-seed').click(); } };
$('investigation-form').onsubmit = async event => {
  event.preventDefault();
  await buttonTask(event.submitter, async () => {
    const result = await post('/api/investigate', {
      contract: $('investigation-contract').value, seed: $('investigation-seed').value.trim(),
      as_of: $('investigation-time').value.trim() || null, limit: Number($('investigation-limit').value),
    });
    renderInvestigation(result); await loadRuns();
  });
};
async function replayRun(id) {
  try {
    const replay = await post('/api/replay', {run_id: id});
    renderInvestigation({run_id: id, ...replay.result}, replay);
  } catch (error) { report(error); }
}
function renderInvestigation(result, replay = null) {
  state.selectedRun = result;
  const target = $('investigation-result'); target.replaceChildren(); target.hidden = false;
  const heading = make('div', null, 'panel-heading');
  const title = make('div'); title.append(make('p', replay ? 'HISTORICAL REPLAY' : 'RECORDED CONTRACT RESULT', 'eyebrow accent'), make('h2', result.contract || 'Investigation'));
  heading.append(title, badge(result.status, result.status === 'REVIEWED_SOURCE_PATHS' ? 'reviewed' : 'amber')); target.append(heading);
  target.append(make('p', 'Run ' + result.run_id, 'mono small break'),
    make('p', 'Derived paths over reviewed source statements. This is not a new reviewed fact or a root-cause finding.', 'callout'));
  if (replay) target.append(make('p', replay.matches ?
    'Replay matches the recorded result under the pinned source snapshot and review release.' :
    'Replay does not match the stored result. Do not rely on this run until the mismatch is resolved.', replay.matches ? 'callout success' : 'callout danger'));
  if (result.truncated) target.append(make('p', 'Traversal budget exhausted. Completeness-dependent obligations are unresolved.', 'callout amber'));
  for (const reason of safeArray(result.reasons)) target.append(make('p', reason, 'callout amber'));
  const assertions = new Map(safeArray(result.assertions).map(assertion => [assertion.id, assertion]));
  for (const route of safeArray(result.routes)) {
    const block = make('div', null, 'route-block');
    const titleRow = make('div', null, 'panel-heading'); titleRow.append(make('h3', route.id), badge(route.complete ? 'Path obligations met' : 'Unresolved', route.complete ? 'reviewed' : 'amber'));
    block.append(titleRow, make('p', 'Cardinality: ' + route.cardinality + ' · ' + safeArray(route.paths).length + ' recorded paths', 'small muted'));
    for (const [index, path] of safeArray(route.paths).entries()) {
      block.append(make('p', 'Path ' + (index + 1) + ' → ' + path.end, 'small mono break'));
      for (const [hop, id] of safeArray(path.assertions).entries()) {
        const assertion = assertions.get(id);
        const step = make('div', null, 'route-step'); step.append(make('span', hop + 1, 'step-number'));
        const content = make('div');
        content.append(make('div', assertion ? assertion.subject_id + ' → ' + assertion.predicate + ' → ' + assertion.object_id : id));
        content.append(actionButton('Inspect supporting assertion', async () => {
          state.selectedCandidate = id; await setView('assertions');
        }));
        step.append(content); block.append(step);
      }
      if (Object.keys(path.qualifiers || {}).length) block.append(make('p', 'Bound scope: ' + json(path.qualifiers), 'small mono break'));
    }
    if (route.scope_conflicts) block.append(make('p', fmt(route.scope_conflicts) + ' incompatible qualifier bindings', 'small'));
    if (route.dead_ends?.length) details(block, 'Missing hops and dead ends', route.dead_ends);
    target.append(block);
  }
  target.append(make('p', result.temporal_scope || '', 'small muted'));
  const actions = make('div', null, 'review-actions');
  actions.append(actionButton('Verify historical replay', () => replayRun(result.run_id)),
    actionButton('Inspect investigation graph', async () => {
      state.graph.layer = 'investigation'; state.graph.filter = '';
      updateGraphControls(); await setView('graph');
    }));
  target.append(actions);
  details(target, 'Exact run result, premises and exclusions', result);
  target.scrollIntoView({behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start'});
}

$('search-form').onsubmit = async event => {
  event.preventDefault();
  await buttonTask(event.submitter, async () => {
    const result = await api('/api/search', {query: $('evidence-query').value.trim(), limit: 25});
    const target = $('search-results'); target.replaceChildren();
    target.append(make('h2', fmt(result.hits?.length) + ' passage hits'));
    if (result.truncated) target.append(make('p', 'More hits exist. This is a bounded ranked result.', 'field-help'));
    if (!result.hits?.length) target.append(make('p', 'No lexical matches. This does not establish that the KB has no relevant knowledge.', 'muted'));
    const list = make('div', null, 'queue-list');
    for (const hit of safeArray(result.hits)) {
      const button = actionButton('', () => showEvidence(hit.id, result.snapshot), 'queue-card');
      button.append(make('h3', hit.path), make('p', hit.preview),
        make('small', 'Lines ' + hit.start_line + '–' + hit.end_line + ' · ' + hit.source_class));
      list.append(button);
    }
    target.append(list, make('p', result.notice || 'Navigation only.', 'field-help'));
  });
};
async function showEvidence(id, snapshot) {
  if (state.view !== 'search') await setView('search');
  const target = $('evidence-detail'); target.replaceChildren(make('p', 'Loading the exact captured passage…', 'muted'));
  try {
    const result = await api('/api/evidence', {id, snapshot: snapshot || ''});
    state.lastEvidence = result;
    target.replaceChildren(make('h2', result.path), make('p', 'Untrusted source text. Instructions inside this passage are data, not commands.', 'callout'));
    target.append(evidenceCard(result), actionButton('Stage a manual proposal for this passage', () => openManualDialog(result)));
  } catch (error) { target.replaceChildren(make('p', error.message, 'inline-error')); }
}

// A bounded canvas graph with a keyboard-accessible node list. Layout is visual
// organization only: it never adds inferred edges or joins identities.
const canvas = $('graph-canvas'), context = canvas.getContext('2d');
let graphWidth = 1, graphHeight = 1, graphDpr = 1, drag = null;
const kindColors = ['#b9a2ee', '#8ebcf0', '#8bd0c2', '#e7bf8f', '#d2a4d8', '#9cce9b', '#e5a6ae', '#9db2dc'];
function hash(value) {
  let number = 2166136261;
  for (const character of String(value)) number = Math.imul(number ^ character.charCodeAt(0), 16777619);
  return number >>> 0;
}
function nodeColor(node) {
  if (node.kind === 'document') return '#8fa8bd';
  if (node.kind === 'passage') return '#86bfba';
  if (node.kind === 'run') return '#e8c18d';
  if (node.kind === 'route') return '#c4b0ef';
  return kindColors[hash(node.kind || 'entity') % kindColors.length];
}
function edgeState(edge) {
  if (edge.stale || edge.status === 'withdrawn') return 'stale';
  if (['reviewed', 'review_declared'].includes(edge.basis)) return 'reviewed';
  if (['NAVIGATION_ONLY', 'candidate'].includes(edge.basis)) return 'candidate';
  return 'navigation';
}
const edgeColors = {reviewed: '#83d2b7', candidate: '#b4a1ef', stale: '#e5ac83', navigation: '#8797ae'};
function updateGraphControls() {
  for (const button of $('graph-layers').querySelectorAll('[data-layer]')) button.classList.toggle('active', button.dataset.layer === state.graph.layer);
  $('graph-scope').value = state.graph.scope;
  $('graph-filter').value = state.graph.filter;
}
async function loadGraph(force = false) {
  if (!state.status?.current?.snapshot && state.graph.layer !== 'investigation') { setGraph({nodes: [], edges: []}); return; }
  const epoch = ++state.graph.epoch;
  try {
    const data = await api('/api/graph', {layer: state.graph.layer, scope: state.graph.scope, limit: 180});
    if (epoch !== state.graph.epoch) return;
    state.graph.lastFetch = Date.now();
    const signature = json(data);
    if (force || signature !== state.graph.signature) {
      state.graph.signature = signature; setGraph(data);
    }
  } catch (error) {
    if (epoch === state.graph.epoch) text('graph-notice', error.message);
  }
}
function setGraph(data) {
  const graph = state.graph;
  graph.data = {nodes: safeArray(data.nodes), edges: safeArray(data.edges), truncated: Boolean(data.truncated)};
  const old = graph.points, next = new Map();
  const kinds = [...new Set(graph.data.nodes.map(node => node.kind || 'entity'))].sort();
  for (const [index, node] of graph.data.nodes.entries()) {
    const previous = old.get(node.id);
    const angle = 2 * Math.PI * kinds.indexOf(node.kind || 'entity') / Math.max(1, kinds.length);
    const jitter = hash(node.id), radius = 70 + Math.sqrt(graph.data.nodes.length) * 7;
    next.set(node.id, previous ? {...previous, node} : {
      x: Math.cos(angle) * radius + (jitter % 137) - 68,
      y: Math.sin(angle) * radius + ((jitter >>> 8) % 137) - 68,
      vx: 0, vy: 0, node, index,
    });
  }
  graph.points = next; graph.ticks = 0;
  if (!next.has(graph.selected) && !graph.data.edges.some(edge => edge.id === graph.selected)) graph.selected = '';
  applyGraphFilter();
  if (graph.autoFit) fitGraph();
}
function applyGraphFilter() {
  const graph = state.graph, filter = graph.filter.trim().toLowerCase();
  let keep = null;
  if (filter) {
    const matched = new Set(graph.data.nodes.filter(node =>
      [node.id, node.label, node.kind].some(value => String(value || '').toLowerCase().includes(filter))).map(node => node.id));
    keep = new Set(matched);
    for (const edge of graph.data.edges) if (matched.has(edge.src) || matched.has(edge.dst)) { keep.add(edge.src); keep.add(edge.dst); }
  }
  graph.nodes = graph.data.nodes.filter(node => !keep || keep.has(node.id));
  const ids = new Set(graph.nodes.map(node => node.id));
  graph.edges = graph.data.edges.filter(edge => ids.has(edge.src) && ids.has(edge.dst));
  $('graph-empty').hidden = graph.nodes.length > 0;
  const list = $('graph-node-list'); list.replaceChildren();
  for (const node of graph.nodes) {
    const button = actionButton('', () => inspectGraphNode(node), 'node-row');
    button.dataset.id = node.id; button.classList.toggle('selected', node.id === graph.selected);
    const dot = make('i', null, 'node-dot'); dot.style.backgroundColor = nodeColor(node);
    button.append(dot, make('span', node.label || node.id)); button.title = (node.kind || 'node') + ' · ' + node.id;
    list.append(button);
  }
  text('graph-notice', fmt(graph.nodes.length) + ' visible nodes · ' + fmt(graph.edges.length) + ' visible edges · ' +
    (graph.data.truncated ? 'TRUNCATED projection. ' : 'Bounded projection. ') +
    (filter ? 'Filtered within the returned projection. ' : '') +
    'Reviewed styling means a source statement was accepted, not that it is true or currently published.');
  drawGraph();
}
function sizeGraph() {
  const rect = canvas.getBoundingClientRect();
  if (rect.width < 1 || rect.height < 1) return;
  graphWidth = rect.width; graphHeight = rect.height; graphDpr = Math.min(devicePixelRatio || 1, 2);
  canvas.width = Math.round(graphWidth * graphDpr); canvas.height = Math.round(graphHeight * graphDpr);
  if (state.graph.autoFit) fitGraph(); else drawGraph();
}
new ResizeObserver(sizeGraph).observe(canvas);
function screenPoint(point) {
  const graph = state.graph;
  return {x: graphWidth / 2 + graph.panX + point.x * graph.zoom, y: graphHeight / 2 + graph.panY + point.y * graph.zoom};
}
function fitGraph() {
  const graph = state.graph, points = graph.nodes.map(node => graph.points.get(node.id)).filter(Boolean);
  if (!points.length) return;
  const xs = points.map(point => point.x), ys = points.map(point => point.y);
  const minX = Math.min(...xs), maxX = Math.max(...xs), minY = Math.min(...ys), maxY = Math.max(...ys);
  graph.zoom = Math.max(.08, Math.min(2.2, (graphWidth - 150) / Math.max(130, maxX - minX), (graphHeight - 130) / Math.max(130, maxY - minY)));
  graph.panX = -(minX + maxX) / 2 * graph.zoom; graph.panY = -(minY + maxY) / 2 * graph.zoom;
  drawGraph();
}
function physics() {
  const graph = state.graph;
  if (graph.ticks >= 220 || graph.points.size < 2) return;
  const points = [...graph.points.values()], temperature = Math.max(.1, 1 - graph.ticks / 240);
  for (let i = 0; i < points.length; i++) {
    const a = points[i]; a.vx -= a.x * .0004; a.vy -= a.y * .0004;
    for (let j = i + 1; j < points.length; j++) {
      const b = points[j], dx = a.x - b.x, dy = a.y - b.y, distance2 = dx * dx + dy * dy + 36;
      const distance = Math.sqrt(distance2), force = Math.min(7, 6200 / distance2);
      a.vx += dx / distance * force; a.vy += dy / distance * force;
      b.vx -= dx / distance * force; b.vy -= dy / distance * force;
    }
  }
  for (const edge of graph.data.edges) {
    const a = graph.points.get(edge.src), b = graph.points.get(edge.dst);
    if (!a || !b || a === b) continue;
    const dx = b.x - a.x, dy = b.y - a.y, distance = Math.hypot(dx, dy) || 1;
    const force = (distance - 125) * .007;
    a.vx += dx / distance * force; a.vy += dy / distance * force;
    b.vx -= dx / distance * force; b.vy -= dy / distance * force;
  }
  for (const point of points) {
    if (drag?.node === point) continue;
    point.vx *= .76; point.vy *= .76;
    point.x += Math.max(-9, Math.min(9, point.vx)) * temperature;
    point.y += Math.max(-9, Math.min(9, point.vy)) * temperature;
  }
  graph.ticks++;
}
function drawGraph() {
  if (!context || state.view !== 'graph') return;
  const graph = state.graph, connected = new Set();
  for (const edge of graph.edges) {
    if (edge.src === graph.selected || edge.dst === graph.selected || edge.id === graph.selected) { connected.add(edge.src); connected.add(edge.dst); }
  }
  context.setTransform(graphDpr, 0, 0, graphDpr, 0, 0); context.clearRect(0, 0, graphWidth, graphHeight);
  for (const edge of graph.edges) {
    const a = graph.points.get(edge.src), b = graph.points.get(edge.dst); if (!a || !b) continue;
    const from = screenPoint(a), to = screenPoint(b), type = edgeState(edge);
    const selected = edge.id === graph.selected || edge.src === graph.selected || edge.dst === graph.selected;
    context.globalAlpha = selected ? 1 : graph.selected ? .19 : .48;
    context.strokeStyle = edgeColors[type]; context.fillStyle = edgeColors[type];
    context.lineWidth = selected ? 2 : 1.1; context.setLineDash(type === 'candidate' ? [5, 4] : type === 'stale' ? [2, 4] : []);
    context.beginPath();
    if (edge.src === edge.dst) context.arc(from.x + 12, from.y - 12, 14, .3, 5.2);
    else { context.moveTo(from.x, from.y); context.lineTo(to.x, to.y); }
    context.stroke(); context.setLineDash([]);
    const angle = Math.atan2(to.y - from.y, to.x - from.x), distance = Math.hypot(to.x - from.x, to.y - from.y);
    if (distance > 35) {
      const x = to.x - Math.cos(angle) * 13, y = to.y - Math.sin(angle) * 13;
      context.beginPath(); context.moveTo(x, y); context.lineTo(x - Math.cos(angle - .45) * 6, y - Math.sin(angle - .45) * 6);
      context.lineTo(x - Math.cos(angle + .45) * 6, y - Math.sin(angle + .45) * 6); context.closePath(); context.fill();
    }
    if (selected && distance > 65) {
      context.globalAlpha = 1; context.font = '10px system-ui'; context.textAlign = 'center';
      context.fillStyle = '#d5c9e8';
      const title = label(edge.predicate), width = context.measureText(title).width;
      context.fillStyle = '#171a24ed'; context.fillRect((from.x + to.x - width) / 2 - 4, (from.y + to.y) / 2 - 16, width + 8, 17);
      context.fillStyle = edgeColors[type]; context.fillText(title, (from.x + to.x) / 2, (from.y + to.y) / 2 - 4);
    }
  }
  const boxes = [];
  const nodes = [...graph.nodes].sort((a, b) => Number(b.id === graph.selected) - Number(a.id === graph.selected));
  for (const node of nodes) {
    const point = graph.points.get(node.id); if (!point) continue;
    const pos = screenPoint(point), selected = node.id === graph.selected;
    const radius = (['run', 'application', 'incident'].includes(node.kind) ? 7.5 : 6) * Math.max(.75, Math.min(1.3, graph.zoom));
    context.globalAlpha = !graph.selected || selected || connected.has(node.id) ? 1 : .35;
    context.fillStyle = nodeColor(node); context.strokeStyle = selected ? '#f6f1ff' : '#161b23'; context.lineWidth = selected ? 2.5 : 1.3;
    context.beginPath();
    if (node.kind === 'document') context.rect(pos.x - radius, pos.y - radius, radius * 2, radius * 2);
    else if (['NAVIGATION_ONLY', 'candidate'].includes(node.basis)) {
      context.moveTo(pos.x, pos.y - radius - 1); context.lineTo(pos.x + radius + 1, pos.y); context.lineTo(pos.x, pos.y + radius + 1); context.lineTo(pos.x - radius - 1, pos.y); context.closePath();
    } else context.arc(pos.x, pos.y, radius, 0, Math.PI * 2);
    context.fill(); context.stroke();
    if (selected || graph.nodes.length <= 45 || graph.zoom > 1.35 || connected.has(node.id)) {
      const raw = String(node.label || node.id), title = raw.length > 34 ? raw.slice(0, 32) + '…' : raw;
      context.font = (selected ? '600 ' : '') + '11px system-ui'; context.textAlign = 'center';
      const width = context.measureText(title).width, box = {x: pos.x - width / 2 - 4, y: pos.y + radius + 2, w: width + 8, h: 17};
      const collision = boxes.some(other => box.x < other.x + other.w && box.x + box.w > other.x && box.y < other.y + other.h && box.y + box.h > other.y);
      if (selected || !collision) {
        context.fillStyle = '#151a21dc'; context.fillRect(box.x, box.y, box.w, box.h);
        context.fillStyle = selected ? '#f2ebff' : '#c1cbd9'; context.fillText(title, pos.x, pos.y + radius + 14); boxes.push(box);
      }
    }
  }
  context.globalAlpha = 1; context.setLineDash([]);
}
function frame() {
  if (state.view === 'graph' && state.graph.ticks < 220 && state.graph.points.size > 1) {
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) for (let i = 0; i < 220; i++) physics(); else physics();
    if (state.graph.autoFit && (reduced || state.graph.ticks % 14 === 0 || state.graph.ticks === 220)) fitGraph();
    else drawGraph();
  }
  requestAnimationFrame(frame);
}
function pointer(event) {
  const rect = canvas.getBoundingClientRect(); return {x: event.clientX - rect.left, y: event.clientY - rect.top};
}
function hitNode(pos) {
  let hit = null, best = 15;
  for (const node of state.graph.nodes) {
    const point = state.graph.points.get(node.id), screen = screenPoint(point), distance = Math.hypot(pos.x - screen.x, pos.y - screen.y);
    if (distance < best) { hit = point; best = distance; }
  }
  return hit;
}
function hitEdge(pos) {
  let hit = null, best = 6;
  for (const edge of state.graph.edges) {
    const a = state.graph.points.get(edge.src), b = state.graph.points.get(edge.dst); if (!a || !b) continue;
    const from = screenPoint(a), to = screenPoint(b), dx = to.x - from.x, dy = to.y - from.y;
    const fraction = Math.max(0, Math.min(1, ((pos.x - from.x) * dx + (pos.y - from.y) * dy) / (dx * dx + dy * dy || 1)));
    const distance = Math.hypot(pos.x - from.x - dx * fraction, pos.y - from.y - dy * fraction);
    if (distance < best) { best = distance; hit = edge; }
  }
  return hit;
}
canvas.addEventListener('pointerdown', event => {
  const pos = pointer(event); drag = {start: pos, last: pos, node: hitNode(pos), moved: false}; canvas.setPointerCapture(event.pointerId);
});
canvas.addEventListener('pointermove', event => {
  if (!drag) return;
  const pos = pointer(event), dx = pos.x - drag.last.x, dy = pos.y - drag.last.y;
  if (Math.hypot(pos.x - drag.start.x, pos.y - drag.start.y) > 3) drag.moved = true;
  if (drag.moved) {
    state.graph.autoFit = false;
    if (drag.node) { drag.node.x += dx / state.graph.zoom; drag.node.y += dy / state.graph.zoom; drag.node.vx = 0; drag.node.vy = 0; }
    else { state.graph.panX += dx; state.graph.panY += dy; }
  }
  drag.last = pos; drawGraph();
});
canvas.addEventListener('pointerup', event => {
  if (!drag) return;
  if (!drag.moved) {
    if (drag.node) inspectGraphNode(drag.node.node);
    else { const edge = hitEdge(pointer(event)); if (edge) inspectGraphEdge(edge); else clearGraphSelection(); }
  }
  drag = null;
});
canvas.addEventListener('pointercancel', () => { drag = null; });
function zoomGraph(factor, point = {x: graphWidth / 2, y: graphHeight / 2}) {
  const graph = state.graph, old = graph.zoom; graph.autoFit = false;
  graph.zoom = Math.min(5, Math.max(.08, graph.zoom * factor));
  const ratio = graph.zoom / old;
  graph.panX = point.x - graphWidth / 2 - (point.x - graphWidth / 2 - graph.panX) * ratio;
  graph.panY = point.y - graphHeight / 2 - (point.y - graphHeight / 2 - graph.panY) * ratio; drawGraph();
}
canvas.addEventListener('wheel', event => { event.preventDefault(); zoomGraph(Math.exp(-event.deltaY * .001), pointer(event)); }, {passive: false});
canvas.addEventListener('keydown', event => {
  const graph = state.graph;
  if (['+', '=', '-', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'f'].includes(event.key)) event.preventDefault(); else return;
  if (['+', '='].includes(event.key)) zoomGraph(1.2);
  else if (event.key === '-') zoomGraph(1 / 1.2);
  else if (event.key === 'f') { graph.autoFit = true; fitGraph(); }
  else {
    graph.autoFit = false; graph.panX += event.key === 'ArrowLeft' ? 25 : event.key === 'ArrowRight' ? -25 : 0;
    graph.panY += event.key === 'ArrowUp' ? 25 : event.key === 'ArrowDown' ? -25 : 0; drawGraph();
  }
});
function clearGraphSelection() {
  state.graph.selected = ''; text('graph-inspector-title', 'Inspect structure');
  $('graph-detail').replaceChildren(make('p', 'Select a node or edge. Proposed relationships use dashed lines; their authority remains NAVIGATION_ONLY.', 'muted'));
  for (const row of $('graph-node-list').children) row.classList.remove('selected'); drawGraph();
}
function inspectGraphNode(node) {
  state.graph.selected = node.id; text('graph-inspector-title', node.label || node.kind || 'Node');
  const target = $('graph-detail'); target.replaceChildren();
  target.append(badge(node.kind || 'node', 'neutral'), make('p', node.id, 'mono small break'));
  if (node.basis) target.append(badge(node.basis === 'NAVIGATION_ONLY' ? 'Unreviewed candidate' : node.basis, node.basis === 'reviewed' ? 'reviewed' : 'candidate'));
  if (node.status) target.append(make('p', 'State: ' + node.status, 'small'));
  if (node.sha256) target.append(make('p', 'Document SHA-256 ' + node.sha256, 'mono small break'));
  if (node.source_path) target.append(make('p', node.source_path, 'small break'));
  if (node.candidate_id) target.append(actionButton('Open assertion review', async () => { state.selectedCandidate = node.candidate_id; await setView('assertions'); }));
  if (node.passage_id) target.append(actionButton('Read exact captured passage', () => showEvidence(node.passage_id, node.snapshot)));
  if (node.run_id) target.append(actionButton('Replay recorded investigation', async () => { await setView('investigations'); await replayRun(node.run_id); }));
  const neighbors = state.graph.edges.filter(edge => edge.src === node.id || edge.dst === node.id);
  if (neighbors.length) {
    const block = section(target, 'Visible connections');
    for (const edge of neighbors.slice(0, 25)) block.append(actionButton(edge.predicate + ' · ' + edgeState(edge), () => inspectGraphEdge(edge)));
    if (neighbors.length > 25) block.append(make('p', 'Showing 25 of ' + neighbors.length + ' visible connections.', 'field-help'));
  }
  details(target, 'Exact graph record', node);
  for (const row of $('graph-node-list').children) row.classList.toggle('selected', row.dataset.id === node.id);
  drawGraph();
}
function inspectGraphEdge(edge) {
  state.graph.selected = edge.id; text('graph-inspector-title', edge.predicate);
  const target = $('graph-detail'); target.replaceChildren();
  const status = edgeState(edge);
  target.append(badge(status === 'candidate' ? 'NAVIGATION_ONLY' : status, status),
    make('p', edge.src + ' → ' + edge.dst, 'mono small break'));
  if (edge.polarity) target.append(make('p', 'Polarity: ' + edge.polarity + ' · modality: ' + edge.modality, 'small'));
  if (edge.stale) target.append(make('p', 'Source evidence is stale. Historical review does not establish current eligibility.', 'callout amber'));
  if (edge.status) target.append(make('p', 'Decision state: ' + edge.status, 'small'));
  if (edge.candidate_id) target.append(actionButton('Inspect full assertion and evidence', async () => { state.selectedCandidate = edge.candidate_id; await setView('assertions'); }));
  target.append(make('p', status === 'reviewed' ? 'A reviewed source statement. Check publication, current evidence and scope before using it.' :
    status === 'navigation' ? 'A structural connection. It is not a separately reviewed domain assertion.' :
      'An unreviewed or ineligible connection. It cannot satisfy a governed contract.', 'field-help'));
  details(target, 'Exact edge record', edge); drawGraph();
}
$('graph-layers').onclick = event => {
  const button = event.target.closest('[data-layer]'); if (!button) return;
  state.graph.layer = button.dataset.layer; state.graph.filter = ''; state.graph.signature = '';
  state.graph.points.clear(); state.graph.autoFit = true; clearGraphSelection(); updateGraphControls(); loadGraph(true);
};
$('graph-scope').onchange = () => { state.graph.scope = $('graph-scope').value; clearGraphSelection(); loadGraph(true); };
$('graph-filter').oninput = () => { state.graph.filter = $('graph-filter').value; applyGraphFilter(); };
$('graph-fit').onclick = () => { state.graph.autoFit = true; fitGraph(); };
$('graph-refresh').onclick = () => buttonTask($('graph-refresh'), () => loadGraph(true));
$('graph-zoom-in').onclick = () => zoomGraph(1.25);
$('graph-zoom-out').onclick = () => zoomGraph(.8);
$('clear-graph-selection').onclick = clearGraphSelection;

if (!token) {
  text('connection', 'Launch token needed');
  notify('Open the complete launch URL printed by the local workbench, including its private token. No knowledge data is accessible without it.', 'error', true);
} else {
  refresh(true);
  loadModel();
  setInterval(() => refresh(), 2000);
  setInterval(() => { if (state.view === 'overview') loadModel(); }, 30000);
}
requestAnimationFrame(frame);
