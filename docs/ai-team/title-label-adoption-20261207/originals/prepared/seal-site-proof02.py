from pathlib import Path
import json,hashlib,subprocess,datetime,shutil
root=Path('/mnt/development/projects/cherri-continuous-preview-title-site-11243ca6');src=root/'source'
base='8146b77c68a880cdb0337c407e8bc46eb853d4e0'
def git(*args):
 return subprocess.run(['git','-C',str(src),*args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=12).stdout
def digest(p):
 b=p.read_bytes();return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
assert git('rev-parse','HEAD').decode().strip()==base
assert git('branch','--show-current').decode().strip()=='continuous/preview-title-site-11243ca6'
assert git('diff','--cached','--name-only')==b''
assert git('rev-parse',base+'^{tree}')==git('rev-parse','19a9ca09261003f59cd7b350435746ccb3038012^{tree}')
expected_changed=['assets/shortcut-preview/index.html','assets/shortcut-preview/preview.js']
assert git('diff','--name-only').decode().splitlines()==expected_changed
candidate_record=json.loads((root/'evidence/candidate01-process/receipt.original.json').read_text())
baseline_record=json.loads((root/'evidence/baseline01-process/receipt.original.json').read_text())
assert candidate_record['process']['status']=='PASS' and candidate_record['process']['exitCode']==0
assert baseline_record['process']['status']=='EXIT_NONZERO' and baseline_record['process']['exitCode']==1 and baseline_record['browserStatus']=='FAIL'
assert [c['status'] for c in baseline_record['cases']]==['FAIL','FAIL','PASS']
assert [c['status'] for c in candidate_record['cases']]==['PASS']*3
for phase in ['baseline01','candidate01']:
 d=root/'evidence'/f'{phase}-process'
 before=json.loads((d/'source-before.original.json').read_text());after=json.loads((d/'source-after.original.json').read_text());assert before==after
 ext_before=json.loads((d/'external-before.original.json').read_text());ext_after=json.loads((d/'external-after.original.json').read_text());assert ext_before==ext_after
 for source,record in before.items():
  for rel,sha in record['files'].items(): assert digest(Path(source)/rel)['sha256']==sha,(source,rel)
 for path,sha in ext_before.items(): assert digest(Path(path))['sha256']==sha,path
 result=json.loads((root/'evidence'/phase/'result.original.json').read_text())
 assert not result['pageErrors'] and not result['consoleErrors'] and result['inputsUnchanged']
 assert len(result['cases'])==3
 assert sum(len(c['disclosures']) for c in result['cases'])==18
 for c in result['cases']:
  assert all(v['text']=='Action details' and v['directSummaryCount']==1 and v['closed'] and v['ownsOriginalCard'] and v['visibleThroughAncestors'] and not v['clipped'] for v in c['disclosures'])
 assert before[str(src)]['files']==json.loads((root/'evidence/candidate01-process/source-before.original.json').read_text())[str(src)]['files']
source_before=json.loads((root/'evidence/candidate01-process/source-before.original.json').read_text())
baseline_source='/mnt/development/projects/cherri-continuous-docs717-11243ca6/source'
basepins=source_before[baseline_source]['files'];candidatepins=source_before[str(src)]['files']
assert len(basepins)==344 and len(candidatepins)==349
assert sorted(p for p in basepins if basepins[p]!=candidatepins[p])==expected_changed
newfiles=sorted(set(candidatepins)-set(basepins));assert len(newfiles)==5
production_files=sorted(expected_changed+newfiles)
copy_paths=[p for p in sorted((root/'evidence').rglob('*')) if p.is_file()]
copy_paths += [p for p in sorted((root/'prepared').rglob('*')) if p.is_file()]
proof=src/'docs/ai-team/title-label-adoption-20261207';proof.mkdir(parents=True,exist_ok=False)
copies=[]
for old in copy_paths:
 rel='originals/'+old.relative_to(root).as_posix()
 dest=proof/rel;dest.parent.mkdir(parents=True,exist_ok=True)
 with dest.open('xb') as f:f.write(old.read_bytes())
 assert dest.read_bytes()==old.read_bytes()
 copies.append({'originalPath':str(old),'copyPath':rel,**digest(dest)})
helper=Path('/mnt/development/projects/cherri-final-native-references-af233cf2/tools/ci/distinct_functions/owned_source_process.py')
assert digest(helper)['sha256']=='4672474ddb270a5857914041ebb279f20431f87e9da173e6cd8bf83b3fb11c85'
dest=proof/'controllers/owned_source_process.original.py';dest.parent.mkdir(exist_ok=True);dest.write_bytes(helper.read_bytes());assert dest.read_bytes()==helper.read_bytes()
copies.append({'originalPath':str(helper),'copyPath':dest.relative_to(proof).as_posix(),**digest(dest)})
readme="# Website adoption of readable action titles and parameter labels\n\n## Result and scope\n\nThis candidate adopts the independently accepted shared Preview CSS in the actual documentation website. It changes the stylesheet and JavaScript package import paths to the frozen `a5c9adf8` package, retains the renderer JavaScript and license byte for byte, and leaves the canonical 717-action catalog, compiler sample, and original website fixtures unchanged.\n\nThe shared component is delivered by Preview PR40 at `6bf4919db61cdd0c6001483c159e5554bf24328b`; the runtime package is from `a5c9adf83eab7cee05166ac80f4a9108a5a76241`. Root independently accepted the component source and actual browser evidence in receipt `49238b56a4d412e5e9e981f23ec5ac55cb49ab1c4607e6218929c063646ada16`. Its only package change is 93 bytes of CSS; 101 of 102 tar members, including all JavaScript, remain exact.\n\nRoot reviewed the complete website driver and bounded controller before execution in receipt `8e3f58fb509f42ec4e39450f14c8c9c75afd6d7f06ac5ace7eba2780d5b4b20f`.\n\n## Actual website browser evidence\n\nThe same frozen driver ran once against the accepted website source and once against this candidate, using the existing pinned Chromium installation. It uploaded original Shortcut files through the real file input and selected the native text-direction control.\n\n| New case | Baseline | Candidate | Scope |\n| --- | --- | --- | --- |\n| Shortcuts, 320 px, LTR | FAIL | PASS | Seven titles, 15 visible parameter labels, seven original details summaries |\n| Shortcuts, 320 px, RTL | FAIL | PASS | The same original cards and exact texts in RTL |\n| Voice Memos, 390 px, RTL | PASS | PASS | Four native action titles and labels, original token values, four details summaries |\n\nThe baseline failures were actual clipping of the `name` label and `Add Shortcut to Home Screen` title. The Voice case already passed on the baseline; it is a preservation control. The baseline process exited 1, and that failure remains intact. The candidate process exited 0 with all three cases passing. The browser reported no page errors, console errors, or failed HTTP responses.\n\nAll 18 original `Action details` summaries passed the added source-reviewed visibility and geometry controls in both runs. The driver requires one direct native summary per card, exact text, a closed disclosure marker, visible ancestors, nonempty text rectangles, and bounds inside the original card. The 47 added lines preserve every byte of the preceding proposed driver after their removal.\n\nThe original 17 website cases and 56 component test files were not rerun. This evidence does not grant additional compiler, native app, Apple action execution, 56-gate, 179-requirement, release, or public deployment acceptance.\n\n## Original image review and contradictory media rendering\n\nAll three candidate PNGs were viewed. Titles and labels are readable, including wrapped long titles and labels. The initial MCP-rendered 320 px RTL image appeared to omit summary rows, while the LTR image showed them. That observation is retained without altering any image or rerunning the browser.\n\nA read-only PNG decoder then checked the original CRCs, scanline filters, and geometry-bound summary regions. All seven candidate RTL regions are byte-identical to their visibly readable LTR counterparts and contain both marker and text ink, with 297 dark pixels per region. All 25 inspected regions across baseline RTL, candidate LTR/RTL, and Voice contain marker and text ink. Four baseline regions match the candidate exactly; three differ, and no blanket baseline/candidate pixel equality is asserted. The actual PNG bytes and actual browser summary controls contradict the initial media-render impression. No missing-summary product defect is established.\n\n## Bounds, source preservation, and custody\n\nThe original limits were 60 seconds per browser process, 90 seconds for the owned wrapper, CPUs 0–1, 1 GiB RSS, 64 MiB of evidence, and a 1 GiB disk floor. Baseline elapsed time was 4.358 seconds with 161,431,552 bytes peak RSS; candidate elapsed time was 3.776 seconds with 160,710,656 bytes peak RSS. Both process groups were reaped and absent afterward.\n\nBoth complete source snapshots (344 baseline files and 349 candidate input files) and all nine external input pins remained exact before and after each run. The candidate is based on the published website commit `8146b77c68a880cdb0337c407e8bc46eb853d4e0`, whose source tree equals the accepted D19a9 tree. All 342 other original tracked files are unchanged; only the two package imports change, with four new vendored files and the new driver added.\n\n`verification.json` defines each locator explicitly: `sourceFiles` are relative to the website repository; `evidenceFiles` are relative to this directory; `originalCopies` maps absolute producer paths to byte-exact retained copies. Original streams, failed baseline results, PNGs, source and admission snapshots, plans, the source-reviewed controller, source-review records, provider structured responses, and pixel diagnostics are retained.\n\nSource preparation and vendor provenance records retain their original pending-state text as historical records. This receipt records the later actual browser result separately. At proof sealing, root's final website intake, CI, merge, Pages deployment, and actual public-byte verification remain pending.\n"
(proof/'README.md').write_text(readme)
oldtests={p:digest(src/p) for p in basepins if p.startswith('scripts/test_preview_') and p.endswith('.mjs')}
evidence_files={p.relative_to(proof).as_posix():digest(p) for p in sorted(proof.rglob('*')) if p.is_file()}
visual=json.loads((root/'evidence/visual-readback01/receipt.json').read_text())
verification={'schema':'cherri-title-site-browser-and-source-proof/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'PASS_NEW_WEBSITE_BROWSER_CASES_PENDING_ROOT_INTAKE','reviewer':'agent-9221ee8da3aa4f39bc7365bd8fc1d490','sourceBase':base,'sourceBaseTree':git('rev-parse',base+'^{tree}').decode().strip(),'sourceBranch':'continuous/preview-title-site-11243ca6','componentDelivery':'6bf4919db61cdd0c6001483c159e5554bf24328b','componentRuntime':'a5c9adf83eab7cee05166ac80f4a9108a5a76241','componentAcceptanceSHA256':'49238b56a4d412e5e9e981f23ec5ac55cb49ab1c4607e6218929c063646ada16','siteSourceReviewSHA256':'8e3f58fb509f42ec4e39450f14c8c9c75afd6d7f06ac5ace7eba2780d5b4b20f','sourceFilesLocatorRoot':'website repository root','sourceFiles':{p:digest(src/p) for p in production_files},'evidenceFilesLocatorRoot':'directory containing this verification.json','evidenceFiles':evidence_files,'originalCopies':copies,'originalCopyCount':len(copies),'originalCopyBytes':sum(c['bytes'] for c in copies),'baseline':baseline_record,'candidate':candidate_record,'visualReadback':{'relativePath':'originals/evidence/visual-readback01/receipt.json',**digest(root/'evidence/visual-readback01/receipt.json')},'screenshots':visual['candidateScreenshots'],'sourcePreservation':{'baselineFiles':344,'candidateInputFiles':349,'allBeforeAfterSnapshotsEqual':True,'allInputFilesFreshReadBackAtSeal':True,'externalInputPins':9,'changedOriginalFiles':expected_changed,'unchangedOriginalFiles':342,'addedRuntimeAndDriverFiles':newfiles,'originalBrowserDriverFiles':oldtests,'canonical717CatalogSHA256':candidatepins['assets/vendor/preview-shortcut/compiler-35e3669c/catalog.original.json'],'allOtherOriginalTrackedFilesByteExact':True,'oldWebsiteCasesReplayed':0,'oldComponentTestsReplayed':0},'newActualBrowserCases':3,'browserProcesses':2,'rootWebsiteAcceptance':'PENDING','ci':'NOT_STARTED','websitePublication':False,'compilerInvocations':0,'nativeInvocations':0,'packageBuilds':0}
v=proof/'verification.json';v.write_text(json.dumps(verification,ensure_ascii=False,indent=2)+'\n')
assert json.loads(v.read_text())==verification
for c in copies:assert digest(Path(c['originalPath']))=={'bytes':c['bytes'],'sha256':c['sha256']} and digest(proof/c['copyPath'])=={'bytes':c['bytes'],'sha256':c['sha256']}
for p,sha in candidatepins.items():assert digest(src/p)['sha256']==sha
out=root/'evidence/proof-seal01';out.mkdir(exist_ok=False)
diff=out/'runtime-imports.original.diff';diff.write_bytes(git('diff','--',*expected_changed))
packet={'schema':'cherri-title-site-review-packet/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':str(src),'base':base,'branch':'continuous/preview-title-site-11243ca6','proof':str(proof),'verification':{'path':str(v),**digest(v)},'changedSourceFiles':verification['sourceFiles'],'originalCopyCount':len(copies),'originalCopyBytes':verification['originalCopyBytes'],'candidateProcessReceipt':{'path':str(root/'evidence/candidate01-process/receipt.original.json'),**digest(root/'evidence/candidate01-process/receipt.original.json')},'baselineProcessReceipt':{'path':str(root/'evidence/baseline01-process/receipt.original.json'),**digest(root/'evidence/baseline01-process/receipt.original.json')},'runtimeDiff':{'path':str(diff),**digest(diff)},'screenshots':verification['screenshots'],'publication':False,'rootIntake':'PENDING'}
p=out/'packet.json';p.write_text(json.dumps(packet,ensure_ascii=False,indent=2)+'\n');assert json.loads(p.read_text())==packet
print(json.dumps({'packet':{'path':str(p),**digest(p)},'verification':{'path':str(v),**digest(v)},'evidenceFiles':len(evidence_files),'originalCopies':len(copies),'originalBytes':verification['originalCopyBytes'],'sourceChanges':production_files}))
