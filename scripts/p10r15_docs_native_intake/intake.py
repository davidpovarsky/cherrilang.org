"""NEW file-only reader for original Dda6 Docs CI, not a historical owner.
The executed reader performs no test, compiler, Git, network or site build.
"""
import argparse,ast,hashlib,importlib.util,io,json,math,os,re,shutil,signal,stat,sys,time,unicodedata,zipfile,zlib
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path,PurePosixPath

sys.dont_write_bytecode=True
START=time.monotonic()
WHOLE,CLEANUP,RESERVE=300,8,20
META_CAP,SITE_CAP,TOTAL_CAP,OUTPUT_CAP=16<<20,32<<20,256<<20,32<<20
MEMORY_FLOOR,DISK_FLOOR=2<<30,(2<<30)+(32<<20)
SOURCE="10fb71d70414509aceeeaf12c0e26f26992c5b8e"
SOURCE_TREE="a5aeff6a54591643e0495fb5af7fcafa9a444896"
DOCS="da6abe06b37a98de7aabf2d4c33c157d7ef32b40"
DOCS_TREE="44c4de018c7c5b11ddb34fc5b1594eda9bac2a63"
RUN=46529953201
REPO="davidpovarsky/cherrilang.org"
BRANCH="probe/cherri-p10r15-docs-ci-originals-da6-20261130"
ROOT_NAME="cherri-docs-ci-originals-da6-20261130"
SCHEMA_FP="378d23912e98d11fe5da550de96f1715407f0754a2f29cd3593a2c7f4dd4b8c5"
MACRO_FP="3fad0d0043c6a91e57d440e1dae4f9a2419701a99ff0aad6b6a632c6b766509b"
CODEC_FP="88f1e53d23c4518b73b139d5c7b69729fa1078b246c96a92f7b366390fd1f77f"
TRIGGER_FP="c99846df7e907e8a3d005642d65a7367ea86de751a9c4559fc427465021b952a"
ARTIFACTS={
 "generator":(15432535156,"docs-generator-evidence",780752,"2979c0c60e6d84d8ff300ee38562e3ef3de0f161726aa94901923658a1690afa"),
 "snippet":(15431676603,"docs-snippet-evidence",27424,"5e119744dc77331fb33cf669944f0a2cf8b66fd7fdc26c485a35310cc6b77781"),
 "site":(15432020725,"docs-built-site",7431586,"6ae4147d4ef7a25df0ae78f591ff6b8eebf229921621541c5421c6e04901c734"),
}
ACQUIRER={"bytes":6898,"sha256":"629e4165c3693a7990d62021d9e068f5f31336af2afa4f150d083ee7e2c09539"}
INPUTS={
 "source-authorities.original.json":{"bytes":2782549,"sha256":"141590a9de09b6d4ec89745178916ef6ac9325191113afb93ed1794d369e96c2"},
 "smoke.log.original":{"bytes":59864,"sha256":"baacce7858ef0d75852f61a7b30b3ed311eb3a9c2a2420252667aeaf2e541ec8"},
 "site.log.original":{"bytes":28823,"sha256":"157e76f6c44d2bd592240618727dcb87c6f3da14f9f93513ecf5cd0d2125fd66"},
 "run.provider.original.json":{"bytes":30045,"sha256":"e63cde47ff5e4dc739167d843988ff34c03a65c33dc09661461a010e5902692d"},
 "jobs.provider.original.json":{"bytes":4873,"sha256":"66561304c06f4d59c32e84903dba601f2f587b1ad28ba391e8e1564c04d70a61"},
 "artifacts.provider.original.json":{"bytes":2834,"sha256":"9922f2dd43bf5c53fe28d515ddbb00fee137eaeade9a13f01c972d5c84b7e135"},
 "docs-commit.provider.original.json":{"bytes":4606,"sha256":"80d00e73375a253937aab4a70062ee45b80502a3a0cad34e35afc78e9bdfe297"},
 "compiler-commit.provider.original.json":{"bytes":5622,"sha256":"a4ffc2f42f9966b239520fc9d09fb669f35e19b151f95e98e9ef3480430bd036"},
 "original_pure_predicates.py":{"bytes":23481,"sha256":"bd16eabd0d65a620845987e3601c4e1e678de30ccec9cb1eefd8f99b4b2e9394"},
 "predicate-provenance.original.json":{"bytes":7028,"sha256":"5ff000071019587f28ab88bfd611b4508e8e4cdedfc4690e97ccd268e7c67726"},
 "python-control-inventories.original.json":{"bytes":5641,"sha256":"e2b1076064abdfffac0c204fb787568d63ea011ae75d464f7fd926c36e508ede"},
}
CHECKS=0
READS={}
OUTPUTS={}
OUT=None
BASE=None
NATIVE_ROOT=None
PURE=None
def need(value,code):
    global CHECKS
    CHECKS+=1
    if not value:raise RuntimeError(code)

def tick(final=False):
    need(time.monotonic()-START<(WHOLE if final else WHOLE-RESERVE),"INTAKE_WHOLE_AND_FINAL_RESERVE")

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def git_blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def encoded(value):
    return (json.dumps(value,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode()

def strict_json(raw):
    def pairs(items):
        d={}
        for k,v in items:need(k not in d,"DUPLICATE_JSON_KEY");d[k]=v
        return d
    def invalid(v):raise RuntimeError("NONFINITE_JSON")
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)

def utc(value):
    need(isinstance(value,str),"UTC_STRING")
    d=datetime.fromisoformat(value.replace("Z","+00:00"))
    need(d.utcoffset() is not None and d.utcoffset().total_seconds()==0,"UTC_OFFSET")
    return d

def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")

def identity(s):
    return tuple(getattr(s,k) for k in ("st_dev","st_ino","st_size","st_mode","st_uid","st_gid","st_nlink","st_mtime_ns","st_ctime_ns"))

def read_file(path,maximum=META_CAP,expected=None,final=False):
    tick(final)
    p=Path(path);s=p.lstat()
    need(p.is_absolute() and p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode)
         and s.st_nlink==1 and s.st_uid==os.getuid() and 0<=s.st_size<=maximum,"CANONICAL_OWNED_ORIGINAL_FILE")
    with p.open("rb") as f:
        need(identity(os.fstat(f.fileno()))==identity(s),"ORIGINAL_OPEN_IDENTITY")
        raw=f.read(maximum+1)
        need(identity(os.fstat(f.fileno()))==identity(s),"ORIGINAL_DESCRIPTOR_STABLE")
    need(len(raw)==s.st_size and identity(p.lstat())==identity(s),"ORIGINAL_FULL_READ_STABLE")
    pin={"path":str(p),"bytes":len(raw),"sha256":digest(raw)}
    if expected is not None:
        need(set(expected) in ({"bytes","sha256"},{"path","bytes","sha256"}),"EXACT_PIN_FIELDS")
        need(len(raw)==expected["bytes"] and pin["sha256"]==expected["sha256"],"EXACT_ORIGINAL_PIN")
        if "path" in expected:need(str(p)==expected["path"],"EXACT_ORIGINAL_PATH")
    old=READS.get(str(p))
    if old is not None:need(old=={"pin":pin,"metadata":identity(s)},"REPEATED_INPUT_UNCHANGED")
    READS[str(p)]={"pin":pin,"metadata":identity(s)}
    return raw

