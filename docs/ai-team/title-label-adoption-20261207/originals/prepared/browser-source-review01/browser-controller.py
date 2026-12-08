from pathlib import Path
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
ROOT = Path("/mnt/development/projects/cherri-continuous-preview-title-site-11243ca6")
CANDIDATE = ROOT / "source"
BASELINE = Path("/mnt/development/projects/cherri-continuous-docs717-11243ca6/source")
DRIVER = CANDIDATE / "scripts/test_preview_title_labels.mjs"
DRIVER_SHA = "e68b5edc61626ca6119e05e121f5c72dd7da0ce18d2ec2b28453fde256144cc2"
HELPER = Path("/mnt/development/projects/cherri-final-native-references-af233cf2/tools/ci/distinct_functions/owned_source_process.py")
HELPER_SHA = "4672474ddb270a5857914041ebb279f20431f87e9da173e6cd8bf83b3fb11c85"
BROWSER_RECEIPT = Path("/mnt/development/projects/cherri-continuous-preview-header-site-11243ca6/evidence/browser-restore01/receipt.original.json")
BROWSER_SHA = "24eb0a14de64ab0c9c2e283a5512ca817db64af8fd853cdb4d818f19a8e23b9b"
REVIEW = Path("/mnt/development/projects/agent-evidence/cherri-continuous-root-11243ca6/title-component-root-acceptance02/receipt.json")
REVIEW_SHA = "49238b56a4d412e5e9e981f23ec5ac55cb49ab1c4607e6218929c063646ada16"
PLAYWRIGHT = Path("/mnt/development/projects/cherri-final-presentation-af233cf2/browser-tools/node_modules/playwright")
MAX_EVIDENCE = 64 * 1024 * 1024
MAX_RSS = 1024 * 1024 * 1024
DISK_FLOOR = 1024 * 1024 * 1024

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def git(repo, *arguments):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(repo), *arguments], timeout=15)

