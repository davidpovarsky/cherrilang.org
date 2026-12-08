from pathlib import Path
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import plistlib
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
ROOT = Path("/mnt/development/projects/cherri-release-first-site719-56e4fbd8")
HELPER = Path("/mnt/development/projects/cherri-final-native-references-af233cf2/tools/ci/distinct_functions/owned_source_process.py")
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
assert plan["schema"] == "cherri-docs717-sample-plan/1" and plan["frozen"] is True
assert sha(HELPER) == "4672474ddb270a5857914041ebb279f20431f87e9da173e6cd8bf83b3fb11c85"
spec = importlib.util.spec_from_file_location("docs717_sample_owned", HELPER)
helper = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = helper
spec.loader.exec_module(helper)
source = ROOT / "source"
compiler_source = Path(plan["compilerSource"])
binary = Path(plan["compilerBinary"])
input_source = source / "assets/shortcut-preview/sample.cherri"
old_output = source / "assets/shortcut-preview/sample.shortcut"
old_manifest = source / "assets/shortcut-preview/sample-provenance.json"
control = ROOT / "evidence/sample01"
assert not control.exists()
assert sha(input_source) == "d3092a875db43f1fda0459b30fa0eab51f6b53444473f0490756b830a4a92daf"
assert sha(binary) == plan["compilerBinarySHA256"]
assert sha(plan["compilerBuildReceipt"]) == plan["compilerBuildReceiptSHA256"]
assert sha(plan["catalog"]) == plan["catalogSHA256"]
assert sha(plan["capabilities"]) == plan["capabilitiesSHA256"]
assert git(source, "rev-parse", "HEAD").decode().strip() == plan["docsBase"]
assert not git(source, "status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching")
assert git(compiler_source, "rev-parse", "HEAD").decode().strip() == plan["compilerCommit"]
assert not git(compiler_source, "status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching")
assert {0, 1} <= os.sched_getaffinity(0)
memory = {line.split(":")[0]: int(line.split(":")[1].split()[0]) * 1024
          for line in Path("/proc/meminfo").read_text().splitlines()}
admission = {
    "atUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "diskFreeBytes": shutil.disk_usage(ROOT).free,
    "memoryAvailableBytes": memory["MemAvailable"],
    "assignedCPUs": [0, 1], "rssLimitBytes": 1073741824,
    "diskEvidenceLimitBytes": 67108864, "remainingDiskFloorBytes": 1073741824,
    "childSeconds": 15, "wholeSeconds": 45, "cleanupSeconds": 5, "finalReserveSeconds": 10,
    "scope": "One actual original compiler invocation for unchanged nested Hebrew V2 sample; no build/signing/Apple action."
}
assert admission["diskFreeBytes"] >= 1140850688
assert admission["memoryAvailableBytes"] >= 1073741824
control.mkdir()
helper.original(control / "admission.original.json", admission)
helper.original(control / "producer.original.py", Path(__file__).read_bytes())
helper.original(control / "plan.original.json", args.plan.read_bytes())
paths = [input_source, old_output, old_manifest, binary, Path(plan["compilerBuildReceipt"]),
         Path(plan["catalog"]), Path(plan["capabilities"]), args.plan, HELPER]
def pins():
    return {str(path): sha(path) for path in paths}
before = pins()
helper.original(control / "source-before.original.json", before)
helper.original(control / "sample.cherri", input_source.read_bytes())
helper.original(control / "previous-sample.shortcut", old_output.read_bytes())
helper.original(control / "previous-sample-provenance.json", old_manifest.read_bytes())
output = control / "sample.shortcut"
ownership = {"pid": None, "peakRSSBytes": 0}
def journal(event, row):
    if event == "started":
        ownership["pid"] = row["pid"]