def save(name,raw):
    need(OUT is not None and Path(name).name==name and name not in OUTPUTS,"CREATE_ONLY_OUTPUT_NAME")
    need(sum(v["bytes"] for v in OUTPUTS.values())+len(raw)<=OUTPUT_CAP,"BOUNDED_OUTPUT")
    p=OUT/name
    with p.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==raw and p.stat().st_uid==os.getuid(),"OUTPUT_FULL_READBACK")
    pin={"path":str(p),"bytes":len(raw),"sha256":digest(raw)}
    OUTPUTS[name]=pin
    return pin

def provider(value):
    for _ in range(8):
        need(isinstance(value,dict),"PROVIDER_OBJECT")
        need(value.get("isError") is not True,"PROVIDER_TOOL_NOT_ERROR")
        if "structuredContent" in value and isinstance(value["structuredContent"],dict):
            value=value["structuredContent"];continue
        if isinstance(value.get("content"),str):
            value=strict_json(value["content"]);continue
        return value
    raise RuntimeError("PROVIDER_WRAPPER_DEPTH")

def tree_hash(rows):
    root={}
    for r in rows:
        p=r["path"];parts=p.split("/")
        need(p and not p.startswith("/") and all(x not in ("",".","..") for x in parts),"SAFE_SOURCE_PATH")
        node=root
        for part in parts[:-1]:
            node=node.setdefault(part,{})
            need(isinstance(node,dict),"SOURCE_TREE_FILE_DIRECTORY_COLLISION")
        need(parts[-1] not in node,"UNIQUE_SOURCE_PATH")
        mode=r["mode"];oid=r.get("blob",r.get("sha"))
        need(mode in ("100644","100755","120000") and re.fullmatch(r"[0-9a-f]{40}",oid),"GIT_BLOB_ROW")
        node[parts[-1]]=(mode,oid)
    def descend(node):
        tick()
        result=[]
        for name,row in node.items():
            if isinstance(row,dict):mode,oid,key="40000",descend(row),(name+"/").encode()
            else:mode,oid=row;key=name.encode()
            result.append((key,mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(oid)))
        raw=b"".join(row for _,row in sorted(result))
        return hashlib.sha1(b"tree "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    return descend(root)

def run_identity(run):
    need(run["id"]==RUN and run["head_sha"]==DOCS and run["run_attempt"]==1
         and run["status"]=="completed" and run["conclusion"]=="success" and run["event"]=="push","ORIGINAL_RUN_SUCCESS_IDENTITY")
    need(run["repository"]["full_name"]==REPO and run["path"]==".github/workflows/docs-smoke-test.yml","ORIGINAL_RUN_REPOSITORY_WORKFLOW")

def artifact_identity(row,role):
    aid,name,size,sha=ARTIFACTS[role]
    need(row["id"]==aid and row["name"]==name and row["size_in_bytes"]==size
         and row["digest"]=="sha256:"+sha and row["expired"] is False,"ORIGINAL_ARTIFACT_IDENTITY")
    need(row["workflow_run"]["id"]==RUN and row["workflow_run"]["head_sha"]==DOCS,"ORIGINAL_ARTIFACT_RUN_JOIN")

def native_admission(binding_path,binding_sha):
    global BASE,NATIVE_ROOT,OUT,PURE
    need(os.name=="posix" and sys.platform=="linux" and os.getuid()!=0 and sys.version_info[:2]==(3,12),"NATIVE_LINUX_PYTHON312_UNPRIVILEGED")
    need(os.environ.get("GITHUB_REPOSITORY")==REPO and os.environ.get("GITHUB_EVENT_NAME")=="create","REAL_NATIVE_CONTROLLER")
    need(os.environ.get("GITHUB_REF")=="refs/heads/"+BRANCH and re.fullmatch(r"[0-9a-f]{40}",os.environ.get("GITHUB_SHA","")),"EXACT_NATIVE_BRANCH_HEAD")
    need("GH_TOKEN" not in os.environ,"NO_ACQUISITION_TOKEN_IN_INTAKE")
    memory=Path("/proc/meminfo").read_text()
    available=int(re.search(r"^MemAvailable:\s*(\d+)\s+kB$",memory,re.M).group(1))*1024
    temporary=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(available>=MEMORY_FLOOR and shutil.disk_usage(temporary).free>=DISK_FLOOR,"NATIVE_FILE_ONLY_RESOURCE_FLOORS")
    BASE=Path(__file__).resolve(strict=True).parent
    need(BASE.stat().st_uid==os.getuid() and str(BASE).startswith(str(Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True))+"/"),"OWNED_CONTROL_SOURCE_ROOT")
    bp=Path(binding_path).absolute()
    need(bp==BASE/"binding.original.json","EXACT_BINDING_LOCATION")
    raw=read_file(bp)
    need(digest(raw)==binding_sha and re.fullmatch(r"[0-9a-f]{64}",binding_sha),"EXACT_BINDING_HASH")
    b=strict_json(raw)
    need(set(b)=={"schema","status","inputs","owner","review","acquirer","profile"} and
         b["schema"]=="cherri-current-docs-native-intake-binding/1" and b["status"]=="BOUND","BOUND_CLOSED_SCHEMA")
    need(b["inputs"]==INPUTS and b["acquirer"]==ACQUIRER,"REVIEWED_FIXED_SOURCE_BINDINGS")
    need(b["profile"]=={"wholeSeconds":WHOLE,"cleanupSeconds":CLEANUP,"finalReserveSeconds":RESERVE,
         "memoryFloorBytes":MEMORY_FLOOR,"diskFloorBytes":DISK_FLOOR,"metadataMemberCapBytes":META_CAP,
         "siteMemberCapBytes":SITE_CAP,"totalInflatedBytesCap":TOTAL_CAP,"memberCountCap":10000,"outputCapBytes":OUTPUT_CAP},"EXACT_NEW_FILE_ONLY_PROFILE")
    active=read_file(Path(__file__).resolve(strict=True),expected=b["owner"])
    stop=b'raise SystemExit("DISABLED_CURRENT_DOCS_NATIVE_INTAKE")\n'
    need(not active.startswith(stop),"EXACT_STOP_REMOVAL")
    review_raw=read_file(BASE/"source-review.original.json",expected=b["review"])
    review=strict_json(review_raw)
    need(review["status"]=="PASS_SOURCE_ONLY_CURRENT_DOCS_NATIVE_INTAKE" and
         review["ownerTemplateSHA256"]==digest(stop+active) and
         review["purePredicatesSHA256"]==INPUTS["original_pure_predicates.py"]["sha256"],"ACTUAL_SOURCE_REVIEW_JOIN")
    read_file(BASE.parent/"p10r15_original_artifact_acquisition.py",expected=ACQUIRER)
    data={name:read_file(BASE/name,expected=pin) for name,pin in INPUTS.items()}
    spec=importlib.util.spec_from_file_location("cherri_original_docs_predicates",BASE/"original_pure_predicates.py")
    PURE=importlib.util.module_from_spec(spec);spec.loader.exec_module(PURE)
    NATIVE_ROOT=temporary/ROOT_NAME
    need(NATIVE_ROOT.resolve(strict=True)==NATIVE_ROOT and NATIVE_ROOT.stat().st_uid==os.getuid(),"OWNED_ORIGINAL_ACQUISITION_ROOT")
    OUT=NATIVE_ROOT/"intake-01"
    need(not OUT.exists() and not OUT.is_symlink(),"CREATE_ONLY_INTAKE_OUTPUT")
    OUT.mkdir(mode=0o700)
    save("binding.original.json",raw);save("intake.executed.original.py",active)
    save("source-review.original.json",review_raw)
    for name,body in data.items():save(name,body)
    return b,data,available

