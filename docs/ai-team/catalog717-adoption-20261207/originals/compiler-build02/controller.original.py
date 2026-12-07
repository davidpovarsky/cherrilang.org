#!/usr/bin/env python3
"""One native clean-S compiler/migrator build after explicit root source freeze."""
import argparse, hashlib, importlib.util, json, os, pathlib, platform, re, resource, shutil, subprocess, sys, tempfile, time, types
sys.dont_write_bytecode = True
P = pathlib.Path
ROOT = P("/mnt/development/projects/cherri-continuous-consumer717-11243ca6")
UPSTREAM = P("/mnt/development/projects/cherri-final-native-references-af233cf2")
SOURCE = ROOT / "compiler-source"
OUTPUT = ROOT / "evidence/compiler-build02"
GO = P("/mnt/development/tooling/cherri-go1.24.13-linux-amd64/go/bin/go")
CACHE = P("/mnt/development/projects/agent-evidence/cherri-final-compiler-af233cf2/mobile-language-context/go-cache")
HELPER = P("/mnt/development/projects/cherri-continuous-ci-11243ca6/notes-inventory-source/tools/ci/distinct_functions/owned_source_process.py")
OWNER_SHA = "4672474ddb270a5857914041ebb279f20431f87e9da173e6cd8bf83b3fb11c85"
GO_SHA = "84a0e87421e4cc48036b48ee32374de17479b7f8592822dcc57c93aa3ff337a7"
CATALOG_SHA = "281c01c2046f544c8604381110cdd4e3e03fe09026e20a78965942176641ebb2"
SCHEMA_FP = "a4ce32df657cc5e885444c89146923e828757f99ec389d99b076284c411c54f4"
AGENT = "agent-815013fd6bfc4e76a642fad9ef66aa49"
CONVERSATION = "conv-11243ca6bb2d485eacb9f4d7ca21e6a5"

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def module(name, path):
    raw = path.read_bytes()
    value = types.ModuleType(name)
    value.__file__ = str(path)
    sys.modules[name] = value
    exec(compile(raw, str(path), "exec"), value.__dict__)
    return value

def resource_state():
    memory = {line.split(":")[0]: int(line.split()[1]) * 1024 for line in P("/proc/meminfo").read_text().splitlines() if line.startswith(("MemTotal:", "MemAvailable:"))}
    return {"diskFreeBytes": shutil.disk_usage(ROOT).free, **memory}

