import pathlib,subprocess,json,hashlib,datetime,shutil,os,sys,importlib.util
sys.dont_write_bytecode=True
root=pathlib.Path('/mnt/development/projects/cherri-continuous-preview-header-site-11243ca6')
source=root/'source'
phase=sys.argv[1]
assert phase in ('baseline02','candidate01')
target=root/'evidence'/phase
assert not target.exists()
helperPath=pathlib.Path('/mnt/development/projects/cherri-final-native-references-af233cf2/tools/ci/distinct_functions/owned_source_process.py')
assert hashlib.sha256(helperPath.read_bytes()).hexdigest()=='4672474ddb270a5857914041ebb279f20431f87e9da173e6cd8bf83b3fb11c85'
spec=importlib.util.spec_from_file_location('header_site_original_process',helperPath)
helper=importlib.util.module_from_spec(spec);sys.modules[spec.name]=helper;spec.loader.exec_module(helper)
def sha(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
driver=source/'scripts/test_preview_header_wrap.mjs'
driverSHA='1f86a160088124ca11fec5913524e82ce759fa8797ad00066e963de4e8b836ea'
assert sha(driver)==driverSHA
restoration=json.loads((root/'evidence/browser-restore01/receipt.original.json').read_text())
assert restoration['status']=='PASS_EXACT_ORIGINAL_BROWSER_RESTORED' and restoration['matchesOriginal']
browserPin=restoration['executable']
assert sha(browserPin['path'])==browserPin['sha256']=='24eb0a14de64ab0c9c2e283a5512ca817db64af8fd853cdb4d818f19a8e23b9b'
mem={l.split(':')[0]:int(l.split(':')[1].split()[0])*1024 for l in pathlib.Path('/proc/meminfo').read_text().splitlines()}
admission={'atUTC':utc(),'diskFreeBytes':shutil.disk_usage(root).free,'memoryAvailableBytes':mem['MemAvailable'],
           'ownOutputBudgetBytes':67108864,'remainingFloorBytes':1073741824,'requiredAvailableMemoryBytes':1073741824,
           'childSeconds':60,'wholeSeconds':90,'cleanupSeconds':5,'finalReserveSeconds':10}
assert admission['diskFreeBytes']>=admission['ownOutputBudgetBytes']+admission['remainingFloorBytes']
assert admission['memoryAvailableBytes']>=admission['requiredAvailableMemoryBytes']
control=root/'evidence'/(phase+'-process');control.mkdir()
helper.original(control/'admission.original.json',admission)
head=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()
status=subprocess.check_output(['git','-C',str(source),'status','--porcelain'],text=True)
before={p.relative_to(source).as_posix():sha(p) for p in source.rglob('*') if p.is_file() and p.name!='.git'}
helper.original(control/'source-before.original.json',before)
env=dict(os.environ,PREVIEW_SITE_ROOT=str(source),PREVIEW_EVIDENCE=str(target),
         PLAYWRIGHT_MODULE='/mnt/development/projects/cherri-final-presentation-af233cf2/browser-tools/node_modules/playwright',
         CHROMIUM_EXECUTABLE='/mnt/development/projects/cherri-continuous-preview-header-site-11243ca6/browser-cache/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell',
         PYTHONDONTWRITEBYTECODE='1')
argv=['node',str(driver)]
def monitor():
 assert sum(p.stat().st_size for p in (root/'evidence').rglob('*') if p.is_file())<=67108864,'Owned browser evidence cap'
 assert shutil.disk_usage(root).free>=1073741824,'Preserved disk floor'
with helper.WholeBudget(90,cleanup_seconds=5,final_reserve=10) as budget:
 row=helper.run_owned(argv,cwd=source,env=env,output=control,name='browser',budget=budget,seconds=60,monitor=monitor)
 with budget.finalizing():
  after={p.relative_to(source).as_posix():sha(p) for p in source.rglob('*') if p.is_file() and p.name!='.git'}
  helper.original(control/'source-after.original.json',after)
  assert before==after
  assert sha(browserPin['path'])==browserPin['sha256']
  assert sha(driver)==driverSHA
  assert subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()==head
  assert subprocess.check_output(['git','-C',str(source),'status','--porcelain'],text=True)==status
  resultPath=target/'result.original.json'
  result=json.loads(resultPath.read_text()) if resultPath.is_file() else None
  receipt={'schema':'cherri-site-header-original-process/1','atUTC':utc(),'phase':phase,'source':head,'sourceStatus':status,
           'driverSHA256':driverSHA,'browserExecutable':browserPin,'browserRestorationReceiptSHA256':sha(root/'evidence/browser-restore01/receipt.original.json'),'sourceUnchanged':True,'sourceFiles':len(before),'admission':admission,'process':row,
           'browserResultSHA256':sha(resultPath) if result else None,'browserStatus':result.get('status') if result else 'MISSING',
           'cases':[{k:x.get(k) for k in ('name','status','error')} for x in result['cases']] if result else [],
           'oldWebsiteCasesReplayed':0,'oldDescriptorCasesReplayed':0,'componentCasesReplayed':0,'builds':0}
  helper.original(control/'receipt.original.json',receipt)
  print(json.dumps({'phase':phase,'exitCode':row['exitCode'],'seconds':row['elapsedSeconds'],'browserStatus':receipt['browserStatus'],
                    'resultSHA256':receipt['browserResultSHA256'],'sourceUnchanged':True,'cases':receipt['cases'],
                    'processReceipt':str(control/'receipt.original.json'),'processReceiptSHA256':sha(control/'receipt.original.json')}))
raise SystemExit(row['exitCode'] if isinstance(row['exitCode'],int) and row['exitCode']>=0 else 1)