def acquire_originals(providers):
    archives={};receipts={}
    for role,(aid,name,size,sha) in ARTIFACTS.items():
        folder=NATIVE_ROOT/"acquisition"/role
        need(folder.resolve(strict=True)==folder and folder.stat().st_uid==os.getuid(),"CANONICAL_ACQUISITION_ROLE")
        receipt_raw=read_file(folder/"result.original.json")
        receipt=strict_json(receipt_raw)
        need(receipt["schema"]=="cherri-current-docs-native-original-artifact/1" and
             receipt["status"]=="PASS_EXACT_ORIGINAL_BYTES_ONLY" and receipt["role"]==role and
             receipt["source"]==DOCS and receipt["sourceRun"]==RUN and receipt["sourceAttempt"]==1 and
             receipt["artifactId"]==aid and receipt["artifactName"]==name,"AUTHENTIC_NATIVE_ACQUISITION")
        need(receipt["nativeRun"]==int(os.environ["GITHUB_RUN_ID"]) and
             receipt["nativeAttempt"]==int(os.environ["GITHUB_RUN_ATTEMPT"]) and
             receipt["nativeHead"]==os.environ["GITHUB_SHA"],"ACTUAL_CUSTODY_CONTROLLER_JOIN")
        need(receipt["wholeSeconds"]==90 and receipt["socketSeconds"]==15 and
             receipt["lastNetworkStartBeforeSeconds"]==75 and 0<=receipt["elapsedSeconds"]<90
             and receipt["testExecutions"]==receipt["runtimeExecutions"]==receipt["retryCount"]==0,"ORIGINAL_ACQUISITION_BOUNDS")
        for key,name2 in (("sourceRunMetadata","source-run.provider.original.json"),
                          ("sourceArtifactMetadata","source-artifact.provider.original.json"),("archive","artifact.original.zip")):
            need(receipt[key]["path"]==str(folder/name2),"EXACT_ACQUISITION_OUTPUT_PATH")
        run=strict_json(read_file(folder/"source-run.provider.original.json",expected=receipt["sourceRunMetadata"]))
        artifact=strict_json(read_file(folder/"source-artifact.provider.original.json",expected=receipt["sourceArtifactMetadata"]))
        run_identity(run);artifact_identity(artifact,role)
        for key in ("id","head_sha","run_attempt","event","status","conclusion","path"):
            need(run[key]==providers["run"][key],"FRESH_AND_RETAINED_RUN_JOIN")
        original=next(x for x in providers["artifacts"] if x["id"]==aid)
        for key in ("id","name","size_in_bytes","digest","expired"):
            need(artifact[key]==original[key],"FRESH_AND_RETAINED_ARTIFACT_JOIN")
        raw=read_file(folder/"artifact.original.zip",maximum=size,expected=receipt["archive"])
        need(len(raw)==size and digest(raw)==sha,"COMPLETE_ORIGINAL_ZIP_AUTHORITY")
        archives[role]=raw;receipts[role]=receipt
    return archives,receipts

def zip_members(archives):
    contents={};inventory=[];total=0;count=0
    for role,raw in archives.items():
        rows={};names=set();files=set()
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            for item in archive.infolist():
                tick();count+=1
                name=item.filename
                need(name and "\0" not in name and "\\" not in name and not name.startswith("/"),"SAFE_ZIP_NAME")
                path=PurePosixPath(name.rstrip("/"))
                need(path.as_posix()==name.rstrip("/") and all(p not in ("",".","..") for p in path.parts),"CANONICAL_ZIP_MEMBER")
                normalized=unicodedata.normalize("NFC",name.rstrip("/"))
                need(normalized not in names,"NO_DUPLICATE_NORMALIZED_ZIP_MEMBERS");names.add(normalized)
                need(not item.flag_bits&1 and item.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),"UNENCRYPTED_SUPPORTED_ORIGINAL_ZIP")
                mode=item.external_attr>>16;kind=stat.S_IFMT(mode)
                directory=item.is_dir()
                need(kind in (0,stat.S_IFDIR if directory else stat.S_IFREG),"REGULAR_ORIGINAL_ZIP_MEMBER")
                cap=SITE_CAP if role=="site" else META_CAP
                need(0<=item.file_size<=cap and 0<=item.compress_size<=len(raw),"BOUNDED_ORIGINAL_MEMBER")
                total+=item.file_size
                need(count<=10000 and total<=TOTAL_CAP,"TOTAL_ORIGINAL_ZIP_BOUNDS")
                body=archive.read(item)
                need(len(body)==item.file_size and (zlib.crc32(body)&0xffffffff)==item.CRC,"COMPLETE_MEMBER_CRC_LENGTH")
                if directory:need(not body,"EMPTY_ZIP_DIRECTORY")
                else:files.add(name);rows[name]=body
                inventory.append({"archive":role,"name":name,"directory":directory,"bytes":len(body),
                                  "sha256":digest(body),"crc32":item.CRC,"compression":item.compress_type,
                                  "compressedBytes":item.compress_size,"externalMode":mode})
        for path in files:
            need(not any("/".join(PurePosixPath(path).parts[:i]) in files for i in range(1,len(PurePosixPath(path).parts))),"NO_FILE_DIRECTORY_COLLISION")
        contents[role]=rows
    return contents,inventory,total