def producer_state():
    rows = []
    for proc in P("/proc").iterdir():
        if not proc.name.isdigit():
            continue
        try:
            comm = (proc / "comm").read_text().strip()
            if comm not in ("go", "compile", "link", "cherri.test", "language-acceptance.test"):
                continue
            rows.append({"pid": int(proc.name), "comm": comm, "cwd": os.readlink(proc / "cwd")})
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    return rows

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args()
    source_commit = args.source_commit
    need(re.fullmatch("[0-9a-f]{40}", source_commit), "complete root-frozen S is required")
    need(sys.platform == "linux" and platform.machine() == "x86_64", "native Linux amd64 host required")
    need(SOURCE.is_dir() and (SOURCE / ".git").is_dir() and not OUTPUT.exists(), "existing ordinary source and new output required")
    need(ROOT.resolve() == ROOT and UPSTREAM.resolve() == UPSTREAM and CACHE.resolve() == CACHE, "physical source/cache paths required")
    need(digest(GO.read_bytes()) == GO_SHA, "original Go identity differs")
    helper_raw = HELPER.read_bytes()
    need(digest(helper_raw) == OWNER_SHA, "reviewed process owner changed")
    admission = resource_state()
    admission.update(cpus=[2, 3], GOMEMLIMIT="1536MiB", standaloneBuildSeconds=180, runtimeMigratorSeconds=120,
                     existingGoProducers=producer_state(), owner=AGENT, conversation=CONVERSATION)
    need(admission["diskFreeBytes"] >= 3 * 1024**3, "less than 3GiB build admission")
    need(admission["MemAvailable"] >= 4 * 1024**3, "less than 4GiB memory admission")
    need(not admission["existingGoProducers"], "another Go producer is active")
    OUTPUT.mkdir()
    (OUTPUT / "commands").mkdir()
    (OUTPUT / "artifacts").mkdir()
    (OUTPUT / "runtime").mkdir()
    owner = module("consumer717_process_owner", HELPER)
    owner.original(OUTPUT / "admission.original.json", admission)
    owner.original(OUTPUT / "controller.original.py", P(__file__).read_bytes())
    owner.original(OUTPUT / "process-owner.original.py", helper_raw)
    receipt = {"schema": "cherri-native-consumer-source-build/1", "status": "FAILED",
               "source": source_commit, "sourcePath": str(SOURCE), "owner": AGENT,
               "conversation": CONVERSATION, "nativeArchitecture": "linux/amd64",
               "compilerBuilds": 0, "runtimeMigratorBuilds": 0, "testRuns": 0,
               "reusedOrdinaryCheckout": True, "freshClone": False,
               "priorSource": "d19b84f7b7f26f3f35cdf3680168c58813e6d4d3",
               "finalSkillAcceptance": False, "arm64OpenMinisClaim": False,
               "nativeAppAcceptance": False, "remoteDeployment": False}
    env = os.environ.copy()
    env.update(PATH=str(GO.parent) + os.pathsep + env.get("PATH", ""), GOMAXPROCS="2",
               GOMEMLIMIT="1536MiB", GOCACHE=str(CACHE), GOMODCACHE="/root/go/pkg/mod",
               GOTOOLCHAIN="local", GOPROXY="off", GOSUMDB="off", GOFLAGS="-p=2",
               CGO_ENABLED="1", GOOS="linux", GOARCH="amd64", PYTHONDONTWRITEBYTECODE="1",
               GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1",
               TMPDIR=str(OUTPUT / "runtime"))
    started = time.monotonic()
    failure = None
    try:
        with owner.WholeBudget(600, cleanup_seconds=8, final_reserve=45) as budget:
            def command(name, argv, cwd, seconds=30):
                def monitor():
                    need(shutil.disk_usage(ROOT).free >= 600 * 1024**2, "600MiB operating reserve exhausted")
                    for stream in ("stdout", "stderr"):
                        p = OUTPUT / "commands" / (name + "." + stream + ".original")
                        need(not p.exists() or p.stat().st_size <= 24 * 1024**2, "original process stream bound")
                row = owner.run_owned([str(x) for x in argv], cwd=str(cwd), env=env,
                    output=OUTPUT / "commands", name=name, budget=budget, seconds=seconds, monitor=monitor)
                owner.require_success(row)
                return (OUTPUT / "commands" / (name + ".stdout.original")).read_bytes()
            command("source-object", ["git", "--no-replace-objects", "-C", UPSTREAM, "cat-file", "-e", source_commit + "^{commit}"], ROOT)
            need((SOURCE / "tools/ci/distinct_functions/owned_source_process.py").read_bytes() == helper_raw, "original process owner differs")
            proposal = module("consumer717_original_manifest_helper", SOURCE / "tools/p10r15/prepare_consumer_manifest.py")
            audit = proposal.Audit(owner, budget, OUTPUT)
            previous = audit.snapshot(SOURCE, receipt["priorSource"], proposal.COMPILER_REPO)
            original_snapshot = json.loads((ROOT / "evidence/compiler-build01/source-after.original.json").read_bytes())
            need(previous == original_snapshot, "prior clean d19 source changed before transition")
            owner.original(OUTPUT / "source-transition-before.original.json", previous)
            old_artifacts = {"cherri": "bdfd0287df9041b6e06aa5bf77c551550743b4b7305e06c4557a59df7abd655a",
                             "cherri-migrate": "a2bc3409613a720e09c03dfc0de412ebe91e9b6088ad3f9624efda153480bc12"}
            for name, wanted in old_artifacts.items():
                need(digest((ROOT / "evidence/compiler-build01/artifacts" / name).read_bytes()) == wanted, "prior d19 artifact changed")
            command("fetch-successor", ["git", "-C", SOURCE, "fetch", "--no-tags", "--no-write-fetch-head", UPSTREAM, source_commit], ROOT, 60)
            paths = command("transition-paths", ["git", "-C", SOURCE, "diff", "--name-only", receipt["priorSource"], source_commit], ROOT).decode().splitlines()
            need(paths == ["docs/language-v2/actions-reference.md"], "successor contains more than the accepted canonical repair")
            command("checkout-successor", ["git", "-C", SOURCE, "checkout", "--detach", source_commit], ROOT)
            need(digest((SOURCE / "docs/language-v2/actions-reference.md").read_bytes()) == "5743691484f19767a4a0bc6fe8c11514a9eeb0a5de5f6fe6a652b6e178717316", "successor canonical bytes differ from original generation")
            need((SOURCE / "tools/ci/distinct_functions/owned_source_process.py").read_bytes() == helper_raw, "S1 process owner differs")
            before = audit.snapshot(SOURCE, source_commit, proposal.COMPILER_REPO)
            owner.original(OUTPUT / "source-before.original.json", before)
            receipt["compilerBuilds"] += 1
            command("build-compiler", ["/usr/bin/taskset", "-c", "2,3", GO, "build", "-buildvcs=true", "-trimpath", "-o", OUTPUT / "artifacts/cherri", "."], SOURCE, 180)
            receipt["runtimeMigratorBuilds"] += 1
            command("build-runtime-migrator", ["/usr/bin/taskset", "-c", "2,3", GO, "build", "-buildvcs=true", "-trimpath", "-o", OUTPUT / "artifacts/cherri-migrate", "./cmd/cherri-migrate"], SOURCE, 120)
            package = module("consumer717_original_package_helper", SOURCE / "tools/p10r15/package_skill.py")
            counter = 0
            def inspected_checked(argv, cwd=None):
                nonlocal counter
                need(len(argv) == 4 and argv[:3] == [str(GO), "version", "-m"], "unexpected original binary inspector command")
                counter += 1
                return command("binary-identity-" + str(counter), argv, OUTPUT)
            package.checked = inspected_checked
            actual_tempfile = package.tempfile
            package.tempfile = types.SimpleNamespace(TemporaryDirectory=lambda *, prefix: actual_tempfile.TemporaryDirectory(prefix=prefix, dir=OUTPUT / "runtime"))
            binary, identity = package.inspect_binary(OUTPUT / "artifacts/cherri", source_commit, str(GO))
            migrator, migration_identity = package.inspect_binary(OUTPUT / "artifacts/cherri-migrate", source_commit, str(GO), "github.com/electrikmilk/cherri/cmd/cherri-migrate")
            need(identity["goos"] == migration_identity["goos"] == "linux" and identity["goarch"] == migration_identity["goarch"] == "amd64", "native binary platform mismatch")
            owner.original(OUTPUT / "compiler-identity.original.json", identity)
            owner.original(OUTPUT / "runtime-migrator-identity.original.json", migration_identity)
            catalog_raw = command("catalog", [OUTPUT / "artifacts/cherri", "--actions-json"], OUTPUT)
            capabilities_raw = command("capabilities", [OUTPUT / "artifacts/cherri", "--capabilities-json"], OUTPUT)
            catalog = proposal.strict_object(catalog_raw)
            capabilities = proposal.strict_object(capabilities_raw)
            need(catalog.get("ok") is True and catalog.get("count") == len(catalog.get("actions", [])) == 717, "canonical catalog count differs")
            need(digest(catalog_raw) == CATALOG_SHA, "canonical catalog bytes differ from reviewed metadata qualification")
            need(capabilities.get("actionCount") == 717 and capabilities.get("schemaFingerprint") == SCHEMA_FP, "schema capability differs from reviewed metadata qualification")
            need(capabilities.get("protocolVersion") == "1.0", "protocol compatibility changed")
            owner.original(OUTPUT / "artifacts/catalog.original.json", catalog_raw)
            owner.original(OUTPUT / "artifacts/capabilities.original.json", capabilities_raw)
            after = audit.snapshot(SOURCE, source_commit, proposal.COMPILER_REPO)
            owner.original(OUTPUT / "source-after.original.json", after)
            need(before == after, "frozen source changed during native build/export")
            need((OUTPUT / "artifacts/cherri").read_bytes() == binary and (OUTPUT / "artifacts/cherri-migrate").read_bytes() == migrator, "native artifact changed during qualification")
            for name, wanted in old_artifacts.items():
                need(digest((ROOT / "evidence/compiler-build01/artifacts" / name).read_bytes()) == wanted, "prior d19 artifact changed during successor build")
            receipt["priorArtifactsUnchanged"] = True
            receipt["sourceTransitionPaths"] = paths
            receipt.update(status="PASS_NATIVE_SOURCE_BUILD", sourceUnchanged=True,
                           compilerIdentity=identity, runtimeMigratorIdentity=migration_identity,
                           catalogSHA256=digest(catalog_raw), capabilitiesSHA256=digest(capabilities_raw),
                           catalogActions=717, schemaFingerprint=capabilities["schemaFingerprint"],
                           sourceBeforeSHA256=digest((OUTPUT / "source-before.original.json").read_bytes()),
                           sourceAfterSHA256=digest((OUTPUT / "source-after.original.json").read_bytes()))
    except BaseException as error:
        failure = error
        receipt["error"] = {"type": type(error).__name__, "message": str(error)}
    finally:
        receipt.update(finishedAt=owner.utc(), elapsedSeconds=time.monotonic()-started,
                       resourcesAfter=resource_state(),
                       peakChildRSSKiB=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                       activeGoProducersAfter=producer_state(), goSHA256=GO_SHA,
                       processOwnerSHA256=OWNER_SHA)
        owner.original(OUTPUT / "receipt.json", receipt)
        print(json.dumps({"receipt": str(OUTPUT / "receipt.json"), "receiptSHA256": digest((OUTPUT / "receipt.json").read_bytes()), "status": receipt["status"], "source": source_commit, "elapsedSeconds": receipt["elapsedSeconds"], "error": receipt.get("error")}, sort_keys=True))
    return 1 if failure is not None else 0

if __name__ == "__main__":
    raise SystemExit(main())
