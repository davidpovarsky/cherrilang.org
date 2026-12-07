import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {createServer} from 'node:http';
import {readFile, mkdir, writeFile, stat} from 'node:fs/promises';
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {resolve, relative, extname, sep} from 'node:path';
import {fileURLToPath} from 'node:url';

// Qualify this website's actual file selector, source-bound sample and request
// ownership using the unchanged, previously accepted renderer package.
// This is not the renderer's component suite or an Apple runtime observation.
const root = resolve(process.env.PREVIEW_SITE_ROOT ?? process.cwd());
const output = resolve(process.env.PREVIEW_EVIDENCE ?? 'preview-consumer-evidence');
const binaryFixture = resolve(process.env.PREVIEW_BINARY_FIXTURE);
const require = createRequire(import.meta.url);
const {chromium} = require(process.env.PLAYWRIGHT_MODULE ?? 'playwright');
const sha = data => createHash('sha256').update(data).digest('hex');
const sourcePaths = [
  '_includes/header_custom.html', 'fork-language/preview.md',
  'assets/shortcut-preview/index.html', 'assets/shortcut-preview/preview.js',
  'assets/shortcut-preview/preview.css', 'assets/shortcut-preview/sample.cherri',
  'assets/shortcut-preview/sample.shortcut', 'assets/shortcut-preview/sample-provenance.json',
  'assets/vendor/preview-shortcut/6e346d0e/main.mjs',
  'assets/vendor/preview-shortcut/6e346d0e/main.css',
  'assets/vendor/preview-shortcut/6e346d0e/LICENSE',
  'assets/vendor/preview-shortcut/6e346d0e/provenance.json',
  'assets/vendor/preview-shortcut/6e346d0e/catalog.original.json',
  'scripts/fixtures/preview-catalog-shortcuts.shortcut',
  'scripts/test_preview_consumer.mjs',
];
const pins = () => Object.fromEntries(sourcePaths.map(path => [path, sha(readFileSync(resolve(root, path)))]));
const manifest = JSON.parse(readFileSync(resolve(root, 'assets/shortcut-preview/sample-provenance.json')));
const source = readFileSync(resolve(root, 'assets/shortcut-preview/sample.cherri'), 'utf8');
const binary = readFileSync(binaryFixture);
assert.equal(sha(Buffer.from(source)), manifest.sourceSHA256);
assert.equal(sha(readFileSync(resolve(root, 'assets/shortcut-preview/sample.shortcut'))), manifest.shortcutSHA256);
assert.equal(manifest.nativeRuntimeInvocations, 0);
const git = (...args) => execFileSync('git', args, {cwd: root, encoding: 'utf8'}).trim();
await mkdir(output);
const result = {
  schema: 'cherri-site-preview-browser/1', startedUTC: new Date().toISOString(),
  sourceCommit: git('rev-parse', 'HEAD'), sourceStatus: git('status', '--porcelain'),
  inputsBefore: pins(), binaryFixtureSHA256: sha(binary),
  testSHA256: sha(readFileSync(fileURLToPath(import.meta.url))),
  manifest, cases: [], pageErrors: [], consoleErrors: [], requests: [],
  nativeRuntimeInvocations: 0, rendererComponentTestsRun: 0, status: 'INCOMPLETE',
};
const base = '/cherrilang.org/';
const documentPath = base + 'assets/shortcut-preview/index.html';
const shortcutPath = base + 'assets/shortcut-preview/sample.shortcut';
const mime = {'.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript',
  '.css': 'text/css', '.json': 'application/json', '.cherri': 'text/plain', '.shortcut': 'application/octet-stream'};