def source_and_provider_inputs(data):
    bundle=strict_json(data["source-authorities.original.json"])
    need(bundle["schema"]=="cherri-docs-native-intake-source-authorities/1" and
         bundle["compilerSource"]==SOURCE and bundle["compilerTree"]==SOURCE_TREE and
         bundle["docsSource"]==DOCS and bundle["docsTree"]==DOCS_TREE,"EXACT_SOURCE_TUPLE")
    need(len(bundle["compilerMap"])==8450 and len(bundle["docsMap"])==116 and
         tree_hash(bundle["compilerMap"])==SOURCE_TREE and tree_hash(bundle["docsMap"])==DOCS_TREE,"COMPLETE_PROVIDER_MERKLE_TREES")
    need(sum(r["path"].endswith(".go") or r["path"] in ("go.mod","go.sum") for r in bundle["compilerMap"])==1162,"GO_ROOT_MODULE_READSET_COUNT")
    maps={kind:{r["path"]:r for r in bundle[kind+"Map"]} for kind in ("compiler","docs")}
    for kind,count in (("compiler",9),("docs",20)):
        need(len(bundle[kind])==count,"SELECTED_SOURCE_BODY_COUNT")
        for name,text in bundle[kind].items():
            raw=text.encode();row=maps[kind][name];pin=bundle["selectedPins"][kind+"/"+name]
            need(row["mode"] in ("100644","100755") and len(raw)==row.get("bytes",row.get("size")) and
                 git_blob(raw)==row.get("blob",row.get("sha"))==pin["blob"] and
                 len(raw)==pin["bytes"] and digest(raw)==pin["sha256"],"FULL_SELECTED_SOURCE_BYTES")
    for kind,sha,tree,parent in (("compiler",SOURCE,SOURCE_TREE,"cb123984ed91f99a8e26e7e3d25adb77c40cc0f4"),
                                 ("docs",DOCS,DOCS_TREE,"141ca10d549af339e17def2b0c3bb6a45ec65d86")):
        commit=provider(strict_json(data[kind+"-commit.provider.original.json"]))
        need(commit["sha"]==sha and commit["tree"]["sha"]==tree and
             [x["sha"] for x in commit["parents"]]==[parent],"EXACT_PROVIDER_COMMIT_ANCESTRY")
    run=provider(strict_json(data["run.provider.original.json"]))
    if "workflow_runs" in run:
        need(run["total_count"]==len(run["workflow_runs"])==1,"SINGLE_ORIGINAL_DOCS_RUN");run=run["workflow_runs"][0]
    run_identity(run)
    jobs=provider(strict_json(data["jobs.provider.original.json"]))["jobs"]
    need({x["id"] for x in jobs}=={142240937928,142240938359} and len(jobs)==2,"EXACT_ORIGINAL_TWO_JOBS")
    for job in jobs:
        need(job["run_id"]==RUN and job["status"]=="completed" and job["conclusion"]=="success","ACTUAL_ORIGINAL_JOB_SUCCESS")
        need(job["steps"] and all(s["status"]=="completed" and s["conclusion"]=="success" for s in job["steps"]),"ALL_ORIGINAL_STEPS_SUCCESS")
    artifacts=provider(strict_json(data["artifacts.provider.original.json"]))["artifacts"]
    need(len(artifacts)==3 and {x["id"] for x in artifacts}=={r[0] for r in ARTIFACTS.values()},"EXACT_THREE_ORIGINAL_ARTIFACTS")
    for role in ARTIFACTS:artifact_identity(next(x for x in artifacts if x["id"]==ARTIFACTS[role][0]),role)
    return bundle,maps,{"run":run,"jobs":jobs,"artifacts":artifacts}

def read_log(raw,role):
    lines=[];continuations=[];observed=[]
    expected=["/home/runner/work/_temp/cherri-docs-site-evidence.json",
              "/home/runner/work/_temp/cherri-docs-site-controls.json",""]
    for line in raw.decode("utf-8-sig").splitlines():
        match=re.fullmatch(r"(\d{4}-\d\d-\d\dT\S+Z) (.*)",line)
        if match is None:
            # Actual upload-artifact multiline path formatting; these are not
            # process records and receive no invented timestamp.
            need(role=="site" and continuations and line==continuations.pop(0),"EXACT_ORIGINAL_LOG_MULTILINE_PATH")
            observed.append(line);lines.append((None,line));continue
        need(not continuations,"COMPLETE_ORIGINAL_MULTILINE_PATH")
        when,text=utc(match[1]),match[2];lines.append((when,text))
        if role=="site" and text=="  path: /home/runner/work/_temp/cherri-docs-site":
            need(not observed,"UNIQUE_SITE_UPLOAD_PATH_BLOCK");continuations=list(expected)
    times=[when for when,_ in lines if when is not None]
    need(not continuations and observed==(expected if role=="site" else []),"EXACT_ORIGINAL_LOG_CONTINUATIONS")
    need(times and all(times[i]<=times[i+1] for i in range(len(times)-1)),"ORDERED_ORIGINAL_LOG_TIMES")
    return lines

def named_python_controls(lines,inventories):
    actual=[]
    for _,text in lines:
        m=re.fullmatch(r"(test_\w+) \(__main__\.(\w+)\.(test_\w+)\) \.\.\. (.+)",text)
        if m:
            need(m[1]==m[3] and m[4]=="ok","ACTUAL_PYTHON_NAMED_PASS")
            actual.append({"class":m[2],"method":m[1]})
    expected=inventories["smoke"]+inventories["reference"]
    key=lambda r:(r["class"],r["method"])
    need(Counter(map(key,actual))==Counter(map(key,expected)) and len(actual)==35,"EXACT_SMOKE15_REFERENCE20_NAMES")
    summaries=[int(m[1]) for _,t in lines if (m:=re.fullmatch(r"Ran (\d+) tests? in [0-9.]+s",t))]
    need(summaries==[15,20] and sum(t=="OK" for _,t in lines)==2,"TWO_COMPLETE_PYTHON_SUITES")
    return {"smoke":inventories["smoke"],"reference":inventories["reference"],"allNamedPassedOnce":True,"skipped":0}

def witness(raw,w,expected_path):
    need(w["path"]==expected_path and w["bytes"]==len(raw) and w["sha256"]==digest(raw),"ORIGINAL_MEMBER_WITNESS")
    need(type(w["device"]) is int and w["device"]>=0 and type(w["inode"]) is int and
         w["inode"]>0 and type(w["mtime_ns"]) is int and w["mtime_ns"]>0,"ORIGINAL_PRODUCER_FILE_METADATA")

