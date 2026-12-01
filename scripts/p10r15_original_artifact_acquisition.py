import hashlib,json,os,signal,sys,time,urllib.request,urllib.error,urllib.parse
from pathlib import Path
START=time.monotonic()
SOURCE="da6abe06b37a98de7aabf2d4c33c157d7ef32b40"
RUN=46529953201
REPO="davidpovarsky/cherrilang.org"
BRANCH="probe/cherri-p10r15-docs-ci-originals-da6-20261130"
OUTPUT="cherri-docs-ci-originals-da6-20261130"
ARTIFACTS={
 "generator":(15432535156,"docs-generator-evidence",780752,"2979c0c60e6d84d8ff300ee38562e3ef3de0f161726aa94901923658a1690afa"),
 "snippet":(15431676603,"docs-snippet-evidence",27424,"5e119744dc77331fb33cf669944f0a2cf8b66fd7fdc26c485a35310cc6b77781"),
 "site":(15432020725,"docs-built-site",7431586,"6ae4147d4ef7a25df0ae78f591ff6b8eebf229921621541c5421c6e04901c734")}
if len(sys.argv)!=2 or sys.argv[1] not in ARTIFACTS:raise SystemExit("EXACT_ONE_ORIGINAL_ARTIFACT_ROLE")
ROLE=sys.argv[1]
ARTIFACT,NAME,EXPECTED_BYTES,EXPECTED_SHA=ARTIFACTS[ROLE]
stage="admission"
def require(ok,code):
    if not ok: raise RuntimeError(code)
def alarm(signum,frame):
    raise TimeoutError("CUSTODY_WHOLE90")
signal.signal(signal.SIGALRM,alarm);signal.alarm(90)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None
opener=urllib.request.build_opener(NoRedirect())
token=os.environ.pop("GH_TOKEN")
def api(path,cap=262144):
    require(time.monotonic()-START<75,"NETWORK_FINAL_RESERVE")
    url="https://api.github.com/repos/"+REPO+path
    req=urllib.request.Request(url,headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"cherri-original-artifact-custody"})
    with opener.open(req,timeout=15) as response:
        require(response.status==200,"API_STATUS")
        raw=response.read(cap+1)
    require(len(raw)<=cap,"API_BODY_CAP")
    return json.loads(raw),raw
