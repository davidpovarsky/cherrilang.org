import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {createServer} from 'node:http';
import {readFileSync} from 'node:fs';
import {mkdir, readFile, stat, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {dirname, extname, relative, resolve, sep} from 'node:path';
import {fileURLToPath} from 'node:url';

// One new consumer acceptance case. The prior catalog, layout and renderer
// cohorts stay unchanged. The original unsigned fixture is only displayed.
const root = resolve(process.env.PREVIEW_SITE_ROOT ?? process.cwd());
const output = resolve(process.env.PREVIEW_EVIDENCE);
const sourceCommit = process.env.PREVIEW_SOURCE_COMMIT;
assert.match(sourceCommit, /^[a-f0-9]{40}$/);
const require = createRequire(import.meta.url);
const {chromium} = require(process.env.PLAYWRIGHT_MODULE ?? 'playwright');
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const fixturePath = 'scripts/fixtures/preview-catalog722/setAudiobookSleepTimer-legacy/original.shortcut';
const fixture = readFileSync(resolve(root, fixturePath));
assert.equal(sha(fixture), '9bba64b43ff606c7e00a8b5892b88a6cc042a66ed199102c05209ee04112d0e5');
const controller = readFileSync(resolve(root, 'assets/shortcut-preview/preview.js'), 'utf8');
const moduleMatch = controller.match(/from '(\.\.\/vendor\/preview-shortcut\/[^']+\/main\.mjs)'/);
assert.ok(moduleMatch, 'Use the actual website module import');
const modulePath = relative(root, resolve(root, 'assets/shortcut-preview', moduleMatch[1]));
const vendor = dirname(modulePath);
const catalogPath = 'assets/vendor/preview-shortcut/compiler-c4886252/catalog.original.json';
assert.equal(sha(readFileSync(resolve(root, catalogPath))), '1d7488e4ae9ec9ad83ad72adde3372e6387579bb079697583575ca6718d295d9');
assert.equal(sha(readFileSync(resolve(root, vendor, 'main.css'))), '5ada746ffa6af91e50a620e892c8ea743efca58de7bb84db90fc6ddadb1dc6da');
assert.equal(sha(readFileSync(resolve(root, modulePath))), '69b7763ab8ff44eb105cea56ca72b5290cc0efbe75742d31a1d46e2b20449326');
const paths = ['assets/shortcut-preview/index.html', 'assets/shortcut-preview/preview.js',
  'assets/shortcut-preview/preview.css', 'assets/shortcut-preview/sample.cherri',
  'assets/shortcut-preview/sample.shortcut', 'assets/shortcut-preview/sample-provenance.json',
  modulePath, vendor + '/main.css', vendor + '/LICENSE', vendor + '/provenance.json', catalogPath, fixturePath];
const pins = () => Object.fromEntries(paths.map(path => [path, sha(readFileSync(resolve(root, path)))]));
await mkdir(output);
const result = {schema:'cherri-site-single-action/1', startedUTC:new Date().toISOString(), sourceCommit,
  sourceCommitBinding:'Caller supplies exact Git commit; actual consumed bytes are retained below for independent tree verification.',
  driverSHA256:sha(readFileSync(fileURLToPath(import.meta.url))), inputsBefore:pins(), modulePath,
  fixtureSHA256:sha(fixture), cases:[], requests:[], responses:[], pageErrors:[], consoleErrors:[],
  compilerInvocations:0, nativeRuntimeInvocations:0, priorWebsiteCasesRun:0, sitePublished:false, status:'INCOMPLETE'};
const base = '/cherrilang.org/';
const mime = {'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css',
  '.json':'application/json','.cherri':'text/plain','.shortcut':'application/octet-stream'};
