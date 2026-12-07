import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {createServer} from 'node:http';
import {readFile, mkdir, writeFile, stat} from 'node:fs/promises';
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {resolve, relative, extname, dirname, sep} from 'node:path';
import {fileURLToPath} from 'node:url';

// New website adoption boundaries for the already qualified packed descriptor
// renderer. The original eight-case consumer driver remains byte-identical.
const root = resolve(process.env.PREVIEW_SITE_ROOT ?? process.cwd());
const output = resolve(process.env.PREVIEW_EVIDENCE);
const require = createRequire(import.meta.url);
const {chromium} = require(process.env.PLAYWRIGHT_MODULE ?? 'playwright');
const sha = data => createHash('sha256').update(data).digest('hex');
const controller = readFileSync(resolve(root, 'assets/shortcut-preview/preview.js'), 'utf8');
const moduleMatch = controller.match(/from '(\.\.\/vendor\/preview-shortcut\/[^']+\/main\.mjs)'/);
assert.ok(moduleMatch, 'Use the actual current site import');
const modulePath = relative(root, resolve(root, 'assets/shortcut-preview', moduleMatch[1]));
const vendor = dirname(modulePath);
const catalogPath = 'assets/vendor/preview-shortcut/6e346d0e/catalog.original.json';
const fixturePath = 'scripts/fixtures/preview-catalog-shortcuts.shortcut';
const derivedPath = 'scripts/fixtures/preview-descriptor-unknown.json';
const fixture = readFileSync(resolve(root, fixturePath));
const derived = JSON.parse(readFileSync(resolve(root, derivedPath)));
assert.equal(derived.schema, 'cherri-site-synthetic-descriptor-controls/1');
assert.equal(sha(fixture), derived.originalFixtureSHA256);
assert.equal(sha(readFileSync(resolve(root, catalogPath))), '40bae346ab7046010dd13c1974e5950304a2ac6d5245e1d5bb3c2f1d5b28bc14');
const sourcePaths = [
  'assets/shortcut-preview/index.html', 'assets/shortcut-preview/preview.js',
  'assets/shortcut-preview/preview.css', 'assets/shortcut-preview/sample.cherri',
  'assets/shortcut-preview/sample.shortcut', 'assets/shortcut-preview/sample-provenance.json',
  modulePath, vendor+'/main.css', vendor+'/LICENSE', vendor+'/provenance.json',
  catalogPath, fixturePath, derivedPath, 'scripts/test_preview_consumer.mjs',
  'scripts/test_preview_descriptors.mjs',
];
const pins = () => Object.fromEntries(sourcePaths.map(path => [path, sha(readFileSync(resolve(root, path)))]));
const git = (...args) => execFileSync('git', args, {cwd: root, encoding: 'utf8'}).trim();
await mkdir(output);
const result = {
  schema: 'cherri-site-preview-descriptor-adoption/1', startedUTC: new Date().toISOString(),
  sourceCommit: git('rev-parse', 'HEAD'), sourceStatus: git('status', '--porcelain'),
  actualVendorPath: vendor, inputsBefore: pins(), testSHA256: sha(readFileSync(fileURLToPath(import.meta.url))),
  cases: [], pageErrors: [], consoleErrors: [], requests: [],
  rendererComponentTestsRun: 0, originalWebsiteCasesRun: 0, compilerInvocations: 0,
  nativeRuntimeInvocations: 0, sitePublished: false, status: 'INCOMPLETE',
};
const base = '/cherrilang.org/';
const mime = {'.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript',
  '.css': 'text/css', '.json': 'application/json', '.cherri': 'text/plain', '.shortcut': 'application/octet-stream'};
