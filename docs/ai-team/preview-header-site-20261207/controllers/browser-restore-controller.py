import pathlib,subprocess,json,hashlib,datetime,shutil,os,sys,importlib.util
sys.dont_write_bytecode=True
root=pathlib.Path('/mnt/development/projects/cherri-continuous-preview-header-site-11243ca6')
out=root/'evidence/browser-restore01'
cache=root/'browser-cache'
temporary=root/'browser-download-temp'
assert not out.exists() and not cache.exists() and not temporary.exists()
def digest(path):
 h=hashlib.sha256()
 with pathlib.Path(path).open('rb') as stream:
  for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
module=pathlib.Path('/mnt/development/projects/cherri-final-presentation-af233cf2/browser-tools/node_modules')
cli=module/'playwright/cli.js'
browserMetadata=module/'playwright-core/browsers.json'
assert json.loads((module/'playwright/package.json').read_text())['version']=='1.65.2'
shell=next(x for x in json.loads(browserMetadata.read_text())['browsers'] if x['name']=='chromium-headless-shell')
assert shell['revision']=='1255' and shell['browserVersion']=='159.0.8154.6'
pins={str(p):digest(p) for p in [cli,browserMetadata,module/'playwright/package.json',module/'playwright-core/package.json']}
helperPath=pathlib.Path('/mnt/development/projects/cherri-final-native-references-af233cf2/tools/ci/distinct_functions/owned_source_process.py')
assert digest(helperPath)=='4672474ddb270a5857914041ebb279f20431f87e9da173e6cd8bf83b3fb11c85'
spec=importlib.util.spec_from_file_location('browser_restore_original_process',helperPath)
helper=importlib.util.module_from_spec(spec);sys.modules[spec.name]=helper;spec.loader.exec_module(helper)
memory={l.split(':')[0]:int(l.split(':')[1].split()[0])*1024 for l in pathlib.Path('/proc/meminfo').read_text().splitlines()}
admission={'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'freeBytes':shutil.disk_usage(root).free,
 'memoryAvailableBytes':memory['MemAvailable'],'incrementalCapBytes':805306368,'remainingFloorBytes':1073741824,
 'wholeSeconds':120,'childSeconds':90,'cleanupSeconds':5,'finalReserveSeconds':15}
assert admission['freeBytes']>=admission['incrementalCapBytes']+admission['remainingFloorBytes']
assert admission['memoryAvailableBytes']>=1073741824
out.mkdir();cache.mkdir();temporary.mkdir()
helper.original(out/'admission.original.json',admission)
helper.original(out/'dependency-pins.before.original.json',pins)
env=dict(os.environ,PLAYWRIGHT_BROWSERS_PATH=str(cache),TMPDIR=str(temporary))
argv=['node',str(cli),'install','chromium-headless-shell','--no-remove','--no-progress']
peak=0
def monitor():
 global peak
 current=sum(p.stat().st_size for directory in [cache,temporary] for p in directory.rglob('*') if p.is_file())
 peak=max(peak,current)
 assert current<=admission['incrementalCapBytes'],'Owned restore byte cap'
 assert shutil.disk_usage(root).free>=admission['remainingFloorBytes'],'Disk floor'
with helper.WholeBudget(120,cleanup_seconds=5,final_reserve=15) as budget:
 row=helper.run_owned(argv,cwd=root,env=env,output=out,name='official-install',budget=budget,seconds=90,monitor=monitor)
 with budget.finalizing():
  after={p:digest(p) for p in pins};assert after==pins
  helper.original(out/'dependency-pins.after.original.json',after)
  executable=cache/'chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell'
  executablePin={'path':str(executable),'bytes':executable.stat().st_size,'sha256':digest(executable)} if executable.is_file() else None
  inventory=[{'path':p.relative_to(cache).as_posix(),'bytes':p.stat().st_size,'sha256':digest(p)} for p in cache.rglob('*') if p.is_file()]
  helper.original(out/'cache-manifest.original.json',inventory)
  expected={'bytes':216255824,'sha256':'24eb0a14de64ab0c9c2e283a5512ca817db64af8fd853cdb4d818f19a8e23b9b'}
  matched=bool(executablePin and all(executablePin[k]==v for k,v in expected.items()))
  result={'schema':'cherri-preview-exact-browser-restoration/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'status':'PASS_EXACT_ORIGINAL_BROWSER_RESTORED' if row['exitCode']==0 and matched else 'FAIL','originalCustody':'/mnt/development/projects/cherri-final-presentation-af233cf2/custody02/scope.original.json',
    'process':row,'playwrightVersion':'1.65.2','shell':shell,'executable':executablePin,'matchesOriginal':matched,
    'cacheLogicalBytes':sum(x['bytes'] for x in inventory),'cacheAllocatedBytes':sum(p.stat().st_blocks*512 for p in cache.rglob('*') if p.is_file()),
    'downloadTemporaryBytes':sum(p.stat().st_size for p in temporary.rglob('*') if p.is_file()),'peakObservedOwnBytes':peak,
    'files':len(inventory),'dependencyFilesUnchanged':True,'normalInstallerCalls':1,'browserRuns':0,
    'npmInstalls':0,'permissionChanges':False,'systemDependenciesInstalled':False,'foreignCacheDeletion':False,'freeAfterBytes':shutil.disk_usage(root).free}
  helper.original(out/'receipt.original.json',result)
  print(json.dumps({'status':result['status'],'executable':executablePin,'cacheLogicalBytes':result['cacheLogicalBytes'],'cacheAllocatedBytes':result['cacheAllocatedBytes'],
    'peakObservedOwnBytes':peak,'processSeconds':row['elapsedSeconds'],'receipt':str(out/'receipt.original.json'),'receiptSHA256':digest(out/'receipt.original.json')}))
raise SystemExit(0 if result['status']=='PASS_EXACT_ORIGINAL_BROWSER_RESTORED' else 1)