try:
    require(os.environ["GITHUB_REPOSITORY"]==REPO and os.environ["GITHUB_EVENT_NAME"]=="create","REAL_GITHUB_REPOSITORY_EVENT")
    with open(os.environ["GITHUB_EVENT_PATH"],encoding="utf-8") as stream:event=json.load(stream)
    require(event.get("ref_type")=="branch" and event.get("ref")==BRANCH,"EXACT_CREATE_REF")
    stage="original-run-metadata"
    run,run_raw=api("/actions/runs/"+str(RUN))
    require(run["id"]==RUN and run["head_sha"]==SOURCE and run["run_attempt"]==1 and run["status"]=="completed" and run["conclusion"]=="success" and run["event"]=="push","EXACT_ORIGINAL_SUCCESS_RUN")
    require(run["repository"]["full_name"]==REPO,"ORIGINAL_REPOSITORY")
    stage="original-artifact-metadata"
    artifact,artifact_raw=api("/actions/artifacts/"+str(ARTIFACT))
    require(artifact["id"]==ARTIFACT and artifact["name"]==NAME and artifact["size_in_bytes"]==EXPECTED_BYTES and artifact["digest"]=="sha256:"+EXPECTED_SHA and artifact["expired"]is False,"EXACT_ORIGINAL_ARTIFACT")
    require(artifact["workflow_run"]["id"]==RUN and artifact["workflow_run"]["head_sha"]==SOURCE,"ARTIFACT_RUN_JOIN")
    stage="artifact-download-location"
    req=urllib.request.Request("https://api.github.com/repos/"+REPO+"/actions/artifacts/"+str(ARTIFACT)+"/zip",headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"})
    require(time.monotonic()-START<75,"NETWORK_FINAL_RESERVE")
    try:
        response=opener.open(req,timeout=15)
    except urllib.error.HTTPError as error:
        require(error.code in (301,302,303,307,308),"ARTIFACT_REDIRECT_STATUS")
        location=error.headers.get("Location","");error.close()
    else:
        response.close();raise RuntimeError("EXPECTED_SIGNED_ARTIFACT_REDIRECT")
    del req,token
    parsed=urllib.parse.urlsplit(location)
    require(parsed.scheme=="https" and not parsed.username and not parsed.password and parsed.port in (None,443),"SIGNED_HTTPS_ARTIFACT_LOCATION")
    require(parsed.hostname and any(parsed.hostname.endswith(suffix) for suffix in (".blob.core.windows.net",".actions.githubusercontent.com",".githubusercontent.com",".amazonaws.com")),"KNOWN_ARTIFACT_STORAGE_ORIGIN")
    stage="original-zip-bytes"
    # No GitHub Authorization header follows the provider's cross-origin URL.
    require(time.monotonic()-START<75,"NETWORK_FINAL_RESERVE")
    with opener.open(urllib.request.Request(location,headers={"User-Agent":"cherri-original-artifact-custody"}),timeout=15) as response:
        require(response.status==200,"ZIP_RESPONSE_STATUS")
        raw=response.read(EXPECTED_BYTES+1)
    del location
    require(len(raw)==EXPECTED_BYTES and hashlib.sha256(raw).hexdigest()==EXPECTED_SHA,"COMPLETE_ORIGINAL_ZIP_BYTES")
    stage="create-and-readback-original-custody"
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)/OUTPUT/"acquisition"
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    require(root.resolve(strict=True)==root and root.stat().st_uid==os.getuid() and os.getuid()!=0,"OWNED_NATIVE_ORIGINALS_ROOT")
    destination=root/ROLE
    require(not destination.exists() and not destination.is_symlink(),"CREATE_ONLY_ORIGINAL_ARTIFACT_ROLE")
    destination.mkdir(mode=0o700)
    def save(name,data):
        path=destination/name
        with path.open("xb") as output:output.write(data);output.flush();os.fsync(output.fileno())
        require(path.read_bytes()==data,"COMPLETE_ORIGINAL_READBACK")
        return {"path":str(path),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
    archive=save("artifact.original.zip",raw)
    run_pin=save("source-run.provider.original.json",run_raw)
    artifact_pin=save("source-artifact.provider.original.json",artifact_raw)
    result={"schema":"cherri-current-docs-native-original-artifact/1","status":"PASS_EXACT_ORIGINAL_BYTES_ONLY","role":ROLE,"source":SOURCE,"sourceRun":RUN,"sourceAttempt":1,"artifactId":ARTIFACT,"artifactName":NAME,"archive":archive,"sourceRunMetadata":run_pin,"sourceArtifactMetadata":artifact_pin,"nativeRun":int(os.environ["GITHUB_RUN_ID"]),"nativeAttempt":int(os.environ["GITHUB_RUN_ATTEMPT"]),"nativeHead":os.environ["GITHUB_SHA"],"wholeSeconds":90,"socketSeconds":15,"lastNetworkStartBeforeSeconds":75,"elapsedSeconds":time.monotonic()-START,"testExecutions":0,"runtimeExecutions":0,"retryCount":0}
    result_raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
    result_pin=save("result.original.json",result_raw)
    print("CHERRI_DOCS_ORIGINAL_ACQUISITION_V1 "+json.dumps({"result":result_pin,"status":result["status"],"role":ROLE,"artifactId":ARTIFACT,"bytes":EXPECTED_BYTES,"sha256":EXPECTED_SHA},sort_keys=True),flush=True)
    signal.alarm(0)
except BaseException as error:
    signal.alarm(0)
    print("CHERRI_DOCS_ORIGINAL_ACQUISITION_V1_FAILURE "+json.dumps({"status":"FAIL","role":ROLE,"stage":stage,"type":type(error).__name__,"httpStatus":getattr(error,"code",None),"elapsedSeconds":time.monotonic()-START},sort_keys=True),flush=True)
    raise SystemExit(1)
