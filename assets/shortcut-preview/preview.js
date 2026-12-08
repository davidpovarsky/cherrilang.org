import {registerActionCatalog, ShortcutPreview} from '../vendor/preview-shortcut/a5c9adf8/main.mjs';

const fileInput = document.querySelector('#shortcut-file');
const exampleButton = document.querySelector('#load-example');
const clearButton = document.querySelector('#clear-preview');
const directionInput = document.querySelector('#text-direction');
const target = document.querySelector('#shortcut-preview');
const status = document.querySelector('#preview-status');
const errorOutput = document.querySelector('#preview-error');
const sourcePanel = document.querySelector('#example-source');
const sourceCode = document.querySelector('#example-code');

let generation = 0;
let requestController;
let displayedName = 'Shortcut';
const emptyDocument = () => ({WFWorkflowActions: []});

// Register the exact compiler catalog before the existing renderer first mounts.
const catalogStatus = document.querySelector('#catalog-status');
const catalogController = new AbortController();
const catalogDeadline = setTimeout(() => catalogController.abort(), 10000);
const startupControls = [fileInput, exampleButton, clearButton, directionInput];
startupControls.forEach(control => { control.disabled = true; });
status.textContent = 'Loading action labels…';
try {
  const catalogBytes = await bytes('../vendor/preview-shortcut/compiler-35e3669c/catalog.original.json', catalogController.signal);
  if (await digest(catalogBytes) !== '281c01c2046f544c8604381110cdd4e3e03fe09026e20a78965942176641ebb2') {
    throw new Error('Catalog identity mismatch');
  }
  registerActionCatalog(JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(catalogBytes)));
} catch {
  catalogStatus.textContent = 'Action labels could not be loaded. You can still preview your shortcut.';
  catalogStatus.hidden = false;
} finally {
  clearTimeout(catalogDeadline);
  startupControls.forEach(control => { control.disabled = false; });
}
const createPreview = () => new ShortcutPreview({
  selector: '#shortcut-preview', data: emptyDocument(),
  name: displayedName, header: true, meta: true, variables: true,
});
let preview = createPreview();

function startRequest(message) {
  generation += 1;
  requestController?.abort();
  requestController = undefined;
  preview.cancelLoad();
  status.textContent = message;
  status.setAttribute('aria-busy', 'true');
  errorOutput.hidden = true;
  errorOutput.textContent = '';
  return generation;
}

function finishRequest(id, message, error = '') {
  if (id !== generation) return;
  status.removeAttribute('aria-busy');
  status.textContent = message;
  errorOutput.textContent = error;
  errorOutput.hidden = !error;
}

function loadedMessage(name) {
  const count = preview.data.WFWorkflowActions?.length ?? 0;
  return `${name} — ${count} ${count === 1 ? 'action' : 'actions'} loaded.`;
}

async function bytes(url, signal) {
  const response = await fetch(new URL(url, import.meta.url), {signal});
  if (!response.ok) throw new Error('Example resource unavailable');
  return response.arrayBuffer();
}

async function digest(buffer) {
  const value = await crypto.subtle.digest('SHA-256', buffer);
  return Array.from(new Uint8Array(value), byte => byte.toString(16).padStart(2, '0')).join('');
}

async function loadExample() {
  const id = startRequest('Loading example…');
  const controller = new AbortController();
  requestController = controller;
  try {
    const [manifestBytes, sourceBytes, shortcutBytes] = await Promise.all([
      bytes('./sample-provenance.json', controller.signal),
      bytes('./sample.cherri', controller.signal),
      bytes('./sample.shortcut', controller.signal),
    ]);
    const manifest = JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(manifestBytes));
    if (manifest.schema !== 'cherri-site-preview-sample/1' || manifest.dialect !== 'v2' ||
        typeof manifest.name !== 'string' || !Number.isInteger(manifest.actionCount) ||
        await digest(sourceBytes) !== manifest.sourceSHA256 ||
        await digest(shortcutBytes) !== manifest.shortcutSHA256) {
      throw new Error('Example source/output identity mismatch');
    }
    const source = new TextDecoder('utf-8', {fatal: true}).decode(sourceBytes);
    if (id !== generation) return;
    preview.name = manifest.name;
    preview.load(shortcutBytes);
    displayedName = manifest.name;
    sourceCode.textContent = source;
    sourcePanel.hidden = false;
    fileInput.value = '';
    finishRequest(id, loadedMessage(displayedName));
  } catch (error) {
    if (id !== generation) return;
    preview.name = displayedName;
    finishRequest(id, '', 'The example could not be loaded. You can still open a local file.');
  } finally {
    if (id === generation) requestController = undefined;
  }
}

async function openFile(file) {
  const id = startRequest(`Opening ${file.name}…`);
  preview.name = file.name;
  try {
    const applied = await preview.loadFile(file);
    if (!applied || id !== generation) return;
    displayedName = file.name;
    sourcePanel.hidden = true;
    sourcePanel.open = false;
    sourceCode.textContent = '';
    finishRequest(id, loadedMessage(displayedName));
  } catch (error) {
    if (id !== generation) return;
    preview.name = displayedName;
    finishRequest(id, '', 'This file could not be read. Choose an unsigned Shortcut, XML or binary plist, or JSON file.');
  }
}

fileInput.addEventListener('change', () => {
  const file = fileInput.files?.[0];
  if (file) void openFile(file);
});
exampleButton.addEventListener('click', () => { void loadExample(); });
clearButton.addEventListener('click', () => {
  const id = startRequest('');
  preview.destroy();
  displayedName = 'Shortcut';
  preview = createPreview();
  fileInput.value = '';
  sourcePanel.hidden = true;
  sourcePanel.open = false;
  sourceCode.textContent = '';
  finishRequest(id, 'Preview cleared. Open a file or load the example.');
});
directionInput.addEventListener('change', () => {
  target.dir = directionInput.value;
});
window.addEventListener('pagehide', event => {
  generation += 1;
  requestController?.abort();
  preview.cancelLoad();
  // A page retained in the browser's back/forward cache keeps its live mount.
  // A discarded document releases the original renderer's ownership.
  if (!event.persisted) preview.destroy();
  status.removeAttribute('aria-busy');
  status.textContent = loadedMessage(displayedName);
});

void loadExample();
