import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {createServer} from 'node:http';
import {readFile, mkdir, writeFile, stat} from 'node:fs/promises';
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {resolve, relative, dirname, extname, sep} from 'node:path';
import {fileURLToPath} from 'node:url';

// Seven NEW Books/catalog722 integration cases. All accepted website
// and renderer component cases remain source-bound and are not replayed.
// Existing accepted unsigned compiler outputs are opened as local files;
// no Shortcut or Books action is invoked.
const root = resolve(process.env.PREVIEW_SITE_ROOT ?? process.cwd());
const output = resolve(process.env.PREVIEW_EVIDENCE);
const fixtureRoot = resolve(process.env.PREVIEW_FIXTURE_ROOT ?? resolve(root, 'scripts/fixtures/preview-catalog722'));
const expectationsPath = resolve(process.env.PREVIEW_EXPECTATIONS ?? resolve(fixtureRoot, 'expectations.json'));
const require = createRequire(import.meta.url);
const {chromium} = require(process.env.PLAYWRIGHT_MODULE ?? 'playwright');
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const expectationsBytes = readFileSync(expectationsPath);
const expectations = JSON.parse(expectationsBytes);
assert.equal(expectations.schema, 'cherri-site-native-catalog722-fixtures/1');
assert.equal(expectations.status, 'FROZEN_SOURCE_BOUND_EXPECTATIONS');
assert.match(expectations.compilerCommit, /^[a-f0-9]{40}$/);
assert.match(expectations.catalogSHA256, /^[a-f0-9]{64}$/);
const expectedCatalogPath = resolve(process.env.PREVIEW_EXPECTED_CATALOG ?? resolve(root, expectations.catalogPath));
const expectedCatalogBytes = readFileSync(expectedCatalogPath);
assert.equal(sha(expectedCatalogBytes), expectations.catalogSHA256);
const expectedCatalog = JSON.parse(expectedCatalogBytes);
assert.equal(expectedCatalog.ok, true);
assert.equal(expectedCatalog.version, '2');
assert.equal(expectedCatalog.count, 722);
assert.equal(expectedCatalog.actions.length, 722);
const controller = readFileSync(resolve(root, 'assets/shortcut-preview/preview.js'), 'utf8');
const moduleMatch = controller.match(/from '(\.\.\/vendor\/preview-shortcut\/[^']+\/main\.mjs)'/);
const catalogMatch = controller.match(/bytes\('(\.\.\/vendor\/preview-shortcut\/[^']+\/catalog\.original\.json)', catalogController\.signal\)/);
const digestMatch = controller.match(/digest\(catalogBytes\) !== '([a-f0-9]{64})'/);
assert.ok(moduleMatch && catalogMatch && digestMatch, 'Read the actual module and pinned catalog from the website controller');
const assetPath = value => relative(root, resolve(root, 'assets/shortcut-preview', value));
const modulePath = assetPath(moduleMatch[1]);
const vendor = dirname(modulePath);
const actualCatalogPath = assetPath(catalogMatch[1]);
const actualCatalogBytes = readFileSync(resolve(root, actualCatalogPath));
assert.equal(sha(actualCatalogBytes), digestMatch[1], 'Actual site source and declared digest must agree before either baseline or candidate');
const actualCatalog = JSON.parse(actualCatalogBytes);
assert.equal(actualCatalog.count, actualCatalog.actions.length);
assert.equal(sha(readFileSync(resolve(root, modulePath))), '8f0f038ee711a47ce7df73d2ce1b23d56e3dbde3b5f7eeb26e474af752f68415');
assert.equal(sha(readFileSync(resolve(root, vendor, 'main.css'))), '4956d69c4841ca160fd0842986e01024026b0b722749e3c64f6c7492ee0f24ec');
const oldDriverPins = {
  'scripts/test_preview_catalog719.mjs': 'f8a505c1cff86c6bfd00bcf7fae73af88ea7c4f6771daafa02e13e9c319acbc3',
  'scripts/test_preview_catalog717.mjs': '69d9fa13003ed43b9ed52cb030c8f453661d1152ba72ba62e2c9c24007d98db2',
  'scripts/test_preview_title_labels.mjs': 'e68b5edc61626ca6119e05e121f5c72dd7da0ce18d2ec2b28453fde256144cc2',
  'scripts/test_preview_consumer.mjs': 'f4021576e2d8472334ea991126220e2805d5c6e95570fa4a4c12851d7c92da5b',
  'scripts/test_preview_descriptors.mjs': 'b016ff13acc5b2933f9645e91a0297433dcb07a96a825ce947cbc336a8d483d0',
  'scripts/test_preview_header_wrap.mjs': '1f86a160088124ca11fec5913524e82ce759fa8797ad00066e963de4e8b836ea',
};
for (const [path, digest] of Object.entries(oldDriverPins)) assert.equal(sha(readFileSync(resolve(root, path))), digest);
const fixtureNames = ['setAudiobookSleepTimer-legacy', 'setAudiobookSleepTimer-v2',
  'changeBookTextSize-legacy', 'changeBookTextSize-v2',
  'openBookTableOfContents-legacy', 'openBookTableOfContents-v2'];