def source_snapshot(state,phase,rows,members,bundle,maps,output_root):
    for role,sha,source_files in (("compiler",SOURCE,PURE.COMPILER_FILES),("docs",DOCS,PURE.DOCS_FILES)):
        s=state[role];root=s["root"]
        need(PurePosixPath(root).is_absolute() and ".." not in PurePosixPath(root).parts and
             root.startswith("/home/runner/work/") and s["head"]==sha and s["clean"] is True,"ORIGINAL_SOURCE_ROOT_HEAD_CLEAN")
        streams={}
        commands={
            "head":["rev-parse","HEAD"],"root":["rev-parse","--show-toplevel"],
            "status":["status","--porcelain=v1","--untracked-files=all","--ignored=matching"],
            "stage":["ls-files","--stage","-z"],"flags":["ls-files","-v","-z"],
        }
        for label,args in commands.items():
            row=rows[phase+"-"+role+"-"+label]
            need(row["command"]==["git","--no-replace-objects",*args] and row["cwd"]==root and row["budget_seconds"]==15,"EXACT_ORIGINAL_SOURCE_COMMAND")
            streams[label]=members[row["label"]+".stdout.original"]
        need(streams["head"].decode().strip()==sha and streams["root"].decode().strip()==root and not streams["status"],"ACTUAL_SOURCE_METADATA_STREAMS")
        need(digest(streams["stage"])==s["tracked_stage_sha256"] and digest(streams["flags"])==s["tracked_flags_sha256"],"ORIGINAL_INDEX_STREAM_DIGESTS")
        stage={}
        for item in streams["stage"].split(b"\0"):
            if not item:continue
            fields,path=item.split(b"\t",1);mode,oid,level=fields.decode().split();name=path.decode()
            need(level=="0" and name not in stage,"EXACT_UNMERGED_FREE_INDEX")
            stage[name]=(mode,oid)
        expected={path:(r["mode"],r.get("blob",r.get("sha"))) for path,r in maps[role].items()}
        need(stage==expected,"COMPLETE_ORIGINAL_INDEX_PROVIDER_JOIN")
        flags={}
        for item in streams["flags"].split(b"\0"):
            if not item:continue
            need(item.startswith(b"H "),"NO_HIDDEN_SKIP_WORKTREE_SOURCE")
            name=item[2:].decode();need(name not in flags,"UNIQUE_INDEX_FLAG_NAME");flags[name]="H"
        need(set(flags)==set(stage),"FULL_SOURCE_FLAG_INVENTORY")
        need(set(s["files"])==set(source_files),"EXACT_ORIGINAL_SELECTED_READSET")
        for path,w in s["files"].items():
            raw=bundle[role][path].encode();witness(raw,w,root+"/"+path)
            need(w["git_blob"]==git_blob(raw)==expected[path][1],"ORIGINAL_SELECTED_SOURCE_BLOB")
    docsroot=state["docs"]["root"];srcroot=state["compiler"]["root"]
    cache=state["cache"];binary=cache["binary"];cache_root=str(PurePosixPath(srcroot).parent)
    need(PurePosixPath(srcroot).name=="src" and binary["path"]==cache_root+"/cherri","EXACT_DOCS_CACHE_LAYOUT")
    receipt=cache["receipt"];expected_receipt={"formatVersion":1,"compilerRepository":"https://github.com/davidpovarsky/cherri.git",
        "compilerCommit":SOURCE,"binarySha256":binary["sha256"],"vcsModified":False}
    need(receipt==expected_receipt and re.fullmatch(r"[0-9a-f]{64}",binary["sha256"]) and binary["bytes"]>0,"ORIGINAL_CACHE_SOURCE_BINARY_RECEIPT")
    cached_raw=members[phase+"-compiler-cache-receipt.original.json"]
    need(strict_json(cached_raw)==receipt,"COMPLETE_ORIGINAL_CACHE_RECEIPT")
    witness(cached_raw,cache["receipt_file"],cache_root+"/compiler-receipt.json")
    commands=[
        (["git","rev-parse","HEAD"],srcroot),
        (["git","status","--porcelain","--untracked-files=all","--ignored=matching"],srcroot),
        (["git","remote","get-url","origin"],srcroot),
        (["go","version","-m",binary["path"]],docsroot),
    ]
    stdout=[]
    for i,(argv,cwd) in enumerate(commands,1):
        row=rows[phase+"-cache-"+str(i)]
        need(row["command"]==argv and row["cwd"]==cwd and row["budget_seconds"]==15,"ORIGINAL_CACHE_INSPECTOR_ARGV")
        stdout.append(members[row["label"]+".stdout.original"])
    need(stdout[0].decode().strip()==SOURCE and not stdout[1].strip() and
         stdout[2].decode().strip()==receipt["compilerRepository"],"CACHE_HEAD_STATUS_ORIGIN_STREAMS")
    metadata=stdout[3].decode()
    need(re.search(r"\bbuild\s+vcs.revision="+SOURCE+r"\s*$",metadata,re.M) and
         re.search(r"\bbuild\s+vcs.modified=false\s*$",metadata,re.M),"ORIGINAL_CACHE_BUILDINFO_VCS")
    row=rows[phase+"-docs-origin"]
    need(row["command"]==["git","remote","get-url","origin"] and row["cwd"]==docsroot and row["budget_seconds"]==15,"ORIGINAL_DOCS_ORIGIN_ARGV")
    origin=members[row["label"]+".stdout.original"].decode().strip()
    need(origin==state["docs"]["origin"] and origin in (PURE.DOCS_ORIGIN,PURE.DOCS_ORIGIN+".git"),"DOCS_ORIGIN_SOURCE_JOIN")

