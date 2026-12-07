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
ROOT = Path("/mnt/development/projects/cherri-continuous-docs717-11243ca6")
HELPER = Path("/mnt/development/projects/cherri-final-native-references-af233cf2/tools/ci/distinct_functions/owned_source_process.py")
HELPER_SHA = "4672474ddb270a5857914041ebb279f20431f87e9da173e6cd8bf83b3fb11c85"
BROWSER_RECEIPT = Path("/mnt/development/projects/cherri-continuous-preview-header-site-11243ca6/evidence/browser-restore01/receipt.original.json")
BROWSER_SHA = "24eb0a14de64ab0c9c2e283a5512ca817db64af8fd853cdb4d818f19a8e23b9b"
DRIVER_SHA = "69d9fa13003ed43b9ed52cb030c8f453661d1152ba72ba62e2c9c24007d98db2"
MAX_EVIDENCE = 64 * 1024 * 1024
MAX_RSS = 1024 * 1024 * 1024
DISK_FLOOR = 1024 * 1024 * 1024

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def git(repo, *arguments):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(repo), *arguments], timeout=15)

parser = argparse.ArgumentParser()
parser.add_argument("--plan", type=Path, required=True)
parser.add_argument("--plan-sha", required=True)
args = parser.parse_args()
assert sha(args.plan) == args.plan_sha
plan = json.loads(args.plan.read_text())
assert plan["schema"] == "cherri-docs717-browser-plan/1"
assert plan["phase"] in ("baseline01", "candidate01")
assert plan["frozen"] is True
phase = plan["phase"]
source = Path(plan["source"])
driver = Path(plan["driver"])
compiler_source = Path(plan["compilerSource"])
control = ROOT / "evidence" / (phase + "-process")
target = ROOT / "evidence" / phase
assert not control.exists() and not target.exists()
assert source == ROOT / "source"
assert sha(driver) == DRIVER_SHA
assert sha(HELPER) == HELPER_SHA
spec = importlib.util.spec_from_file_location("docs717_owned_original", HELPER)
helper = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = helper
spec.loader.exec_module(helper)
restoration = json.loads(BROWSER_RECEIPT.read_text())
assert restoration["status"] == "PASS_EXACT_ORIGINAL_BROWSER_RESTORED"
assert restoration["matchesOriginal"] is True
browser = restoration["executable"]
assert sha(browser["path"]) == browser["sha256"] == BROWSER_SHA
assert git(source, "rev-parse", "HEAD").decode().strip() == plan["sourceHead"]
assert git(source, "status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching").decode() == plan["sourceStatus"]
assert git(compiler_source, "rev-parse", "HEAD").decode().strip() == plan["compilerCommit"]
assert not git(compiler_source, "status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching")
assert git(compiler_source, "remote", "get-url", "origin").decode().strip() == "https://github.com/davidpovarsky/cherri.git"
assert sha(plan["compilerBinary"]) == plan["compilerBinarySHA256"]
assert sha(plan["compilerBuildReceipt"]) == plan["compilerBuildReceiptSHA256"]
assert sha(plan["catalog"]) == plan["catalogSHA256"]
assert sha(plan["capabilities"]) == plan["capabilitiesSHA256"]
assert sha(plan["expectations"]) == plan["expectationsSHA256"]
assert {0, 1} <= os.sched_getaffinity(0)
mem = {line.split(":")[0]: int(line.split(":")[1].split()[0]) * 1024
       for line in Path("/proc/meminfo").read_text().splitlines()}
admission = {
    "atUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "allocation": "Root-approved three NEW website cases per baseline/candidate; no compiler/npm/Apple build.",
    "phase": phase, "assignedCPUs": [0, 1],
    "diskFreeBytes": shutil.disk_usage(ROOT).free,
    "memoryAvailableBytes": mem["MemAvailable"],
    "evidenceLimitBytes": MAX_EVIDENCE, "rssLimitBytes": MAX_RSS,
    "preservedDiskFloorBytes": DISK_FLOOR,
    "childSeconds": 60, "wholeSeconds": 90, "cleanupSeconds": 5, "finalReserveSeconds": 10,
}
assert admission["diskFreeBytes"] >= MAX_EVIDENCE + DISK_FLOOR
assert admission["memoryAvailableBytes"] >= MAX_RSS
control.mkdir()
helper.original(control / "admission.original.json", admission)
helper.original(control / "producer.original.py", Path(__file__).read_bytes())
helper.original(control / "plan.original.json", args.plan.read_bytes())