def monitor():
    assert sum(path.stat().st_size for path in control.rglob("*") if path.is_file()) <= 67108864
    assert shutil.disk_usage(ROOT).free >= 1073741824
    if ownership["pid"] is None:
        return
    observation = helper.group_observation(ownership["pid"])
    assert observation["state"] != "UNKNOWN"
    rss = 0
    for member in observation["members"]:
        if member["state"] in ("Z", "X"):
            continue
        try:
            values = dict(line.split(":", 1) for line in
                          (Path("/proc") / str(member["pid"]) / "status").read_text().splitlines() if ":" in line)
            assert int(values["Uid"].split()[0]) == os.getuid()
            assert os.sched_getaffinity(member["pid"]) <= {0, 1}
            rss += int(values.get("VmRSS", "0 kB").split()[0]) * 1024
        except (FileNotFoundError, ProcessLookupError):
            pass
    ownership["peakRSSBytes"] = max(ownership["peakRSSBytes"], rss)
    assert rss <= 1073741824

argv = ["taskset", "-c", "0,1", str(binary), "compile", str(control / "sample.cherri"),
        "--mode=v2", "--skip-sign", "--no-ansi", "--output", str(output)]
with helper.WholeBudget(45, cleanup_seconds=5, final_reserve=10) as budget:
    process = helper.run_owned(argv, cwd=control,
        env=dict(os.environ, GOMAXPROCS="2", PYTHONDONTWRITEBYTECODE="1"),
        output=control, name="compile", budget=budget, seconds=15, monitor=monitor, journal=journal)
    with budget.finalizing():
        after = pins()
        helper.original(control / "source-after.original.json", after)
        assert before == after
        assert not git(source, "status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching")
        assert git(compiler_source, "rev-parse", "HEAD").decode().strip() == plan["compilerCommit"]
        assert not git(compiler_source, "status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching")
        passed = (process["exitCode"] == 0 and not process["timedOut"]
                  and not process["wholeDeadlineExceeded"] and process["cleanup"]["parentReaped"]
                  and process["cleanup"]["noLiveGroupMembers"])
        details = None
        error = None
        if passed:
            try:
                document = plistlib.loads(output.read_bytes())
                previous = plistlib.loads(old_output.read_bytes())
                actions = document["WFWorkflowActions"]
                old_actions = previous["WFWorkflowActions"]
                assert isinstance(document, dict) and isinstance(actions, list)
                assert len(actions) == len(old_actions) == 11
                assert [action["WFWorkflowActionIdentifier"] for action in actions] == [
                    action["WFWorkflowActionIdentifier"] for action in old_actions]
                details = {"actionCount": len(actions), "shortcutSHA256": sha(output),
                           "sourceSHA256": sha(input_source), "compilerCommit": plan["compilerCommit"],
                           "compilerBinarySHA256": sha(binary), "dialect": "v2",
                           "schema": "cherri-site-preview-sample/1", "name": "Hello in two languages",
                           "nativeRuntimeInvocations": 0, "signed": False}
                helper.original(control / "sample-provenance.json", details)
            except BaseException as failure:
                error = type(failure).__name__ + ": " + str(failure)
                passed = False
        receipt = {"schema": "cherri-docs717-sample-process/1", "atUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   "status": "PASS_ORIGINAL_UNSIGNED_SAMPLE" if passed else "FAIL",
                   "planSHA256": args.plan_sha, "compilerCommit": plan["compilerCommit"],
                   "process": process, "ownership": ownership, "admission": admission,
                   "sourceUnchanged": before == after, "sample": details, "error": error,
                   "compilerInvocations": 1, "compilerBuilds": 0, "nativeInvocations": 0,
                   "acceptanceBoundary": "Original compiler output and native plist shape/identifier inventory only; no Apple execution or full sample UI/whole-product acceptance."}
        helper.original(control / "receipt.original.json", receipt)
        print(json.dumps({"status": receipt["status"], "processStatus": process["status"],
                          "exitCode": process["exitCode"], "seconds": process["elapsedSeconds"],
                          "peakRSSBytes": ownership["peakRSSBytes"], "error": error,
                          "receipt": str(control / "receipt.original.json"),
                          "sha256": sha(control / "receipt.original.json")}), flush=True)
raise SystemExit(0 if passed else 1)
