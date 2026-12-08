import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {createServer} from 'node:http';
import {readFile, mkdir, writeFile, stat} from 'node:fs/promises';
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {resolve, relative, extname, dirname, sep} from 'node:path';
import {fileURLToPath} from 'node:url';

// Three new website layout cases. Earlier component and website cases are not rerun.
const root = resolve(process.env.PREVIEW_SITE_ROOT ?? process.cwd());
const output = resolve(process.env.PREVIEW_EVIDENCE);
const require = createRequire(import.meta.url);
const {chromium} = require(process.env.PLAYWRIGHT_MODULE ?? 'playwright');
const sha = data => createHash('sha256').update(data).digest('hex');
const controller = readFileSync(resolve(root, 'assets/shortcut-preview/preview.js'), 'utf8');
const moduleMatch = controller.match(/from '(\.\.\/vendor\/preview-shortcut\/[^']+\/main\.mjs)'/);
assert.ok(moduleMatch, 'Read the actual website module import');
const modulePath = relative(root, resolve(root, 'assets/shortcut-preview', moduleMatch[1]));
const vendor = dirname(modulePath);
const html = readFileSync(resolve(root, 'assets/shortcut-preview/index.html'), 'utf8');
assert.ok(html.includes('href="../' + relative('assets', vendor) + '/main.css"'),
  'The actual module and stylesheet must use the same immutable package');
assert.equal(sha(readFileSync(resolve(root, modulePath))),
  '8f0f038ee711a47ce7df73d2ce1b23d56e3dbde3b5f7eeb26e474af752f68415',
  'The accepted renderer JavaScript must remain byte-identical');
const provenance = JSON.parse(readFileSync(resolve(root, vendor, 'provenance.json')));
assert.match(provenance.independentReviewSHA256 ?? '', /^[a-f0-9]{64}$/,
  'Independent component review must be recorded before a browser producer');
const catalogPath = 'assets/vendor/preview-shortcut/compiler-35e3669c/catalog.original.json';
assert.ok(controller.includes("'../vendor/preview-shortcut/compiler-35e3669c/catalog.original.json'"));
assert.ok(controller.includes("'281c01c2046f544c8604381110cdd4e3e03fe09026e20a78965942176641ebb2'"));
const catalogBytes = readFileSync(resolve(root, catalogPath));
assert.equal(sha(catalogBytes), '281c01c2046f544c8604381110cdd4e3e03fe09026e20a78965942176641ebb2');
const expectationPath = 'scripts/fixtures/preview-catalog717/expectations.json';
const expectations = JSON.parse(readFileSync(resolve(root, expectationPath)));
assert.equal(expectations.schema, 'cherri-site-native-catalog717-fixtures/1');
assert.equal(expectations.compilerCommit, '35e3669c0e984eca2cd7b5a0f299c9e6a9b02d39');
assert.equal(expectations.catalogSHA256, sha(catalogBytes));
const shortcutsPath = 'scripts/fixtures/preview-catalog-shortcuts.shortcut';
const voicePath = 'scripts/fixtures/preview-catalog717/voice/legacy.shortcut';
const shortcuts = readFileSync(resolve(root, shortcutsPath));
const voice = readFileSync(resolve(root, voicePath));
assert.equal(sha(shortcuts), '84831bc62c41080b440e16615884cdacf65dd2451ef76568d79a510c83cab52a');
assert.equal(sha(voice), 'e22741dab46745feeffb1c80149182a8f3c1d46b65faafee57495a7fc446aa2f');
const titles = ['Rename Shortcut', 'Add Shortcut to Home Screen', 'Change Shortcut Icon',
  'Get Shortcut Attributes', 'Set Shortcut Attributes', 'Move Shortcut', 'Open Folder'];
const labels = [['name', 'shortcut'], ['image', 'shortcut', 'title'], ['shortcut'],
  ['attribute', 'shortcut'], ['attribute', 'operation', 'shortcut', 'state'],
  ['folder', 'shortcuts'], ['target']];
