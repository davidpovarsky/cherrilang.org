import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {createServer} from 'node:http';
import {readFile, mkdir, writeFile, stat} from 'node:fs/promises';
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {resolve, relative, extname, dirname, sep} from 'node:path';
import {fileURLToPath} from 'node:url';

// New website-only layout qualification for the accepted immutable package.
// The original eight consumer and three descriptor cases are not replayed.
const root = resolve(process.env.PREVIEW_SITE_ROOT ?? process.cwd());
const output = resolve(process.env.PREVIEW_EVIDENCE);
const require = createRequire(import.meta.url);
const {chromium} = require(process.env.PLAYWRIGHT_MODULE ?? 'playwright');
const sha = data => createHash('sha256').update(data).digest('hex');
const controller = readFileSync(resolve(root, 'assets/shortcut-preview/preview.js'), 'utf8');
const moduleMatch = controller.match(/from '(\.\.\/vendor\/preview-shortcut\/[^']+\/main\.mjs)'/);
assert.ok(moduleMatch, 'Read the actual current website module import');
const modulePath = relative(root, resolve(root, 'assets/shortcut-preview', moduleMatch[1]));
const vendor = dirname(modulePath);
const html = readFileSync(resolve(root, 'assets/shortcut-preview/index.html'), 'utf8');
assert.ok(html.includes('href="../' + relative('assets', vendor) + '/main.css"'),
  'The actual stylesheet and module must use the same immutable package');
const fixturePath = 'scripts/fixtures/preview-catalog-shortcuts.shortcut';
const derivedPath = 'scripts/fixtures/preview-header-unknown.json';
const catalogPath = 'assets/vendor/preview-shortcut/6e346d0e/catalog.original.json';
const fixture = readFileSync(resolve(root, fixturePath));
const derived = JSON.parse(readFileSync(resolve(root, derivedPath)));
assert.equal(sha(fixture), '84831bc62c41080b440e16615884cdacf65dd2451ef76568d79a510c83cab52a');
assert.equal(derived.schema, 'cherri-site-synthetic-header-controls/1');
assert.equal(derived.originalFixtureSHA256, sha(fixture));
assert.equal(derived.document.WFWorkflowActions.length, 7);
assert.equal(sha(readFileSync(resolve(root, catalogPath))),
  '40bae346ab7046010dd13c1974e5950304a2ac6d5245e1d5bb3c2f1d5b28bc14');