def verify_generator(members,bundle,maps,log_lines):
    report=strict_json(members["generation-report.json"])
    need(report["schema"]=="cherri.docs-generated-reference-ci/v1" and report["passed"] is True and
         report["compiler_source"]==SOURCE and report["docs_source"]==DOCS and report["sources_unchanged"] is True
         and report["formal_acceptance_granted"] is False and report["apple_runtime_proved"] is False
         and "error" not in report and "postflight_error" not in report,"COMPLETE_ORIGINAL_GENERATOR_PASS")
    before=strict_json(members["before-source-identities.json"]);after=strict_json(members["after-source-identities.json"])
    need(before==after==report["before"]==report["after"],"EXACT_SOURCE_CACHE_BEFORE_AFTER")
    metadata=lambda phase:[phase+"-cache-"+str(i) for i in range(1,5)]+[phase+"-"+r+"-"+n for r in ("compiler","docs") for n in ("head","root","status","stage","flags")]+[phase+"-docs-origin"]
    expected_labels=metadata("before")+["generate","check","go-controls","trigger-capabilities","trigger-generate","trigger-check"]+metadata("after")
    need(len(expected_labels)==36 and [r["label"] for r in report["processes"]]==expected_labels,"EXACT36_ORIGINAL_PROCESS_ORDER")
    expected_members={label+suffix for label in expected_labels for suffix in (".process.json",".stdout.original",".stderr.original")}
    expected_members.update(("generation-report.json","before-source-identities.json","after-source-identities.json",
                             "before-compiler-cache-receipt.original.json","after-compiler-cache-receipt.original.json",
                             "actions-reference.generated.md","triggers-reference.generated.md"))
    need(set(members)==expected_members and len(members)==115,"EXACT_GENERATOR_MEMBER_INVENTORY")
    root=str(PurePosixPath(report["generated"]["path"]).parent)
    need(PurePosixPath(root).name=="cherri-docs-generation" and root.startswith("/home/runner/work/_temp/"),"EXACT_ORIGINAL_GENERATION_DESTINATION")
    starts={};ends={}
    for when,text in log_lines:
        if text.startswith("DOCS_GENERATOR_START "):
            name=text.split(" ",1)[1];need(name not in starts,"UNIQUE_ACTUAL_PROCESS_START");starts[name]=when
        elif text.startswith("DOCS_GENERATOR_END "):
            value=strict_json(text.split(" ",1)[1]);name=value["label"];need(name not in ends,"UNIQUE_ACTUAL_PROCESS_END");ends[name]=(when,value)
    need(list(starts)==list(ends)==expected_labels,"ORIGINAL_LOG_ALL36_PROCESS_MARKERS")
    rows={};last=utc(report["started_utc"])
    for recorded in report["processes"]:
        label=recorded["label"];row=strict_json(members[label+".process.json"])
        need(row==recorded,"COMPLETE_PROCESS_MEMBER_REPORT_EQUALITY")
        need(row["state"]=="TERMINAL" and row["returncode"]==0 and row["passed"] is True and
             row["timed_out"] is False and row["orphaned_group"] is False and row["cleanup_complete"] is True and
             row["signals"]==[] and "interruption" not in row and "evidence_error" not in row,"ACTUAL_ORIGINAL_GROUP_CLOSED_SUCCESS")
        need(type(row["pid"]) is int and row["pid"]>0 and row["process_group"]==row["pid"],"OWNED_ORIGINAL_PROCESS_GROUP")
        elapsed=row["elapsed_seconds"];limit=row["budget_seconds"]
        need(type(elapsed) in (int,float) and math.isfinite(elapsed) and 0<=elapsed<=limit,"ORIGINAL_PROCESS_ELAPSED_BOUND")
        start,finish=utc(row["started_utc"]),utc(row["finished_utc"])
        need(last<=start<=finish<=utc(report["finished_utc"]),"ORDERED_ORIGINAL_PROCESS_TIMESTAMPS");last=finish
        need(starts[label]>=start and ends[label][0]>=finish and starts[label]<=ends[label][0],"ORIGINAL_LOG_PROCESS_INTERVAL_JOIN")
        need(ends[label][1]=={k:row[k] for k in ("label","passed","returncode","timed_out","elapsed_seconds")},"EXACT_ORIGINAL_PROCESS_END_FACTS")
        for stream in ("stdout","stderr"):
            raw=members[label+"."+stream+".original"]
            witness(raw,row[stream],root+"/"+label+"."+stream+".original")
        rows[label]=row
    source_snapshot(before,"before",rows,members,bundle,maps,root)
    source_snapshot(after,"after",rows,members,bundle,maps,root)
    source=before["compiler"]["root"]
    targets={"action":root+"/actions-reference.generated.md","trigger":root+"/triggers-reference.generated.md"}
    commands=[
      ("generation","generate",["go","run","-p=2","./tools/language-docs",targets["action"]],180),
      ("check","check",["go","run","-p=2","./tools/language-docs","--check",targets["action"]],180),
      ("go_controls","go-controls",["go","test","-p=2","-count=1","-json","-timeout=60s","./tools/language-docs","-run",PURE.TEST_PATTERN],90),
      ("trigger_capabilities","trigger-capabilities",[before["cache"]["binary"]["path"],"--capabilities-json"],15),
      ("trigger_generation","trigger-generate",["go","run","-p=2","./tools/language-docs","--triggers",targets["trigger"]],180),
      ("trigger_check","trigger-check",["go","run","-p=2","./tools/language-docs","--triggers","--check",targets["trigger"]],180),
    ]
    need(set(report["commands"])=={r[0] for r in commands},"EXACT_SIX_ORIGINAL_GENERATOR_COMMANDS")
    for field,label,argv,limit in commands:
        row=rows[label]
        need(report["commands"][field]==row and row["command"]==argv and row["cwd"]==source and row["budget_seconds"]==limit,"EXACT_GENERATION_ARGV_CWD_BUDGET")
    events=PURE.verify_go_events(members["go-controls.stdout.original"],rows["go-controls"])
    need(events==report["go_events"] and len(events["run_once"])==19,"ACTUAL19_GO_IDENTITIES")
    action=members["actions-reference.generated.md"];trigger=members["triggers-reference.generated.md"]
    witness(action,report["generated"],targets["action"]);witness(trigger,report["trigger_generated"],targets["trigger"])
    reference=PURE.verify_reference(action,bundle["compiler"]["docs/language-v2/actions-reference.md"].encode(),bundle["docs"]["fork-language/actions.md"].encode())
    caps=strict_json(members["trigger-capabilities.stdout.original"])
    need(caps["schemaFingerprint"]==SCHEMA_FP and caps["macroFingerprint"]==MACRO_FP and
         caps["codecFingerprint"]==CODEC_FP and caps["triggerFingerprint"]==TRIGGER_FP and caps["actionCount"]==505,"ACTUAL_CAPABILITIES_FINGERPRINTS")
    triggers=PURE.verify_trigger_reference(trigger,bundle["compiler"]["docs/language-v2/triggers-reference.md"].encode(),bundle["docs"]["fork-language/triggers.md"].encode(),caps)
    need(reference==report["reference"] and triggers==report["trigger_reference"],"EXACT_ORIGINAL_REFERENCE_RESULTS")
    return {"report":report,"processes":rows,"source":before,"go":events,"reference":reference,"triggers":triggers,
            "fingerprints":{"schema":SCHEMA_FP,"macro":MACRO_FP,"codec":CODEC_FP,"trigger":TRIGGER_FP}}