assert.deepEqual(Object.keys(expectations.fixtures).sort(), [...fixtureNames].sort());
const qualificationPath = resolve(fixtureRoot, expectations.qualificationPath);
const qualificationBytes = readFileSync(qualificationPath);
assert.equal(sha(qualificationBytes), expectations.qualificationSHA256);
const qualification = JSON.parse(qualificationBytes);
assert.equal(qualification.status, 'PASS');
assert.equal(qualification.catalogSHA256, expectations.catalogSHA256);
assert.equal(qualification.nativeCalls, 0);
assert.equal(qualification.sourceBaseCommit, expectations.originalSourceBaseCommit);
assert.equal(qualification.sourcePacketSHA256, expectations.originalSourcePacketSHA256);
const fixtures = Object.fromEntries(fixtureNames.map(family => {
  const spec = expectations.fixtures[family];
  const bytes = readFileSync(resolve(fixtureRoot, spec.path));
  assert.equal(sha(bytes), spec.sha256);
  assert.equal(sha(readFileSync(resolve(fixtureRoot, spec.sourcePath))), spec.sourceSHA256);
  assert.equal(spec.nativeRuntimeInvocations, 0);
  for (const card of spec.expectedCards) {
    // These literal fixture expectations were prepared from the accepted
    // original action definitions before the consumer was changed.
    const rows = expectedCatalog.actions.filter(action => action.shortcutIdentifier === card.identifier);
    assert.equal(rows.length, 1, 'New Books identifiers have one exact canonical contract: ' + card.identifier);
    assert.equal(rows[0].title, card.title);
    for (const label of card.labels) assert.ok(rows[0].parameters.some(parameter => parameter.name === label),
      'Expected label must be declared in the exact frozen catalog: ' + card.identifier + '/' + label);
  }
  return [family, {spec, bytes}];
}));
for (const {spec} of Object.values(fixtures)) {
  assert.ok(['legacy', 'v2'].includes(spec.dialect));
  assert.equal(spec.actionCount, spec.dialect === 'legacy' ? 1 : 2); // Original V2 final Nothing remains.
  assert.equal(spec.expectedCards.length, 1);
  assert.equal(spec.nativeSpecimenParityStatus, 'NEEDS_EVIDENCE');
  assert.equal(spec.appleRuntimeExecutedStatus, 'BLOCKED_DEVICE');
}
const sourcePaths = [
  'assets/shortcut-preview/index.html', 'assets/shortcut-preview/preview.js',
  'assets/shortcut-preview/preview.css', 'assets/shortcut-preview/sample.cherri',
  'assets/shortcut-preview/sample.shortcut', 'assets/shortcut-preview/sample-provenance.json',
  modulePath, vendor + '/main.css', vendor + '/LICENSE', vendor + '/provenance.json',
  actualCatalogPath, ...Object.keys(oldDriverPins),
];
const allInputs = [...sourcePaths.map(path => resolve(root, path)), expectationsPath, expectedCatalogPath, qualificationPath,
  ...Object.values(fixtures).flatMap(({spec}) => [resolve(fixtureRoot, spec.path), resolve(fixtureRoot, spec.sourcePath)]),
  fileURLToPath(import.meta.url)];