const sourcePaths = [
  'assets/shortcut-preview/index.html', 'assets/shortcut-preview/preview.js',
  'assets/shortcut-preview/preview.css', 'assets/shortcut-preview/sample.cherri',
  'assets/shortcut-preview/sample.shortcut', 'assets/shortcut-preview/sample-provenance.json',
  modulePath, vendor + '/main.css', vendor + '/LICENSE', vendor + '/provenance.json',
  catalogPath, fixturePath, derivedPath, 'scripts/test_preview_consumer.mjs',
  'scripts/test_preview_descriptors.mjs', 'scripts/test_preview_header_wrap.mjs',
];
const pins = () => Object.fromEntries(sourcePaths.map(path => [path, sha(readFileSync(resolve(root, path)))]));
const git = (...args) => execFileSync('git', args, {cwd: root, encoding: 'utf8'}).trim();
await mkdir(output);
const result = {
  schema: 'cherri-site-preview-header-adoption/1', startedUTC: new Date().toISOString(),
  sourceCommit: git('rev-parse', 'HEAD'), sourceStatus: git('status', '--porcelain'),
  actualVendorPath: vendor, inputsBefore: pins(), testSHA256: sha(readFileSync(fileURLToPath(import.meta.url))),
  cases: [], pageErrors: [], consoleErrors: [], requests: [], responses: [],
  rendererComponentTestsRun: 0, originalWebsiteCasesRun: 0, descriptorWebsiteCasesRun: 0,
  compilerInvocations: 0, nativeRuntimeInvocations: 0, sitePublished: false, status: 'INCOMPLETE',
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
    response.writeHead(200, {'Content-Type': (mime[extname(path)] ?? 'application/octet-stream') + '; charset=utf-8',
      'Cache-Control': 'no-store'});
    response.end(await readFile(path));
  } catch {response.writeHead(404); response.end('Not found');}
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const origin = 'http://127.0.0.1:' + server.address().port;
const url = origin + base + 'assets/shortcut-preview/index.html';
const cases = [
  {name: 'header/site-original-390-rtl', width: 390, direction: 'rtl'},
  {name: 'header/site-original-320-ltr', width: 320, direction: 'ltr'},
  {name: 'header/site-opaque-320-rtl', width: 320, direction: 'rtl', opaque: true},
];
let browser;
try {
  browser = await chromium.launch({headless: true, executablePath: process.env.CHROMIUM_EXECUTABLE || undefined});
  result.browserVersion = browser.version();
  for (const spec of cases) {
    const row = {name: spec.name, startedUTC: new Date().toISOString(), status: 'INCOMPLETE'};
    result.cases.push(row);
    const context = await browser.newContext({viewport: {width: spec.width, height: 844}, hasTouch: true});
    const page = await context.newPage();
    page.setDefaultTimeout(5000);
    page.on('pageerror', error => result.pageErrors.push({case: spec.name, message: error.message}));
    page.on('console', message => {if (message.type() === 'error') result.consoleErrors.push({case: spec.name, message: message.text()});});
    page.on('request', request => result.requests.push({case: spec.name, method: request.method(), url: request.url()}));
    page.on('response', response => result.responses.push({case: spec.name, status: response.status(), url: response.url()}));
    try {
      await page.goto(url, {waitUntil: 'load'});
      await page.waitForFunction(() => document.querySelector('#preview-status').textContent.endsWith('actions loaded.'));
      await page.getByLabel('Text direction', {exact: true}).selectOption(spec.direction);
      const name = spec.opaque ? 'Unknown header values.json' : 'כותרת קיצורים.plist';
      const buffer = spec.opaque ? Buffer.from(JSON.stringify(derived.document)) : fixture;
      row.uploadSHA256 = sha(buffer);
      await page.locator('#shortcut-file').setInputFiles({name, mimeType: 'application/octet-stream', buffer});
      await page.waitForFunction(name => document.querySelector('#preview-status').textContent === name + ' — 7 actions loaded.', name);
      assert.equal(await page.locator('#shortcut-preview .card[data-action-index]').count(), 7);
      assert.equal(await page.locator('#preview-error').isVisible(), false);
      assert.equal(await page.locator('#catalog-status').isVisible(), false);
      assert.equal(await page.locator('#shortcut-input').count(), 1);
      if (spec.opaque) {
        assert.equal(await page.locator('#shortcut-input .action-header .sp-value').first().textContent(), derived.unknownInput);
        assert.equal(await page.locator('#shortcut-input .action-header .sp-value').nth(1).textContent(), derived.unknownWorkflow);
        assert.equal(await page.locator('#shortcut-input em').count(), 0);
      }
      row.geometry = await page.locator('#shortcut-input .action-header .item-title').evaluate(title => {
        const box = title.getBoundingClientRect();
        const card = title.closest('.card').getBoundingClientRect();
        const walker = document.createTreeWalker(title, NodeFilter.SHOW_TEXT);
        const rows = [];
        while (walker.nextNode()) {
          const node = walker.currentNode;
          if (!node.nodeValue.trim()) continue;
          const range = document.createRange();
          range.selectNodeContents(node);
          const rects = [...range.getClientRects()].filter(r => r.width > 0 && r.height > 0)
            .map(r => ({left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height}));
          rows.push({text: node.nodeValue, rects});
        }
        const clipped = rows.flatMap(row => row.rects
          .filter(r => r.left < box.left - 1 || r.right > box.right + 1 || r.top < box.top - 1 || r.bottom > box.bottom + 1)
          .map(rect => ({text: row.text, rect})));
        return {direction: getComputedStyle(title).direction, previewDirection: document.querySelector('#shortcut-preview').dir,
          title: {left: box.left, right: box.right, top: box.top, bottom: box.bottom, width: box.width, height: box.height},
          card: {left: card.left, right: card.right, width: card.width}, rows, clipped,
          whiteSpace: getComputedStyle(title).whiteSpace, documentWidth: document.documentElement.clientWidth,
          documentScrollWidth: document.documentElement.scrollWidth};
      });
      row.visibleHeader = await page.locator('#shortcut-input .action-header').textContent();
      await page.screenshot({path: resolve(output, 'site-header-' + spec.width + '-' + spec.direction + (spec.opaque ? '-opaque' : '') + '.png'),
        fullPage: true});
      assert.equal(row.geometry.previewDirection, spec.direction);
      assert.equal(row.geometry.direction, spec.direction);
      assert.ok(row.geometry.rows.length >= 4, 'Expected actual header text nodes');
      assert.ok(row.geometry.title.left >= row.geometry.card.left - 1 && row.geometry.title.right <= row.geometry.card.right + 1,
        'Header title escapes its card');
      assert.equal(row.geometry.clipped.length, 0, 'Header text outside its visible title box: ' + JSON.stringify(row.geometry.clipped));
      assert.ok(row.geometry.documentScrollWidth <= row.geometry.documentWidth + 1, 'Document horizontally overflows');
      assert.equal(result.pageErrors.filter(e => e.case === spec.name).length, 0);
      assert.equal(result.consoleErrors.filter(e => e.case === spec.name).length, 0);
      row.status = 'PASS';
    } catch (error) {
      row.status = 'FAIL'; row.error = error.stack ?? String(error);
      if (!row.geometry) await page.screenshot({path: resolve(output, 'failed-' + result.cases.length + '.png'), fullPage: true}).catch(() => {});
    } finally {
      row.completedUTC = new Date().toISOString();
      await context.close();
    }
  }
  assert.equal(result.cases.length, 3);
  assert.equal(result.pageErrors.length, 0);
  assert.equal(result.consoleErrors.length, 0);
  assert.ok(result.requests.every(r => r.method === 'GET' && new URL(r.url).origin === origin), 'Unexpected network request');
  assert.ok(result.responses.every(r => r.status === 200), 'Unexpected resource response');
  for (const spec of cases) {
    for (const filename of ['main.mjs', 'main.css']) {
      assert.ok(result.responses.some(r => r.case === spec.name && r.url === origin + base + vendor + '/' + filename && r.status === 200),
        'Actual website did not load its declared ' + filename);
    }
  }
  result.status = result.cases.every(c => c.status === 'PASS') ? 'PASS' : 'FAIL';
} catch (error) {result.status = 'FAIL'; result.error = error.stack ?? String(error);}
finally {
  if (browser) await browser.close();
  await new Promise(resolve => server.close(resolve));
  result.inputsAfter = pins();
  result.inputsUnchanged = JSON.stringify(result.inputsBefore) === JSON.stringify(result.inputsAfter);
  if (!result.inputsUnchanged) result.status = 'FAIL';
  result.completedUTC = new Date().toISOString();
  await writeFile(resolve(output, 'result.original.json'), JSON.stringify(result, null, 2) + '\n');
  console.log(JSON.stringify({status: result.status, cases: result.cases.map(c => ({name: c.name, status: c.status, clipped: c.geometry?.clipped.length})),
    inputsUnchanged: result.inputsUnchanged, pageErrors: result.pageErrors.length, consoleErrors: result.consoleErrors.length,
    resultSHA256: sha(readFileSync(resolve(output, 'result.original.json')))}));
  if (result.status !== 'PASS') process.exitCode = 1;
}