def verify_snippets(members,bundle,generation):
    need(set(members)=={"cherri-docs-evidence.json"},"EXACT_SNIPPET_MEMBER")
    receipt=strict_json(members["cherri-docs-evidence.json"])
    need(receipt["formatVersion"]==1 and receipt["compilerCommit"]==SOURCE and receipt["passed"] is True
         and receipt["binarySha256"]==generation["source"]["cache"]["receipt"]["binarySha256"],"SNIPPET_CACHE_BINARY_SOURCE_JOIN")
    need([receipt[k] for k in ("executed","runnable","diagnostic","referenceOnly")]==[57,54,3,526] and
         len(receipt["records"])==583,"EXACT57_EXECUTIONS_AND_REFERENCE_INVENTORY")
    targets=("index.md","fork-language/guide.md","fork-language/migration.md","fork-language/actions.md",
             "fork-language/triggers.md","language/functions.md","language/variables-constants-globals.md")
    fence=re.compile(r"^" + chr(96)*3 + r"(?P<kind>cherri(?:-[a-z]+)*)\s*\r?\n(?P<code>.*?)^" + chr(96)*3 + r"\s*$",re.M|re.S)
    expectation=re.compile(r"<!--\s*cherri-test:\s*(.*?)\s*-->\s*$")
    expected=[];counts=Counter()
    for path in targets:
        content=bundle["docs"][path];generated=path=="fork-language/actions.md"
        for i,match in enumerate(fence.finditer(content),1):
            kind,code=match["kind"],match["code"].strip()
            need(bool(code),"NONEMPTY_AUTHORED_FENCE")
            if generated or kind in ("cherri-legacy","cherri-fragment"):
                row={"file":generation["source"]["docs"]["root"]+"/"+path,"block":i,
                     "classification":"generated-signature" if generated else kind,"sourceSha256":digest(code.encode()),"executed":False}
                expected.append((row,kind,[]));counts["referenceOnly"]+=1;continue
            need(kind in ("cherri","cherri-legacy-run"),"ORIGINAL_FENCE_DIALECT")
            annotation=expectation.search(content[:match.start()]);errors=[]
            if annotation:
                fields=annotation[1].split()
                need(len(fields)>=2 and fields[0]=="diagnostic" and all(re.fullmatch(r"E_[A-Z0-9_]+",x) for x in fields[1:]),"EXACT_DIAGNOSTIC_ANNOTATION")
                errors=fields[1:]
            need(kind!="cherri-legacy-run" or not errors,"LEGACY_NO_V2_DIAGNOSTIC")
            row={"file":generation["source"]["docs"]["root"]+"/"+path,"block":i,
                 "classification":"diagnostic" if errors else "runnable","sourceSha256":digest((code+"\n").encode()),
                 "executed":True,"passed":True}
            expected.append((row,kind,errors));counts["executed"]+=1;counts[row["classification"]]+=1
    need(len(expected)==583 and dict(counts)=={"runnable":54,"executed":57,"referenceOnly":526,"diagnostic":3},"SOURCE_DERIVED_ALL583_FENCES")
    for actual,(minimum,kind,errors) in zip(receipt["records"],expected):
        need(all(actual.get(k)==v for k,v in minimum.items()),"EXACT_AUTHORED_FENCE_RESULT")
        if not minimum["executed"]:
            need(actual==minimum,"REFERENCE_ONLY_NOT_EXECUTED");continue
        if kind=="cherri-legacy-run":
            need(actual.get("dialect")=="legacy" and actual.get("validation")=="actual Legacy compiler parse and compile"
                 and actual["compileExit"]==0 and "checkExit" not in actual and "actualErrors" not in actual,"REAL_LEGACY_COMPILATION")
        else:
            need(actual["expectedErrors"]==actual["actualErrors"]==errors and actual["schemaFingerprint"]==SCHEMA_FP,"EXACT_V2_STRUCTURED_DIAGNOSTICS")
            if errors:
                need(type(actual["checkExit"]) is int and actual["checkExit"]!=0 and type(actual["compileExit"]) is int and
                     actual["compileExit"]!=0 and "unsignedSha256" not in actual and "actionCount" not in actual,"INVALID_SOURCE_REJECTED_WITHOUT_OUTPUT")
                continue
            need(actual["checkExit"]==actual["compileExit"]==0,"REAL_VALID_V2_CHECK_AND_COMPILE")
        need(re.fullmatch(r"[0-9a-f]{64}",actual["unsignedSha256"]) and type(actual["actionCount"]) is int
             and actual["actionCount"]>=0,"ORIGINAL_UNSIGNED_PLIST_RECEIPT")
    return receipt

class VirtualPath:
    """Read-only view: real original ZIP members or exact source-bundle bytes."""
    data={}
    def __init__(self,value):self.value=PurePosixPath(str(value))
    def __truediv__(self,other):return VirtualPath(self.value/str(other))
    def __str__(self):return self.value.as_posix()
    @property
    def name(self):return self.value.name
    def as_posix(self):return self.value.as_posix()
    def relative_to(self,other):return VirtualPath(self.value.relative_to(other.value))
    def is_file(self):return str(self) in self.data
    def exists(self):return self.is_file() or any(k.startswith(str(self).rstrip("/")+"/") for k in self.data)
    def read_bytes(self):
        tick();need(self.is_file(),"ORIGINAL_VIRTUAL_FILE_REQUIRED");return self.data[str(self)]
    def read_text(self,encoding="utf-8"):return self.read_bytes().decode(encoding)
    def glob(self,pattern):
        need(pattern=="*.md","EXACT_SOURCE_VIEW_GLOB")
        prefix=str(self).rstrip("/")+"/"
        for key in sorted(self.data):
            rest=key[len(prefix):] if key.startswith(prefix) else ""
            if rest and "/" not in rest and rest.endswith(".md"):yield VirtualPath(key)

def verify_site(members,bundle,generation,inventory,site_log):
    need("cherri-docs-site-evidence.json" in members and "cherri-docs-site-controls.json" in members,"ORIGINAL_SITE_RECEIPTS")
    files={k[len("cherri-docs-site/"):]:v for k,v in members.items() if k.startswith("cherri-docs-site/")}
    need(files and len(files)+2==len(members),"EXACT_SITE_ARCHIVE_SCOPE")
    VirtualPath.data={"/source/"+k:v.encode() for k,v in bundle["docs"].items()}
    VirtualPath.data.update({"/site/"+k:v for k,v in files.items()})
    PURE.Path=VirtualPath
    computed=PURE.verify_site_original_bytes(VirtualPath("/site"),VirtualPath("/source"),generation["source"]["docs"])
    original=strict_json(members["cherri-docs-site-evidence.json"])
    need(computed==original and original["docsCommit"]==DOCS and original["compilerCommit"]==SOURCE and
         original["sourceTreeClean"] is True and original["sitePublished"] is False,"EXACT_ORIGINAL_SITE_RECEIPT")
    need([original[k] for k in ("nativeActionCount","renderedReferenceSignatures","searchEntries","actionSearchEntries","triggerFamilyCount","triggerSearchEntries")]==[505,522,81,21,28,30],"EXACT_SITE_REFERENCE_SEARCH_INVENTORY")
    controls=strict_json(members["cherri-docs-site-controls.json"])
    need(controls["formatVersion"]==1 and controls["docsCommit"]==DOCS and controls["compilerCommit"]==SOURCE
         and controls["passed"]==9 and controls["failed"]==controls["skipped"]==0 and
         controls["artifactsRestoredExactly"] is True and len(controls["controls"])==9,"ALL_ORIGINAL_SITE_CORRUPTION_CONTROLS")
    need([r["name"] for r in controls["controls"]]==[r["name"] for r in inventory["site"]],"EXACT_SITE_CONTROL_ORDER")
    for row,expected in zip(controls["controls"],inventory["site"]):
        need(row["rejected"] is True and expected["diagnosticContains"] in row["diagnostic"],"CAUSAL_SITE_REJECTION_DIAGNOSTIC")
    text="\n".join(t for _,t in site_log)
    decoder=json.JSONDecoder();objects=[]
    for m in re.finditer(r"(?m)^\{$",text):
        try:value,end=decoder.raw_decode(text[m.start():])
        except ValueError:continue
        if isinstance(value,dict) and "formatVersion" in value:objects.append(value)
    need(sum(x==original for x in objects)==1 and sum(x==controls for x in objects)==1,"WHOLE_SITE_LOG_ORIGINAL_RECEIPTS_JOIN")
    return {"original":original,"controls":controls,"memberFiles":len(files),
            "allMembersReadAndRechecked":True,"restorationClaimSource":"Original nine-control producer receipt; final original built members independently re-evaluated.",
            "sourceCleanClaimSource":"Original site producer receipt joined to independent original generator HEAD/status for the same immutable Dda6."}