def source_pins():
    names = set(git(source, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split(b"\0"))
    return {os.fsdecode(name): sha(source / os.fsdecode(name)) for name in sorted(names) if name}

def external_pins():
    compiler_files = [
        "go.mod", "go.sum", "tools/language-docs/main.go", "tools/language-docs/triggers.go",
        "docs/language-v2/actions-reference.md", "docs/language-v2/triggers-reference.md",
        "actions_apple_notes_workflows.go", "actions_apple_voicememos_workflows.go",
    ]
    paths = [compiler_source / name for name in compiler_files]
    paths += [Path(plan[key]) for key in (
        "compilerBinary", "compilerBuildReceipt", "catalog", "capabilities", "expectations")]
    paths += [driver, Path(browser["path"]), BROWSER_RECEIPT, HELPER, args.plan]
    fixture_root = Path(plan["fixtures"])
    paths += [path for path in fixture_root.rglob("*") if path.is_file()]
    return {str(path): sha(path) for path in paths}

before = {"site": source_pins(), "external": external_pins()}
helper.original(control / "source-before.original.json", before)
environment = dict(
    os.environ, PREVIEW_SITE_ROOT=str(source), PREVIEW_EVIDENCE=str(target),
    PREVIEW_FIXTURE_ROOT=plan["fixtures"], PREVIEW_EXPECTATIONS=plan["expectations"],
    PREVIEW_EXPECTED_CATALOG=plan["catalog"],
    PLAYWRIGHT_MODULE="/mnt/development/projects/cherri-final-presentation-af233cf2/browser-tools/node_modules/playwright",
    CHROMIUM_EXECUTABLE=browser["path"], PYTHONDONTWRITEBYTECODE="1",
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

argv = ["taskset", "-c", "0,1", "node", str(driver)]
with helper.WholeBudget(90, cleanup_seconds=5, final_reserve=10) as budget:
    process = helper.run_owned(argv, cwd=source, env=environment, output=control,
                               name="browser", budget=budget, seconds=60,
                               monitor=monitor, journal=journal)
    with budget.finalizing():
        after = {"site": source_pins(), "external": external_pins()}
        helper.original(control / "source-after.original.json", after)
        assert before == after, "Source/artifact changed during browser observation"
        assert git(source, "rev-parse", "HEAD").decode().strip() == plan["sourceHead"]
        assert git(source, "status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching").decode() == plan["sourceStatus"]
        assert git(compiler_source, "rev-parse", "HEAD").decode().strip() == plan["compilerCommit"]
        assert not git(compiler_source, "status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching")
        result_path = target / "result.original.json"
        result = json.loads(result_path.read_text()) if result_path.is_file() else None
        receipt = {
            "schema": "cherri-docs717-browser-process/1", "phase": phase,
            "atUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "planSHA256": args.plan_sha, "source": plan["sourceHead"],
            "sourceStatus": plan["sourceStatus"], "compilerCommit": plan["compilerCommit"],
            "driverSHA256": sha(driver), "sourceUnchanged": True,
            "sourceFileCount": len(before["site"]), "externalFileCount": len(before["external"]),
            "admission": admission, "ownership": ownership, "process": process,
            "browserStatus": result.get("status") if result else "MISSING",
            "browserResultSHA256": sha(result_path) if result else None,
            "cases": [{"name": row.get("name"), "status": row.get("status"), "error": row.get("error")}
                      for row in result["cases"]] if result else [],
            "compilerInvocations": 0, "nativeInvocations": 0,
            "acceptedOldBrowserCasesReplayed": 0, "publication": False,
        }
        helper.original(control / "receipt.original.json", receipt)
        print(json.dumps({
            "phase": phase, "processStatus": process["status"], "exitCode": process["exitCode"],
            "elapsedSeconds": process["elapsedSeconds"], "peakRSSBytes": ownership["peakRSSBytes"],
            "browserStatus": receipt["browserStatus"], "cases": receipt["cases"],
            "receipt": str(control / "receipt.original.json"), "sha256": sha(control / "receipt.original.json"),
        }), flush=True)
raise SystemExit(process["exitCode"] if isinstance(process["exitCode"], int) and process["exitCode"] >= 0 else 1)