def source_state(source):
    names = set(git(source, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split(b"\0"))
    return {
        "head": git(source, "rev-parse", "HEAD").decode().strip(),
        "status": git(source, "status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching").decode(),
        "origin": git(source, "remote", "get-url", "origin").decode().strip(),
        "files": {os.fsdecode(name): sha(source / os.fsdecode(name)) for name in sorted(names) if name},
    }

parser = argparse.ArgumentParser()
parser.add_argument("--plan", type=Path, required=True)
parser.add_argument("--plan-sha", required=True)
args = parser.parse_args()
assert sha(args.plan) == args.plan_sha
plan = json.loads(args.plan.read_text())
assert plan["schema"] == "cherri-title-site-browser-plan/1" and plan["frozen"] is True
assert plan["phase"] in ("baseline01", "candidate01")
phase = plan["phase"]
source = BASELINE if phase == "baseline01" else CANDIDATE
assert plan["source"] == str(source) and plan["driver"] == str(DRIVER)
assert sha(DRIVER) == DRIVER_SHA
assert sha(HELPER) == HELPER_SHA
assert sha(REVIEW) == REVIEW_SHA
assert json.loads(REVIEW.read_text())["status"] == "PASS_COMPONENT_SOURCE_AND_ACTUAL_BROWSER_SCOPE"
assert sha(__file__) == plan["controllerSHA256"]
assert set(plan["sourceRoots"]) == {str(BASELINE), str(CANDIDATE)}
control = ROOT / "evidence" / (phase + "-process")
target = ROOT / "evidence" / phase
assert not control.exists() and not target.exists()
before = {path: source_state(Path(path)) for path in plan["sourceRoots"]}
assert before == plan["sourceRoots"], "Frozen baseline/candidate source differs"
assert before[str(BASELINE)]["head"] == "19a9ca09261003f59cd7b350435746ccb3038012"
assert before[str(BASELINE)]["status"] == ""
assert before[str(CANDIDATE)]["head"] == "8146b77c68a880cdb0337c407e8bc46eb853d4e0"
assert all(row["origin"] == "https://github.com/davidpovarsky/cherrilang.org.git" for row in before.values())
external_before = {path: sha(path) for path in plan["external"]}
assert external_before == plan["external"], "Frozen dependency/package/review pin differs"
restoration = json.loads(BROWSER_RECEIPT.read_text())
assert restoration["status"] == "PASS_EXACT_ORIGINAL_BROWSER_RESTORED" and restoration["matchesOriginal"] is True
browser = restoration["executable"]
assert sha(browser["path"]) == browser["sha256"] == BROWSER_SHA
assert {0, 1} <= os.sched_getaffinity(0)
mem = {line.split(":")[0]: int(line.split(":")[1].split()[0]) * 1024
       for line in Path("/proc/meminfo").read_text().splitlines()}
admission = {
    "atUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "allocation": "Execute only after root's explicit allocation for this exact frozen plan; three NEW website cases only.",
    "phase": phase, "assignedCPUs": [0, 1],
    "diskFreeBytes": shutil.disk_usage(ROOT).free,
    "memoryAvailableBytes": mem["MemAvailable"],
    "evidenceLimitBytes": MAX_EVIDENCE, "rssLimitBytes": MAX_RSS,
    "preservedDiskFloorBytes": DISK_FLOOR,
    "childSeconds": 60, "wholeSeconds": 90, "cleanupSeconds": 5, "finalReserveSeconds": 10,
}
assert admission["diskFreeBytes"] >= MAX_EVIDENCE + DISK_FLOOR
assert admission["memoryAvailableBytes"] >= MAX_RSS
spec = importlib.util.spec_from_file_location("title_site_owned_original", HELPER)
helper = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = helper
spec.loader.exec_module(helper)
control.mkdir()
helper.original(control / "admission.original.json", admission)
helper.original(control / "producer.original.py", Path(__file__).read_bytes())
helper.original(control / "plan.original.json", args.plan.read_bytes())
helper.original(control / "source-before.original.json", before)
helper.original(control / "external-before.original.json", external_before)
environment = dict(
    os.environ, PREVIEW_SITE_ROOT=str(source), PREVIEW_EVIDENCE=str(target),
    PLAYWRIGHT_MODULE=str(PLAYWRIGHT), CHROMIUM_EXECUTABLE=browser["path"],
    PYTHONDONTWRITEBYTECODE="1",
)
ownership = {"pid": None, "startTicks": None, "peakRSSBytes": 0, "samples": 0}

def journal(event, row):
    if event == "started":
        pid = row["pid"]
        raw = (Path("/proc") / str(pid) / "stat").read_text()
        fields = raw[raw.rfind(")") + 2:].split()
        assert int(fields[2]) == pid and int(fields[3]) == pid
        ownership.update(pid=pid, startTicks=int(fields[19]))

def monitor():
    owned_bytes = sum(path.stat().st_size for directory in (control, target)
                      if directory.exists() for path in directory.rglob("*") if path.is_file())
    assert owned_bytes <= MAX_EVIDENCE, "Owned evidence cap"
    assert shutil.disk_usage(ROOT).free >= DISK_FLOOR, "Preserved disk floor"
    if ownership["pid"] is None:
        return
    observation = helper.group_observation(ownership["pid"])
    assert observation["state"] != "UNKNOWN", "Owned process group identity must remain observable"
    rss = 0
    for member in observation["members"]:
        if member["state"] in ("Z", "X"):
            continue
        try:
            lines = (Path("/proc") / str(member["pid"]) / "status").read_text().splitlines()
            state = dict(line.split(":", 1) for line in lines if ":" in line)
            assert int(state["Uid"].split()[0]) == os.getuid(), "Owned child UID mismatch"
            assert os.sched_getaffinity(member["pid"]) <= {0, 1}, "Child escaped allocated CPUs"
            rss += int(state.get("VmRSS", "0 kB").split()[0]) * 1024
        except (FileNotFoundError, ProcessLookupError):
            pass
    ownership["samples"] += 1
    ownership["peakRSSBytes"] = max(ownership["peakRSSBytes"], rss)
    assert rss <= MAX_RSS, "Owned browser RSS cap"

argv = ["taskset", "-c", "0,1", "node", str(DRIVER)]
with helper.WholeBudget(90, cleanup_seconds=5, final_reserve=10) as budget:
    process = helper.run_owned(argv, cwd=source, env=environment, output=control,
                               name="browser", budget=budget, seconds=60,
                               monitor=monitor, journal=journal)
    with budget.finalizing():
        after = {path: source_state(Path(path)) for path in plan["sourceRoots"]}
        external_after = {path: sha(path) for path in plan["external"]}
        helper.original(control / "source-after.original.json", after)
        helper.original(control / "external-after.original.json", external_after)
        unchanged = before == after and external_before == external_after
        result_path = target / "result.original.json"
        result = json.loads(result_path.read_text()) if result_path.is_file() else None
        receipt = {
            "schema": "cherri-title-site-browser-process/1", "phase": phase,
            "atUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "planSHA256": args.plan_sha, "source": plan["source"],
            "sourceHead": before[str(source)]["head"], "sourceStatus": before[str(source)]["status"],
            "driverSHA256": sha(DRIVER), "controllerSHA256": sha(__file__),
            "sourceAndInputsUnchanged": unchanged,
            "sourceFileCounts": {path: len(row["files"]) for path, row in before.items()},
            "externalFileCount": len(external_before),
            "admission": admission, "ownership": ownership, "process": process,
            "browserStatus": result.get("status") if result else "MISSING",
            "browserResultSHA256": sha(result_path) if result else None,
            "cases": [{"name": row.get("name"), "status": row.get("status"), "error": row.get("error"),
                       "summaryCount": len(row.get("disclosures", []))}
                      for row in result["cases"]] if result else [],
            "compilerInvocations": 0, "nativeInvocations": 0, "packageBuilds": 0,
            "acceptedOldBrowserCasesReplayed": 0, "publication": False,
        }
        helper.original(control / "receipt.original.json", receipt)
        print(json.dumps({
            "phase": phase, "processStatus": process["status"], "exitCode": process["exitCode"],
            "elapsedSeconds": process["elapsedSeconds"], "peakRSSBytes": ownership["peakRSSBytes"],
            "browserStatus": receipt["browserStatus"], "cases": receipt["cases"],
            "sourceAndInputsUnchanged": unchanged, "receipt": str(control / "receipt.original.json"),
            "sha256": sha(control / "receipt.original.json"),
        }), flush=True)
        assert unchanged, "Source/artifact changed during browser observation"
raise SystemExit(process["exitCode"] if isinstance(process["exitCode"], int) and process["exitCode"] >= 0 else 1)