const server = createServer(async (request, response) => {
  try {
    const pathname = new URL(request.url, 'http://localhost').pathname;
    assert.equal(request.method, 'GET');
    assert.ok(pathname.startsWith(base));
    const path = resolve(root, decodeURIComponent(pathname.slice(base.length)));
    const rel = relative(root, path);
    assert.ok(rel && !rel.startsWith('..' + sep) && rel !== '..');
    assert.ok((await stat(path)).isFile());
    response.writeHead(200, {'Content-Type': (mime[extname(path)] ?? 'application/octet-stream') + '; charset=utf-8', 'Cache-Control': 'no-store'});
    response.end(await readFile(path));
  } catch {response.writeHead(404); response.end('Not found');}
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const origin = 'http://127.0.0.1:'+server.address().port;
const url = origin + base + 'assets/shortcut-preview/index.html';
const cards = page => page.locator('#shortcut-preview .card[data-action-index]');
const disclosure = page => page.locator('#shortcut-preview .sp-app-intent-disclosure');
async function open(page) {
  await page.goto(url, {waitUntil: 'load'});
  await page.waitForFunction(() => document.querySelector('#preview-status').textContent.endsWith('actions loaded.'));
}
async function upload(page, name, buffer, count) {
  await page.locator('#shortcut-file').setInputFiles({name, mimeType: 'application/octet-stream', buffer});
  await page.waitForFunction(({name,count}) => document.querySelector('#preview-status').textContent === name+' — '+count+' actions loaded.', {name,count});
  assert.equal(await cards(page).count(), count);
  assert.equal(await page.locator('#preview-error').isVisible(), false);
}
const cases = [
  ['descriptor/site-file-rtl-disclosure-details-and-remount', async (page, record) => {
    await page.setViewportSize({width: 390, height: 844});
    await open(page);
    await page.getByLabel('Text direction', {exact: true}).selectOption('rtl');
    await upload(page, 'פעולות קיצורים.plist', fixture, 7);
    assert.equal(await disclosure(page).count(), 7);
    assert.equal(await page.locator('#shortcut-preview .sp-app-intent-disclosure[open]').count(), 0);
    assert.equal(await page.locator('#catalog-status').isVisible(), false);
    const first = disclosure(page).first();
    const summary = first.locator(':scope > summary');
    await summary.tap();
    assert.equal(await first.locator('ul').isVisible(), true);
    for (const value of Object.values(derived.originalDescriptor)) assert.ok((await first.textContent()).includes(value));
    await summary.focus();
    await page.keyboard.press('Enter');
    assert.equal(await first.getAttribute('open'), null);
    await page.locator('#shortcut-preview .sp-open-details').tap();
    await page.locator('#shortcut-preview .sp-modal [data-outline-inspect="0"]').tap();
    const panel = page.locator('#shortcut-preview .sp-modal .sp-action-parameters');
    const path = '/WFWorkflowActions/0/WFWorkflowActionParameters/AppIntentDescriptor';
    await panel.locator('[data-parameter-path="'+path+'"] > details > summary').tap();
    record.descriptorFields = {};
    for (const [key, value] of Object.entries(derived.originalDescriptor)) {
      const actual = await panel.locator('[data-parameter-path="'+path+'/'+key+'"] .sp-parameter-value').first().textContent();
      assert.equal(actual, JSON.stringify(value));
      record.descriptorFields[key] = actual;
    }
    await page.locator('#shortcut-preview .sp-close-details').tap();
    await page.getByRole('button', {name: 'Clear', exact: true}).click();
    assert.equal(await cards(page).count(), 0);
    await upload(page, 'Reloaded descriptors.plist', fixture, 7);
    assert.equal(await disclosure(page).count(), 7);
    assert.equal(await page.locator('#shortcut-preview .sp-app-intent-disclosure[open]').count(), 0);
    record.layout = await page.evaluate(() => ({width: innerWidth, scrollWidth: document.documentElement.scrollWidth,
      direction: document.querySelector('#shortcut-preview').dir}));
    assert.equal(record.layout.direction, 'rtl');
    assert.ok(record.layout.scrollWidth <= record.layout.width + 1, JSON.stringify(record.layout));
    await page.screenshot({path: resolve(output, 'site-descriptors-mobile-rtl.png'), fullPage: true});
  }],
  ['descriptor/site-unknown-local-data-remains-expanded', async (page, record) => {
    await page.setViewportSize({width: 390, height: 844});
    await open(page);
    await page.getByLabel('Text direction', {exact: true}).selectOption('rtl');
    await upload(page, 'Unknown descriptor data.json', Buffer.from(JSON.stringify(derived.document)), 2);
    assert.equal(await disclosure(page).count(), 0);
    const texts = await cards(page).allTextContents();
    assert.ok(texts[0].includes(JSON.stringify(derived.unknownMarker).slice(1, -1)));
    assert.ok(texts[0].includes('"zero": 0'));
    assert.ok(texts[1].includes(derived.changedName));
    assert.equal(await page.locator('#untrusted-descriptor').count(), 0);
    record.visibleUnknownData = texts;
    record.layout = await page.evaluate(() => ({width: innerWidth, scrollWidth: document.documentElement.scrollWidth}));
    assert.ok(record.layout.scrollWidth <= record.layout.width + 1, JSON.stringify(record.layout));
    await page.screenshot({path: resolve(output, 'site-unknown-descriptors-mobile-rtl.png'), fullPage: true});
  }],
  ['descriptor/site-refused-catalog-keeps-original-values-visible', async (page, record) => {
    await page.route('**/catalog.original.json', route => route.fulfill({status: 200, contentType: 'application/json',
      body: JSON.stringify({ok: true, version: '2', count: 0, actions: []})}));
    await open(page);
    await upload(page, 'Descriptors without trusted labels.plist', fixture, 7);
    assert.equal(await disclosure(page).count(), 0);
    assert.equal(await page.locator('#catalog-status').isVisible(), true);
    assert.equal(await page.locator('#catalog-status').textContent(),
      'Action labels could not be loaded. You can still preview your shortcut.');
    const first = cards(page).first();
    for (const value of Object.values(derived.originalDescriptor)) assert.ok((await first.textContent()).includes(value));
    assert.ok((await first.textContent()).includes('AppIntentDescriptor'));
    record.warning = await page.locator('#catalog-status').textContent();
    record.cards = await cards(page).count();
    await page.unroute('**/catalog.original.json');
  }],
];
const selected = process.env.PREVIEW_CASES ? JSON.parse(process.env.PREVIEW_CASES) : cases.map(([name]) => name);
assert.ok(Array.isArray(selected) && selected.length && new Set(selected).size === selected.length);
assert.ok(selected.every(name => cases.some(([candidate]) => candidate === name)));
result.selectedCases = selected;
let browser;
try {
  browser = await chromium.launch({headless: true, executablePath: process.env.CHROMIUM_EXECUTABLE || undefined});
  result.browserVersion = browser.version();
  for (const [name, run] of cases.filter(([name]) => selected.includes(name))) {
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
      assert.equal(result.pageErrors.filter(row => row.case === name).length, 0);
      assert.equal(result.consoleErrors.filter(row => row.case === name).length, 0);
      record.status = 'PASS';
    } catch (error) {
      record.status = 'FAIL'; record.error = error.stack;
      await page.screenshot({path: resolve(output, 'failed-'+result.cases.length+'.png'), fullPage: true}).catch(() => {});
    } finally {
      record.completedUTC = new Date().toISOString();
      await context.close();
    }
  }
  assert.ok(result.requests.every(request => request.method === 'GET' && new URL(request.url).origin === origin));
  result.status = result.cases.every(row => row.status === 'PASS') && !result.pageErrors.length && !result.consoleErrors.length ? 'PASS' : 'FAIL';
} catch (error) {result.status = 'FAIL'; result.error = error.stack;}
finally {
  if (browser) await browser.close();
  await new Promise(resolve => server.close(resolve));
  result.inputsAfter = pins();
  result.inputsUnchanged = JSON.stringify(result.inputsBefore) === JSON.stringify(result.inputsAfter);
  if (!result.inputsUnchanged) result.status = 'FAIL';
  result.completedUTC = new Date().toISOString();
  await writeFile(resolve(output, 'result.original.json'), JSON.stringify(result, null, 2) + '\n');
  console.log(JSON.stringify({status: result.status, cases: result.cases.map(({name,status,error}) => ({name,status,error})),
    inputsUnchanged: result.inputsUnchanged, pageErrors: result.pageErrors, consoleErrors: result.consoleErrors,
    resultSHA256: sha(readFileSync(resolve(output, 'result.original.json')))}));
  if (result.status !== 'PASS') process.exitCode = 1;
}