const server = createServer(async (request, response) => {
  try {
    const pathname = new URL(request.url, 'http://localhost').pathname;
    assert.equal(request.method, 'GET'); assert.ok(pathname.startsWith(base));
    const path = resolve(root, decodeURIComponent(pathname.slice(base.length)));
    const rel = relative(root, path); assert.ok(rel && !rel.startsWith('..' + sep) && rel !== '..');
    assert.ok((await stat(path)).isFile());
    response.writeHead(200, {'Content-Type':(mime[extname(path)] ?? 'application/octet-stream') + '; charset=utf-8', 'Cache-Control':'no-store'});
    response.end(await readFile(path));
  } catch { response.writeHead(404); response.end('Not found'); }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const origin = 'http://127.0.0.1:' + server.address().port;
let browser;
try {
  browser = await chromium.launch({headless:true, executablePath:process.env.CHROMIUM_EXECUTABLE || undefined});
  result.browserVersion = browser.version();
  const context = await browser.newContext({viewport:{width:1100,height:844},hasTouch:true});
  const page = await context.newPage(); page.setDefaultTimeout(5000);
  page.on('pageerror', error => result.pageErrors.push(error.message));
  page.on('console', message => { if (message.type() === 'error') result.consoleErrors.push(message.text()); });
  page.on('request', request => result.requests.push({method:request.method(),url:request.url()}));
  page.on('response', response => result.responses.push({status:response.status(),url:response.url()}));
  const record = {name:'original-single-action-file-header',startedUTC:new Date().toISOString(),status:'INCOMPLETE'};
  result.cases.push(record);
  try {
    await page.goto(origin + base + 'assets/shortcut-preview/index.html', {waitUntil:'load'});
    await page.waitForFunction(() => document.querySelector('#preview-status').textContent.endsWith('actions loaded.'));
    await page.locator('#shortcut-file').setInputFiles({name:'original.shortcut',mimeType:'application/octet-stream',buffer:fixture});
    await page.waitForFunction(() => document.querySelector('#preview-status').textContent === 'original.shortcut — 1 action loaded.');
    record.adapterStatus = await page.locator('#preview-status').innerText();
    record.header = await page.locator('#shortcut-preview .sp-header-action-count').innerText();
    record.cards = await page.locator('#shortcut-preview .card[data-action-index]').count();
    record.errorVisible = await page.locator('#preview-error').isVisible();
    record.catalogWarningVisible = await page.locator('#catalog-status').isVisible();
    await page.screenshot({path:resolve(output, 'single-action.original.png'),fullPage:true});
    assert.equal(record.header, '1 action', 'Shared renderer header must use the singular for this real one-action file');
    assert.equal(record.adapterStatus, 'original.shortcut — 1 action loaded.');
    assert.equal(record.cards,1); assert.equal(record.errorVisible,false); assert.equal(record.catalogWarningVisible,false);
    assert.equal(result.pageErrors.length,0); assert.equal(result.consoleErrors.length,0);
    for (const path of [modulePath,vendor + '/main.css',catalogPath]) assert.ok(result.responses.some(r => r.url === origin + base + path && r.status === 200));
    assert.ok(result.requests.every(r => r.method === 'GET' && new URL(r.url).origin === origin));
    assert.ok(result.responses.every(r => r.status === 200));
    record.status='PASS';
  } catch (error) { record.status='FAIL'; record.error=error.stack ?? String(error); }
  finally { record.completedUTC=new Date().toISOString(); await context.close(); }
  result.status=record.status;
} catch (error) { result.status='FAIL'; result.error=error.stack ?? String(error); }
finally {
  if (browser) await browser.close();
  await new Promise(resolve => server.close(resolve));
  result.inputsAfter=pins(); result.inputsUnchanged=JSON.stringify(result.inputsBefore) === JSON.stringify(result.inputsAfter);
  if (!result.inputsUnchanged) result.status='FAIL';
  result.completedUTC=new Date().toISOString();
  await writeFile(resolve(output,'result.original.json'),JSON.stringify(result,null,2)+'\n');
  console.log(JSON.stringify({status:result.status,cases:result.cases,inputsUnchanged:result.inputsUnchanged,resultSHA256:sha(readFileSync(resolve(output,'result.original.json')))}));
  if (result.status !== 'PASS') process.exitCode=1;
}