def audit(event,args):
    if event.startswith(("subprocess.","socket.","os.spawn","os.exec")) or event in ("os.system","os.fork","os.forkpty","pty.spawn"):
        raise RuntimeError("FILE_ONLY_NO_CHILD_OR_NETWORK")

def main():
    global OUT
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binding",required=True)
    parser.add_argument("binding_sha256")
    args=parser.parse_args()
    def alarm(signum,frame):raise TimeoutError("FILE_ONLY_INTAKE_WHOLE300")
    signal.signal(signal.SIGALRM,alarm);signal.alarm(WHOLE)
    sys.addaudithook(audit)
    report={"schema":"cherri-current-docs-native-artifact-intake/1","status":"FAIL","source":SOURCE,"sourceTree":SOURCE_TREE,
        "docs":DOCS,"docsTree":DOCS_TREE,"sourceRun":RUN,"sourceAttempt":1,"startedAt":stamp(),"wholeSeconds":WHOLE,
        "cleanupSeconds":CLEANUP,"finalReserveSeconds":RESERVE,"testExecutions":0,"compilerExecutions":0,
        "gitExecutions":0,"networkRequests":0,"siteBuilds":0,"childProcesses":0,"formalAcceptanceGranted":False,
        "sitePublished":False,"nativeAcceptance":False}
    stage="admission";error=None;closing_error=None
    try:
        binding,data,memory=native_admission(args.binding,args.binding_sha256)
        report["nativeController"]={"run":int(os.environ["GITHUB_RUN_ID"]),"attempt":int(os.environ["GITHUB_RUN_ATTEMPT"]),"head":os.environ["GITHUB_SHA"],"branch":BRANCH}
        report["admissionMemoryAvailableBytes"]=memory
        stage="source-provider"
        bundle,maps,providers=source_and_provider_inputs(data)
        inventories=strict_json(data["python-control-inventories.original.json"])
        stage="original-acquisition-and-zips"
        archives,receipts=acquire_originals(providers)
        members,member_inventory,total=zip_members(archives)
        report["originalAcquisitions"]={k:{"artifactId":v["artifactId"],"archive":v["archive"],"nativeRun":v["nativeRun"]} for k,v in receipts.items()}
        report["memberInventory"]=save("member-inventory.original.json",encoded(member_inventory))
        report["members"]=len(member_inventory);report["totalInflatedBytes"]=total
        stage="original-log-controls"
        smoke_log=read_log(data["smoke.log.original"],"smoke");site_log=read_log(data["site.log.original"],"site")
        python=named_python_controls(smoke_log,inventories)
        report["pythonControls"]=save("python-controls.original.json",encoded(python))
        stage="generator-process-source-reference"
        generation=verify_generator(members["generator"],bundle,maps,smoke_log)
        report["generatorJoins"]=save("generator-joins.original.json",encoded(generation))
        stage="snippet-source-execution"
        snippets=verify_snippets(members["snippet"],bundle,generation)
        report["snippetJoins"]=save("snippet-joins.original.json",encoded(snippets))
        stage="site-original-bytes"
        site=verify_site(members["site"],bundle,generation,inventories,site_log)
        report["siteJoins"]=save("site-joins.original.json",encoded(site))
        report["counts"]={"originalGeneratorGroups":36,"goParents":4,"goNamedIdentities":19,"examples":57,
            "runnableExamples":54,"diagnosticExamples":3,"referenceOnlyFences":526,"smokeControls":15,
            "referenceControls":20,"siteControls":9,"nativeActions":505,"compilerMacros":17,"referenceHeadings":522,
            "triggerFamilies":28,"searchEntries":81,"actionSearchEntries":21,"triggerSearchEntries":30}
        report["sourceFiles"]={"compiler":8450,"compilerGoAndRootModules":1162,"docs":116,"compilerOriginalWitnesses":9,"docsOriginalWitnesses":9}
        report["fingerprints"]=generation["fingerprints"]
        report["binaryScope"]="Original Docs cache binary SHA and original provenance receipts joined; these artifacts do not retain that executable or per-example plist bodies."
        report["sourceScope"]="Exact current Dda6/S10fb artifact evidence only; no deployment, installed consumer or final compiler acceptance."
        tick()
    except BaseException as exc:
        error=type(exc).__name__+": "+str(exc)
    finally:
        try:
            for path,row in list(READS.items()):
                raw=read_file(path,maximum=max(META_CAP,row["pin"]["bytes"]),expected=row["pin"],final=True)
                need(digest(raw)==row["pin"]["sha256"],"ALL_INPUTS_CLOSING_FULL_READBACK")
            report["allInputsUnchanged"]=True;report["closingInputCount"]=len(READS)
            tick(final=True)
        except BaseException as exc:closing_error=type(exc).__name__+": "+str(exc)
        report.update(error=error,closingError=closing_error,stage=stage,checks=CHECKS,finishedAt=stamp(),elapsedSeconds=time.monotonic()-START)
        report["status"]="PASS_EXACT_CURRENT_DOCS_ORIGINAL_ARTIFACTS" if error is None and closing_error is None else "FAIL"
        if OUT is not None:
            report["inputPins"]=save("input-pins.original.json",encoded(READS))
            report["outputs"]=dict(OUTPUTS)
            pin=save("result.original.json",encoded(report))
            directory=os.open(OUT,os.O_DIRECTORY);os.fsync(directory);os.close(directory)
            print("CHERRI_DOCS_NATIVE_INTAKE_V1 "+json.dumps({"result":pin,"status":report["status"],"error":error,"closingError":closing_error,"counts":report.get("counts")},sort_keys=True),flush=True)
        else:
            print("CHERRI_DOCS_NATIVE_INTAKE_V1 "+json.dumps({"status":"FAIL_BEFORE_OUTPUT","stage":stage,"error":error,"closingError":closing_error},sort_keys=True),flush=True)
        signal.alarm(0)
    return 0 if report["status"]=="PASS_EXACT_CURRENT_DOCS_ORIGINAL_ARTIFACTS" else 1

if __name__=="__main__":
    raise SystemExit(main())