const pins = () => Object.fromEntries([...new Set(allInputs)].map(path => [path, sha(readFileSync(path))]));
const git = (...args) => execFileSync('git', args, {cwd: root, encoding: 'utf8'}).trim();
await mkdir(output);
const result = {
  schema: 'cherri-site-catalog722-adoption/1', startedUTC: new Date().toISOString(),
  sourceCommit: git('rev-parse', 'HEAD'), sourceStatus: git('status', '--porcelain'),
  compilerCommit: expectations.compilerCommit, expectedCatalogSHA256: expectations.catalogSHA256,
  actualCatalogSHA256: sha(actualCatalogBytes), actualCatalogCount: actualCatalog.count,
  actualCatalogPath, actualVendorPath: vendor, inputsBefore: pins(),
  fixtureQualification: 'Previously accepted unsigned compiler outputs; no current-S recompilation or native action execution claimed.',
  cases: [], pageErrors: [], consoleErrors: [], requests: [], responses: [],
  compilerInvocations: 0, nativeRuntimeInvocations: 0, rendererComponentTestsRun: 0,
  originalWebsiteCasesRun: 0, descriptorWebsiteCasesRun: 0, headerWebsiteCasesRun: 0,
  catalog717WebsiteCasesRun: 0, catalog719WebsiteCasesRun: 0, titleLabelWebsiteCasesRun: 0,
  sitePublished: false, status: 'INCOMPLETE',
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
const cards = page => page.locator('#shortcut-preview .card[data-action-index]');
async function open(page) {
  await page.goto(url, {waitUntil: 'load'});
  await page.waitForFunction(() => document.querySelector('#preview-status').textContent.endsWith('actions loaded.'));
}
async function upload(page, family) {
  const {spec, bytes} = fixtures[family];
  await page.locator('#shortcut-file').setInputFiles({name: spec.filename, mimeType: 'application/octet-stream', buffer: bytes});
  await page.waitForFunction(({name, count}) => document.querySelector('#preview-status').textContent === name + ' — ' + count + (count === 1 ? ' action loaded.' : ' actions loaded.'),
    {name: spec.filename, count: spec.actionCount});
  assert.equal(await cards(page).count(), spec.actionCount);
  assert.equal(await page.locator('#preview-error').isVisible(), false);
}
async function observeNewCards(page, family, record) {
  record.cards = [];
  for (const expected of fixtures[family].spec.expectedCards) {
    const card = page.locator('#shortcut-preview .card[data-action-index="' + expected.index + '"]');
    const observed = {
      index: expected.index,
      title: await card.locator('.sp-action-title').textContent(),
      labels: await card.locator('.item-inner > .item-title').evaluateAll(nodes =>
        nodes.filter(node => !node.closest('.action-header') && !node.closest('.sp-app-intent-disclosure'))
          .map(node => node.textContent)),
      disclosures: await card.locator('.sp-app-intent-disclosure').count(),
      expandedDisclosures: await card.locator('.sp-app-intent-disclosure[open]').count(),
    };
    record.cards.push(observed);
  }
  // Capture the actual baseline or candidate before any acceptance assertion.
  await page.screenshot({path: resolve(output, family + '-site.png'), fullPage: true});
  for (const expected of fixtures[family].spec.expectedCards) {
    const observed = record.cards.find(card => card.index === expected.index);
    assert.equal(observed.title, expected.title, family + ' action ' + expected.index + ' canonical title');
    assert.deepEqual(observed.labels, expected.labels, family + ' action ' + expected.index + ' native keys mapped to authored parameter labels');
    assert.equal(observed.disclosures, 1, 'Exact registered original descriptor uses the native details disclosure');
    assert.equal(observed.expandedDisclosures, 0, 'Recognized metadata begins collapsed');
  }
  assert.equal(await page.locator('#catalog-status').isVisible(), false);
  assert.equal(result.actualCatalogCount, 722);
  assert.equal(result.actualCatalogSHA256, expectations.catalogSHA256);
}
async function inspectOriginalDescriptor(page, family, record) {
  const expected = fixtures[family].spec.expectedCards[0];
  const disclosure = page.locator('#shortcut-preview .card[data-action-index="' + expected.index + '"] .sp-app-intent-disclosure');
  await disclosure.locator(':scope > summary').click();
  assert.equal(await disclosure.locator('ul').isVisible(), true);
  for (const value of Object.values(expected.descriptor)) assert.ok((await disclosure.textContent()).includes(value));
  await disclosure.locator(':scope > summary').focus();
  await page.keyboard.press('Enter');
  assert.equal(await disclosure.getAttribute('open'), null);
  await page.locator('#shortcut-preview .sp-open-details').click();
  await page.locator('#shortcut-preview .sp-modal [data-outline-inspect="' + expected.index + '"]').click();
  const panel = page.locator('#shortcut-preview .sp-modal .sp-action-parameters');
  const path = '/WFWorkflowActions/' + expected.index + '/WFWorkflowActionParameters/AppIntentDescriptor';
  await panel.locator('[data-parameter-path="' + path + '"] > details > summary').click();
  record.inspectedDescriptor = {};
  for (const [key, value] of Object.entries(expected.descriptor)) {
    const actual = await panel.locator('[data-parameter-path="' + path + '/' + key + '"] .sp-parameter-value').first().textContent();
    assert.equal(actual, JSON.stringify(value));
    record.inspectedDescriptor[key] = actual;
  }
  await page.locator('#shortcut-preview .sp-close-details').click();
}
const cases = [
  ...fixtureNames.map(family => ({name: 'catalog722/books-' + family,
    width: fixtures[family].spec.dialect === 'legacy' ? 1100 : 320,
    family, rtl: fixtures[family].spec.dialect === 'v2'})),
  {name: 'catalog722/changed-catalog-bytes-keep-original-books-data',
    width: 1100, family: 'setAudiobookSleepTimer-v2', tampered: true},
];
let browser;
try {
  browser = await chromium.launch({headless: true, executablePath: process.env.CHROMIUM_EXECUTABLE || undefined});
  result.browserVersion = browser.version();
  for (const spec of cases) {
    const record = {name: spec.name, startedUTC: new Date().toISOString(), status: 'INCOMPLETE'};
    result.cases.push(record);
    const context = await browser.newContext({viewport: {width: spec.width, height: 844}, hasTouch: true});
    const page = await context.newPage();
    page.setDefaultTimeout(5000);
    page.on('pageerror', error => result.pageErrors.push({case: spec.name, message: error.message}));
    page.on('console', message => {if (message.type() === 'error') result.consoleErrors.push({case: spec.name, message: message.text()});});
    page.on('request', request => result.requests.push({case: spec.name, method: request.method(), url: request.url()}));
    page.on('response', response => result.responses.push({case: spec.name, status: response.status(), url: response.url()}));
    try {
      if (spec.tampered) {
        const alteredBytes = Buffer.concat([actualCatalogBytes, Buffer.from('\n')]);
        assert.notEqual(sha(alteredBytes), sha(actualCatalogBytes));
        assert.deepEqual(JSON.parse(alteredBytes), actualCatalog);
        record.alteredCatalogSHA256 = sha(alteredBytes);
        await page.route('**/catalog.original.json', route => route.fulfill({status: 200, contentType: 'application/json', body: alteredBytes}));
      }
      await open(page);
      if (spec.rtl) await page.getByLabel('Text direction', {exact: true}).selectOption('rtl');
      await upload(page, spec.family);
      record.fixtureSHA256 = sha(fixtures[spec.family].bytes);
      if (spec.tampered) {
        assert.equal(await page.locator('#catalog-status').isVisible(), true);
        record.warning = await page.locator('#catalog-status').textContent();
        assert.equal(record.warning, 'Action labels could not be loaded. You can still preview your shortcut.');
        assert.equal(await page.locator('#shortcut-preview .sp-app-intent-disclosure').count(), 0);
        record.rawCards = [];
        for (const expected of fixtures[spec.family].spec.expectedCards) {
          const card = page.locator('#shortcut-preview .card[data-action-index="' + expected.index + '"]');
          const text = await card.textContent();
          assert.ok(text.includes('AppIntentDescriptor'));
          for (const value of Object.values(expected.descriptor)) assert.ok(text.includes(value));
          assert.notEqual(await card.locator('.sp-action-title').textContent(), expected.title);
          record.rawCards.push({index: expected.index, text});
        }
        assert.equal(await page.locator('#shortcut-file').isEnabled(), true);
        assert.equal(await page.locator('#load-example').isEnabled(), true);
        await page.screenshot({path: resolve(output, 'changed-catalog-books-site.png'), fullPage: true});
        await page.unroute('**/catalog.original.json');
      } else {
        await observeNewCards(page, spec.family, record);
        await inspectOriginalDescriptor(page, spec.family, record);
        record.direction = await page.locator('#shortcut-preview').getAttribute('dir');
        if (spec.rtl) assert.equal(record.direction, 'rtl');
      }
      assert.equal(result.pageErrors.filter(row => row.case === spec.name).length, 0);
      assert.equal(result.consoleErrors.filter(row => row.case === spec.name).length, 0);
      record.status = 'PASS';
    } catch (error) {
      record.status = 'FAIL'; record.error = error.stack ?? String(error);
      await page.screenshot({path: resolve(output, 'failed-' + result.cases.length + '.png'), fullPage: true}).catch(() => {});
    } finally {
      record.completedUTC = new Date().toISOString();
      await context.close();
    }
  }
  assert.equal(result.cases.length, 7);
  assert.ok(result.requests.every(r => r.method === 'GET' && new URL(r.url).origin === origin), 'No upload or external action request');
  assert.ok(result.responses.every(r => r.status === 200), 'Actual source resources must all load');
  for (const spec of cases) {
    for (const path of [modulePath, vendor + '/main.css', actualCatalogPath]) {
      assert.ok(result.responses.some(r => r.case === spec.name && r.url === origin + base + path && r.status === 200),
        'Actual website did not load its declared source resource: ' + path);
    }
  }
  result.status = result.cases.every(row => row.status === 'PASS') && !result.pageErrors.length && !result.consoleErrors.length ? 'PASS' : 'FAIL';
} catch (error) {result.status = 'FAIL'; result.error = error.stack ?? String(error);}
finally {
  if (browser) await browser.close();
  await new Promise(resolve => server.close(resolve));
  result.inputsAfter = pins();
  result.inputsUnchanged = JSON.stringify(result.inputsBefore) === JSON.stringify(result.inputsAfter);
  if (!result.inputsUnchanged) result.status = 'FAIL';
  result.completedUTC = new Date().toISOString();
  await writeFile(resolve(output, 'result.original.json'), JSON.stringify(result, null, 2) + '\n');
  console.log(JSON.stringify({status: result.status, cases: result.cases.map(({name,status,error}) => ({name,status,error})),
    inputsUnchanged: result.inputsUnchanged, actualCatalogCount: result.actualCatalogCount,
    resultSHA256: sha(readFileSync(resolve(output, 'result.original.json')))}));
  if (result.status !== 'PASS') process.exitCode = 1;
}