let heldRequest;
let holdArrival;
let holdEnabled = false;
function releaseHeld() {
  holdEnabled = false;
  if (!heldRequest) return;
  const response = heldRequest;
  heldRequest = undefined;
  if (!response.destroyed) {
    response.writeHead(200, {'Content-Type': mime['.shortcut'], 'Cache-Control': 'no-store'});
    response.end(readFileSync(resolve(root, 'assets/shortcut-preview/sample.shortcut')));
  }
}
const server = createServer(async (request, response) => {
  const pathname = new URL(request.url, 'http://localhost').pathname;
  if (holdEnabled && pathname === shortcutPath) {
    heldRequest = response;
    holdArrival?.();
    return;
  }
  try {
    assert.equal(request.method, 'GET');
    assert.ok(pathname.startsWith(base));
    const path = resolve(root, decodeURIComponent(pathname.slice(base.length)));
    const rel = relative(root, path);
    assert.ok(rel && !rel.startsWith('..' + sep) && rel !== '..');
    assert.ok((await stat(path)).isFile());
    response.writeHead(200, {'Content-Type': (mime[extname(path)] ?? 'application/octet-stream') + '; charset=utf-8', 'Cache-Control': 'no-store'});
    response.end(await readFile(path));
  } catch {
    response.writeHead(404);
    response.end('Not found');
  }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const origin = `http://127.0.0.1:${server.address().port}`;
const url = origin + documentPath;
const settle = page => page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
const status = page => page.locator('#preview-status');
const cards = page => page.locator('#shortcut-preview .card[data-action-index]');
const input = page => page.locator('#shortcut-file');
const indices = page => cards(page).evaluateAll(nodes => nodes.map(node => Number(node.dataset.actionIndex)));
const expectedIndices = Array.from({length: manifest.actionCount}, (_, index) => index);
async function waitLoaded(page, name) {
  await page.waitForFunction(({name, count}) => document.querySelector('#preview-status').textContent === `${name} — ${count} actions loaded.`, {name, count: manifest.actionCount});
  assert.deepEqual(await indices(page), expectedIndices);
  assert.equal(await page.locator('#preview-error').isVisible(), false);
}
async function open(page) {
  await page.goto(url, {waitUntil: 'load'});
  await waitLoaded(page, manifest.name);
}
async function upload(page, name) {
  await input(page).setInputFiles({name, mimeType: 'application/octet-stream', buffer: binary});
  await waitLoaded(page, name);
}
async function beginHeldExample(page) {
  assert.equal(heldRequest, undefined);
  holdEnabled = true;
  let timeout;
  const arrived = new Promise((resolve, reject) => {
    holdArrival = () => {clearTimeout(timeout); resolve();};
    timeout = setTimeout(() => reject(new Error('Expected held HTTP sample request')), 4000);
  });
  await page.getByRole('button', {name: 'Load example', exact: true}).click();
  await arrived;
  holdArrival = undefined;
  assert.equal(await status(page).getAttribute('aria-busy'), 'true');
}
const caseDefinitions = [
  ['catalog/actual-site-cards-use-canonical-labels', async (page, record) => {
    await open(page);
    const fixture = readFileSync(resolve(root, 'scripts/fixtures/preview-catalog-shortcuts.shortcut'));
    await input(page).setInputFiles({name: 'Canonical Shortcuts actions.plist', mimeType: 'application/octet-stream', buffer: fixture});
    await page.waitForFunction(() => document.querySelector('#preview-status').textContent === 'Canonical Shortcuts actions.plist — 7 actions loaded.');
    record.titles = await page.locator('#shortcut-preview .card[data-action-index] .sp-action-title').allTextContents();
    assert.deepEqual(record.titles, ['Rename Shortcut', 'Add Shortcut to Home Screen', 'Change Shortcut Icon',
      'Get Shortcut Attributes', 'Set Shortcut Attributes', 'Move Shortcut', 'Open Folder']);
    assert.deepEqual(await indices(page), [0, 1, 2, 3, 4, 5, 6]);
    assert.equal(await page.locator('#catalog-status').isVisible(), false);
    await page.locator('#shortcut-preview .sp-open-details').click();
    assert.equal(await page.locator('#shortcut-preview .sp-modal').isVisible(), true);
    await page.locator('#shortcut-preview .sp-close-details').click();
    record.catalogRequests = result.requests.filter(request => request.case === record.name &&
      new URL(request.url).pathname.endsWith('/catalog.original.json')).length;
    assert.equal(record.catalogRequests, 1);
    await page.screenshot({path: resolve(output, 'canonical-catalog-site.png'), fullPage: true});
  }],
  ['catalog/altered-catalog-preserves-file-preview', async (page, record) => {
    await page.route('**/catalog.original.json', route => route.fulfill({status: 200, contentType: 'application/json',
      body: JSON.stringify({ok: true, version: '2', count: 0, actions: []})}));
    await open(page);
    assert.equal(await page.locator('#catalog-status').isVisible(), true);
    assert.equal(await page.locator('#catalog-status').textContent(),
      'Action labels could not be loaded. You can still preview your shortcut.');
    await upload(page, 'Local file with unavailable labels.plist');
    assert.deepEqual(await indices(page), expectedIndices);
    assert.equal(await input(page).isEnabled(), true);
    assert.equal(await page.getByRole('button', {name: 'Load example', exact: true}).isEnabled(), true);
    record.status = await status(page).textContent();
    await page.unroute('**/catalog.original.json');
  }],
  ['example/source-and-current-compiler-panels', async (page, record) => {
    await open(page);
    await page.locator('#example-source > summary').click();
    assert.equal(await page.locator('#example-code').textContent(), source);
    assert.match(await cards(page).allTextContents().then(x => x.join('\n')), /שלום Cherri/);
    assert.equal(await page.locator('#example-source a[download]').count(), 2);
    const details = page.locator('#shortcut-preview .sp-open-details');
    await details.click();
    assert.equal(await details.getAttribute('aria-expanded'), 'true');
    assert.equal(await page.locator('#shortcut-preview .sp-modal').isVisible(), true);
    await page.locator('#shortcut-preview .sp-close-details').click();
    const variables = page.locator('#shortcut-preview .sp-show-variables');
    await variables.focus();
    await page.keyboard.press('Enter');
    assert.equal(await variables.getAttribute('aria-expanded'), 'true');
    assert.equal(await page.locator('#shortcut-preview .sp-variables-container').isVisible(), true);
    await page.keyboard.press('Escape');
    assert.equal(await variables.getAttribute('aria-expanded'), 'false');
    assert.equal(await variables.evaluate(node => node === document.activeElement), true);
    record.indices = await indices(page);
    record.sourceSHA256 = sha(Buffer.from(await page.locator('#example-code').textContent()));
    const outputReference = page.locator('#shortcut-preview .card[data-action-index="3"] .sp-variable-value');
    assert.equal(await outputReference.locator(':scope > div:last-child').textContent(), 'Action Output');
    assert.equal(await page.locator('#shortcut-preview .card[data-action-index="4"] .sp-raw-value').count(), 0);
    await outputReference.click();
    record.inlineSourceIndex = await page.evaluate(() => document.activeElement.getAttribute('data-action-index'));
    assert.equal(record.inlineSourceIndex, '2');
    await page.screenshot({path: resolve(output, 'example-desktop.png'), fullPage: true});
  }],
  ['file/binary-selection-and-invalid-retention', async (page, record) => {
    await open(page);
    const name = 'הקיצור שלי <b>literal</b>.plist';
    await upload(page, name);
    assert.equal(await page.locator('#example-source').isVisible(), false);
    const before = await cards(page).allTextContents();
    await input(page).setInputFiles({name: '<img onerror=alert(1)>.json', mimeType: 'application/json', buffer: Buffer.from('{ invalid json')});
    await page.locator('#preview-error').waitFor({state: 'visible'});
    assert.deepEqual(await cards(page).allTextContents(), before);
    assert.deepEqual(await indices(page), expectedIndices);
    assert.equal(await page.locator('#preview-status img,#preview-status b').count(), 0);
    assert.equal(await status(page).getAttribute('aria-busy'), null);
    record.retainedIndices = await indices(page);
    record.error = await page.locator('#preview-error').textContent();
    await page.getByRole('button', {name: 'Load example', exact: true}).click();
    await waitLoaded(page, manifest.name);
    assert.equal(await page.locator('#example-source').isVisible(), true);
  }],
  ['ownership/selected-file-supersedes-pending-example', async (page, record) => {
    await open(page);
    await beginHeldExample(page);
    await upload(page, 'Selected after the example request.plist');
    releaseHeld();
    await settle(page);
    assert.equal(await status(page).textContent(), `Selected after the example request.plist — ${manifest.actionCount} actions loaded.`);
    assert.equal(await page.locator('#example-source').isVisible(), false);
    record.indices = await indices(page);
    record.status = await status(page).textContent();
  }],
  ['ownership/clear-cancels-pending-example-and-remounts', async (page, record) => {
    await open(page);
    await beginHeldExample(page);
    await page.getByRole('button', {name: 'Clear', exact: true}).click();
    releaseHeld();
    await settle(page);
    assert.equal(await cards(page).count(), 0);
    assert.equal(await status(page).textContent(), 'Preview cleared. Open a file or load the example.');
    assert.equal(await page.locator('#example-source').isVisible(), false);
    await upload(page, 'After clear.plist');
    assert.equal(await page.locator('#shortcut-preview > .sp-container').count(), 1);
    record.indices = await indices(page);
  }],
  ['mobile/rtl-touch-and-keyboard-controls', async (page, record) => {
    await page.setViewportSize({width: 390, height: 844});
    await open(page);
    await page.getByLabel('Text direction', {exact: true}).selectOption('rtl');
    assert.equal(await page.locator('#shortcut-preview').getAttribute('dir'), 'rtl');
    await page.locator('#shortcut-preview .sp-show-variables').tap();
    assert.equal(await page.locator('#shortcut-preview .sp-variables-container').isVisible(), true);
    await page.locator('#shortcut-preview .sp-close-variables').tap();
    await page.locator('#shortcut-preview .sp-open-details').tap();
    assert.equal(await page.locator('#shortcut-preview .sp-modal').isVisible(), true);
    await page.locator('#shortcut-preview .sp-close-details').tap();
    record.layout = await page.evaluate(() => ({width: innerWidth, scrollWidth: document.documentElement.scrollWidth,
      controls: [...document.querySelectorAll('.preview-toolbar button,.preview-toolbar input,.preview-toolbar select')].map(node => ({id: node.id, height: node.getBoundingClientRect().height}))}));
    assert.ok(record.layout.scrollWidth <= record.layout.width + 1, JSON.stringify(record.layout));
    assert.ok(record.layout.controls.every(node => node.height >= 44));
    await page.getByRole('button', {name: 'Clear', exact: true}).focus();
    await page.keyboard.press('Enter');
    assert.equal(await cards(page).count(), 0);
    await page.getByRole('button', {name: 'Load example', exact: true}).focus();
    await page.keyboard.press('Enter');
    await waitLoaded(page, manifest.name);
    await page.screenshot({path: resolve(output, 'example-mobile-rtl.png'), fullPage: true});
  }],
  ['source/tampered-example-preserves-selected-document', async (page, record) => {
    await open(page);
    await upload(page, 'Retained local document.plist');
    await page.route('**/sample.cherri', route => route.fulfill({status: 200, contentType: 'text/plain', body: 'Changed source without matching output'}));
    await page.getByRole('button', {name: 'Load example', exact: true}).click();
    await page.locator('#preview-error').waitFor({state: 'visible'});
    assert.deepEqual(await indices(page), expectedIndices);
    assert.equal(await page.locator('#example-source').isVisible(), false);
    assert.equal(await status(page).getAttribute('aria-busy'), null);
    record.error = await page.locator('#preview-error').textContent();
    await page.unroute('**/sample.cherri');
  }],
];
const selected = process.env.PREVIEW_CASES ? JSON.parse(process.env.PREVIEW_CASES) : caseDefinitions.map(([name]) => name);
assert.ok(Array.isArray(selected) && selected.length > 0 && new Set(selected).size === selected.length);
assert.ok(selected.every(name => caseDefinitions.some(([candidate]) => candidate === name)));
result.selectedCases = selected;
let browser;
try {
  browser = await chromium.launch({headless: true, executablePath: process.env.CHROMIUM_EXECUTABLE || undefined});
  result.browserVersion = browser.version();
  for (const [name, run] of caseDefinitions.filter(([name]) => selected.includes(name))) {
    const record = {name, startedUTC: new Date().toISOString(), status: 'INCOMPLETE'};
    result.cases.push(record);
    const context = await browser.newContext({viewport: {width: 1100, height: 900}, hasTouch: true});
    const page = await context.newPage();
    page.setDefaultTimeout(5000);
    page.on('pageerror', error => result.pageErrors.push({case: name, message: error.message}));
    page.on('console', message => {if (message.type() === 'error') result.consoleErrors.push({case: name, message: message.text()});});
    page.on('request', request => result.requests.push({case: name, method: request.method(), url: request.url()}));
    try {
      await run(page, record);
      assert.equal(result.pageErrors.filter(item => item.case === name).length, 0);
      assert.equal(result.consoleErrors.filter(item => item.case === name).length, 0);
      record.status = 'PASS';
    } catch (error) {
      record.status = 'FAIL';
      record.error = error.stack;
      record.visibleText = (await page.locator('body').innerText().catch(() => '')).slice(0, 20000);
      await page.screenshot({path: resolve(output, 'failed-case.png'), fullPage: true}).catch(() => {});
      throw error;
    } finally {
      record.completedUTC = new Date().toISOString();
      releaseHeld();
      await context.close();
    }
  }
  assert.ok(result.requests.every(request => request.method === 'GET' && new URL(request.url).origin === origin), 'Local file selection must not send uploads or external requests');
  result.status = 'PASS';
} catch (error) {
  result.status = 'FAIL';
  result.error = error.stack;
  process.exitCode = 1;
} finally {
  releaseHeld();
  if (browser) await browser.close();
  await new Promise(resolve => server.close(resolve));
  result.inputsAfter = pins();
  result.inputsUnchanged = JSON.stringify(result.inputsBefore) === JSON.stringify(result.inputsAfter);
  if (!result.inputsUnchanged) {result.status = 'FAIL'; process.exitCode = 1;}
  result.completedUTC = new Date().toISOString();
  await writeFile(resolve(output, 'result.original.json'), JSON.stringify(result, null, 2) + '\n');
  console.log(JSON.stringify({status: result.status, cases: result.cases.map(({name, status}) => ({name, status})),
    inputsUnchanged: result.inputsUnchanged, pageErrors: result.pageErrors, consoleErrors: result.consoleErrors,
    browserVersion: result.browserVersion, resultSHA256: sha(readFileSync(resolve(output, 'result.original.json')))}));
}