const fixtures = {
  shortcuts: {bytes: shortcuts, filename: 'כותרות קיצורים.plist', actionCount: 7,
    expectedCards: titles.map((title, index) => ({index, title, labels: labels[index]}))},
  voice: {bytes: voice, ...expectations.fixtures.voice},
};
assert.equal(fixtures.voice.actionCount, 5);
assert.deepEqual(fixtures.voice.expectedCards.map(card => ({index: card.index, title: card.title, labels: card.labels})), [
  {index: 1, title: 'Open Voice Memos Folder', labels: ['folder']},
  {index: 2, title: 'Select Voice Memo', labels: ['recording']},
  {index: 3, title: 'Delete Voice Memos Folders', labels: ['folders']},
  {index: 4, title: 'Delete Voice Memos', labels: ['recordings']},
]);
const sourcePaths = [
  'assets/shortcut-preview/index.html', 'assets/shortcut-preview/preview.js',
  'assets/shortcut-preview/preview.css', 'assets/shortcut-preview/sample.cherri',
  'assets/shortcut-preview/sample.shortcut', 'assets/shortcut-preview/sample-provenance.json',
  modulePath, vendor + '/main.css', vendor + '/LICENSE', vendor + '/provenance.json',
  catalogPath, 'assets/vendor/preview-shortcut/compiler-35e3669c/provenance.json',
  shortcutsPath, voicePath, expectationPath,
  'scripts/fixtures/preview-catalog717/voice/legacy.cherri',
  'scripts/fixtures/preview-catalog717/voice/receipt.original.json',
  'scripts/test_preview_consumer.mjs', 'scripts/test_preview_descriptors.mjs',
  'scripts/test_preview_header_wrap.mjs', 'scripts/test_preview_catalog717.mjs',
];
const pins = () => Object.fromEntries(sourcePaths.map(path => [path, sha(readFileSync(resolve(root, path)))]));
const git = (...args) => execFileSync('git', args, {cwd: root, encoding: 'utf8'}).trim();
await mkdir(output);
const result = {
  schema: 'cherri-site-preview-title-label-adoption/1', startedUTC: new Date().toISOString(),
  sourceCommit: git('rev-parse', 'HEAD'), sourceStatus: git('status', '--porcelain'),
  actualVendorPath: vendor, actualCatalogSHA256: sha(catalogBytes),
  inputsBefore: pins(), testSHA256: sha(readFileSync(fileURLToPath(import.meta.url))),
  cases: [], pageErrors: [], consoleErrors: [], requests: [], responses: [],
  rendererComponentTestsRun: 0, originalWebsiteCasesRun: 0,
  compilerInvocations: 0, nativeRuntimeInvocations: 0, sitePublished: false, status: 'INCOMPLETE',
};
const base = '/cherrilang.org/';
const mime = {'.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript',
  '.css': 'text/css', '.json': 'application/json', '.cherri': 'text/plain',
  '.shortcut': 'application/octet-stream'};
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
  {name: 'title-label/site-shortcuts-320-ltr', width: 320, direction: 'ltr', family: 'shortcuts'},
  {name: 'title-label/site-shortcuts-320-rtl', width: 320, direction: 'rtl', family: 'shortcuts'},
  {name: 'title-label/site-voice-folder-labels-390-rtl', width: 390, direction: 'rtl', family: 'voice'},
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
      const fixture = fixtures[spec.family];
      await page.goto(url, {waitUntil: 'load'});
      await page.waitForFunction(() => document.querySelector('#preview-status').textContent.endsWith('actions loaded.'));
      await page.getByLabel('Text direction', {exact: true}).selectOption(spec.direction);
      row.uploadSHA256 = sha(fixture.bytes);
      await page.locator('#shortcut-file').setInputFiles({
        name: fixture.filename, mimeType: 'application/octet-stream', buffer: fixture.bytes,
      });
      await page.waitForFunction(({name, count}) =>
        document.querySelector('#preview-status').textContent === name + ' — ' + count + ' actions loaded.',
      {name: fixture.filename, count: fixture.actionCount});
      assert.equal(await page.locator('#shortcut-preview .card[data-action-index]').count(), fixture.actionCount);
      assert.equal(await page.locator('#preview-error').isVisible(), false);
      assert.equal(await page.locator('#catalog-status').isVisible(), false);
      await page.evaluate(() => document.fonts.ready);
      row.geometry = await page.evaluate(indices => {
        const boxes = [], cards = [];
        const plain = r => ({left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height});
        for (const index of indices) {
          const card = document.querySelector('#shortcut-preview .card[data-action-index="' + index + '"]');
          if (!card) throw new Error('Original card absent at ' + index);
          const cardBox = card.getBoundingClientRect();
          const header = card.querySelector('.action-header .item-title');
          if (!header) throw new Error('Original title wrapper absent at ' + index);
          const labels = [...card.querySelectorAll('.item-inner > .item-title')].filter(node =>
            !node.closest('.action-header') && !node.closest('details:not([open])') &&
            node.closest('[data-action-index]') === card && node.getClientRects().length > 0);
          cards.push({index, title: card.querySelector('.sp-action-title')?.textContent,
            labels: labels.map(node => node.textContent)});
          for (const [kind, nodes] of [['title', [header]], ['label', labels]]) {
            for (const node of nodes) {
              const box = node.getBoundingClientRect();
              const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT), texts = [];
              while (walker.nextNode()) {
                const text = walker.currentNode;
                if (!text.nodeValue.trim()) continue;
                const range = document.createRange();
                range.selectNodeContents(text);
                texts.push({text: text.nodeValue,
                  rects: [...range.getClientRects()].filter(r => r.width > 0 && r.height > 0).map(plain)});
              }
              const clipped = texts.flatMap(t => t.rects
                .filter(r => r.left < box.left - 1 || r.right > box.right + 1 ||
                  r.top < box.top - 1 || r.bottom > box.bottom + 1)
                .map(rect => ({text: t.text, rect})));
              boxes.push({kind, index, text: node.textContent, box: plain(box), card: plain(cardBox),
                texts, clipped, direction: getComputedStyle(node).direction,
                whiteSpace: getComputedStyle(node).whiteSpace,
                overflow: getComputedStyle(node).overflow, textOverflow: getComputedStyle(node).textOverflow});
            }
          }
        }
        return {previewDirection: document.querySelector('#shortcut-preview').dir, cards, boxes,
          clipped: boxes.flatMap(b => b.clipped.map(c => ({kind: b.kind, index: b.index, ...c}))),
          documentWidth: document.documentElement.clientWidth,
          documentScrollWidth: document.documentElement.scrollWidth};
      }, fixture.expectedCards.map(card => card.index));
      // Observe the original browser-native summaries separately from the title
      // direction checks: their dir="auto" English label remains LTR in RTL cards.
      row.disclosures = await page.evaluate(indices => {
        const plain = r => ({left: r.left, right: r.right, top: r.top, bottom: r.bottom,
          width: r.width, height: r.height});
        return indices.map(index => {
          const card = document.querySelector('#shortcut-preview .card[data-action-index="' + index + '"]');
          const disclosures = card?.querySelectorAll('details.sp-app-intent-disclosure') ?? [];
          if (disclosures.length !== 1) throw new Error('Expected one original disclosure at ' + index);
          const details = disclosures[0];
          const summaries = details.querySelectorAll(':scope > summary');
          if (summaries.length !== 1) throw new Error('Expected one direct native summary at ' + index);
          const summary = summaries[0], box = summary.getBoundingClientRect();
          const style = getComputedStyle(summary);
          const range = document.createRange();
          range.selectNodeContents(summary);
          const textRects = [...range.getClientRects()].filter(r => r.width > 0 && r.height > 0).map(plain);
          const ancestors = [];
          for (let node = summary; node; node = node.parentElement) {
            const computed = getComputedStyle(node);
            ancestors.push({tag: node.tagName, display: computed.display,
              visibility: computed.visibility, opacity: computed.opacity,
              contentVisibility: computed.contentVisibility});
            if (node.id === 'shortcut-preview') break;
          }
          return {index, text: summary.textContent, directSummaryCount: summaries.length,
            closed: !details.open, ownsOriginalCard: summary.closest('[data-action-index]') === card,
            box: plain(box), card: plain(card.getBoundingClientRect()), textRects,
            clipped: textRects.filter(r => r.left < box.left - 1 || r.right > box.right + 1 ||
              r.top < box.top - 1 || r.bottom > box.bottom + 1),
            hasClientRects: summary.getClientRects().length > 0, display: style.display,
            direction: style.direction, color: style.color, listStyleType: style.listStyleType,
            listStylePosition: style.listStylePosition,
            markerContent: getComputedStyle(summary, '::marker').content, ancestors,
            visibleThroughAncestors: ancestors.every(a => a.display !== 'none' &&
              a.visibility !== 'hidden' && a.visibility !== 'collapse' &&
              Number(a.opacity) > 0 && a.contentVisibility !== 'hidden')};
        });
      }, fixture.expectedCards.map(card => card.index));
      await page.screenshot({path: resolve(output, 'site-title-label-' + spec.family + '-' + spec.width + '-' + spec.direction + '.png'),
        fullPage: true});
      assert.deepEqual(row.disclosures.map(d => d.index), fixture.expectedCards.map(card => card.index));
      assert.ok(row.disclosures.every(d => d.text === 'Action details' && d.directSummaryCount === 1 &&
        d.closed && d.ownsOriginalCard && d.hasClientRects && d.visibleThroughAncestors &&
        d.display === 'list-item' && d.listStyleType !== 'none' &&
        d.box.width > 0 && d.box.height > 0 && d.textRects.length > 0 && d.clipped.length === 0 &&
        d.box.left >= d.card.left - 1 && d.box.right <= d.card.right + 1 &&
        d.box.top >= d.card.top - 1 && d.box.bottom <= d.card.bottom + 1),
      'All original Action details summaries must remain visible and contained');
      assert.deepEqual(row.geometry.cards, fixture.expectedCards.map(({index, title, labels}) => ({index, title, labels})),
        'Original canonical action titles and visible parameter labels');
      assert.equal(row.geometry.previewDirection, spec.direction);
      assert.ok(row.geometry.boxes.every(box => box.direction === spec.direction), 'Actual card text direction');
      assert.equal(row.geometry.boxes.filter(b => b.kind === 'title').length, fixture.expectedCards.length);
      assert.equal(row.geometry.boxes.filter(b => b.kind === 'label').length,
        fixture.expectedCards.reduce((count, card) => count + card.labels.length, 0));
      assert.ok(row.geometry.boxes.every(b => b.box.width > 0 && b.box.height > 0 && b.texts.length > 0 &&
        b.box.left >= b.card.left - 1 && b.box.right <= b.card.right + 1 &&
        b.box.top >= b.card.top - 1 && b.box.bottom <= b.card.bottom + 1),
      'Title or label box escapes the original card');
      assert.equal(row.geometry.clipped.length, 0,
        'Visible action title/parameter label text clipped: ' + JSON.stringify(row.geometry.clipped));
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
  assert.ok(result.responses.every(r => r.status === 200), 'Unexpected source response');
  for (const spec of cases) {
    for (const path of [modulePath, vendor + '/main.css', catalogPath]) {
      assert.ok(result.responses.some(r => r.case === spec.name && r.url === origin + base + path && r.status === 200),
        'Actual website did not load its declared resource: ' + path);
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
  console.log(JSON.stringify({status: result.status,
    cases: result.cases.map(c => ({name: c.name, status: c.status, clipped: c.geometry?.clipped.length})),
    inputsUnchanged: result.inputsUnchanged, pageErrors: result.pageErrors.length,
    consoleErrors: result.consoleErrors.length, resultSHA256: sha(readFileSync(resolve(output, 'result.original.json')))}));
  if (result.status !== 'PASS') process.exitCode = 1;
}
