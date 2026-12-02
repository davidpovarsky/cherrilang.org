"""Verification-only nonforce Docs-main Git push after a separate API promotion.

The actual Git push must leave the already-promoted main at the exact D commit.
The immutable API event remains the ref-advancing authority; this owner never
labels its verification push as that advancement. No build, test, or deployment.
"""
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import os
import platform
import re
import stat
import sys
import time

P = Path(__file__).resolve().parent
HELPER_SHA256 = "4672474ddb270a5857914041ebb279f20431f87e9da173e6cd8bf83b3fb11c85"
SOURCE = 'd4fceaaa9a5ff2b6794a0146be82fc9e4a34078c'
SOURCE_TREE = '01f4f9d9cf8a12b6e900acae641162eb02667299'
SOURCE_PARENTS = ['e33722811293fb478ee3ba13ef9b898311599e0e']
SOURCE_FILES = 116
COMPILER_SOURCE = '53b8e1a9d3558b86d6f57f5bb36a5a12d9cf661f'
PREVIOUS_MAIN = 'e33722811293fb478ee3ba13ef9b898311599e0e'
CONTROLLER_REF = 'refs/heads/probe/cherri-p10r15-docs-main-verification-d4fceaaa-20261202'
AUTHORITY_SHA256 = '8291c8a7de30739f9a8d13f3db217846424753b858ee88a1aff8e1ba943f6ec7'
REPOSITORY = "davidpovarsky/cherrilang.org"
REMOTE = "https://github.com/davidpovarsky/cherrilang.org"
TARGET_REF = "refs/heads/main"
WORKFLOW = ".github/workflows/p10r15-docs-main-publish.yml"
CONTROLLER_PATHS = (
    WORKFLOW,
    "tools/ci/docs_main_publish/publish.py",
    "tools/ci/docs_main_publish/owned_source_process.py",
    "tools/ci/docs_main_publish/source-authority.json",
)
WHOLE_SECONDS = 360
METADATA_SECONDS = 15
PUSH_SECONDS = 90
CLEANUP_SECONDS = 8
CLOSING_RESERVE_SECONDS = 30
MAX_STREAM_BYTES = 4194304
MAX_FILE_BYTES = 67108864
MAX_ARTIFACT_BYTES = 268435456
MAX_ARTIFACT_MEMBERS = 2048

helper_path = P/"owned_source_process.py"
helper_bytes = helper_path.read_bytes()
if len(helper_bytes) != 13465 or hashlib.sha256(helper_bytes).hexdigest() != HELPER_SHA256:
    raise SystemExit("EXACT_ORIGINAL_PROCESS_HELPER_REQUIRED")
spec = importlib.util.spec_from_file_location("docs_main_publication_owned_process", helper_path)
owned = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = owned
spec.loader.exec_module(owned)

def require(condition, code):
    if not condition:
        raise owned.OwnerAbort(code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)



class PublisherOwner:
    def __init__(self, worktree, output, budget):
        self.worktree, self.out, self.budget = worktree, output, budget
        self.commands = output/"commands"
        self.commands.mkdir(mode=0o700)
        self.rows = []
        self.counter = 0
        self.current_streams = ()
        allowed = ("PATH", "HOME", "USER", "LOGNAME", "LANG", "LC_ALL",
                   "TMPDIR", "XDG_CONFIG_HOME", "GIT_CONFIG_GLOBAL")
        self.env = {key: os.environ[key] for key in allowed if key in os.environ}
        self.env.update(GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="/bin/false",
                        GIT_CONFIG_NOSYSTEM="1", LC_ALL="C", TZ="UTC")
        self.git_base = [
            "/usr/bin/git", "--no-replace-objects",
            "-c", "gc.auto=0", "-c", "maintenance.auto=false",
            "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false",
            "-c", "core.untrackedCache=false", "-c", "core.ignoreStat=false",
            "-c", "push.followTags=false", "-c", "push.recurseSubmodules=no",
            "-c", "remote.origin.mirror=false", "-c", "http.followRedirects=false",
        ]

    def monitor(self):
        self.budget.check()
        for path in self.current_streams:
            if path.exists():
                info = path.lstat()
                require(stat.S_ISREG(info.st_mode) and not path.is_symlink() and
                        info.st_size <= MAX_STREAM_BYTES, "BOUNDED_ORIGINAL_STREAM")

    def read(self, path):
        self.budget.check()
        path = Path(path)
        before = path.lstat()
        require(stat.S_ISREG(before.st_mode) and not path.is_symlink() and
                0 <= before.st_size <= MAX_FILE_BYTES, "BOUNDED_REGULAR_INPUT")
        chunks, size = [], 0
        with path.open("rb") as stream:
            while True:
                self.budget.check()
                chunk = stream.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                require(size <= MAX_FILE_BYTES, "INPUT_SIZE_CHANGED")
                chunks.append(chunk)
        raw = b"".join(chunks)
        require(identity(before) == identity(path.lstat()) and len(raw) == before.st_size,
                "INPUT_CHANGED_DURING_READ")
        self.budget.check()
        return raw


    def command(self, label, args, seconds=METADATA_SECONDS, finalizing=False, allow_failure=False):
        self.budget.check()
        self.counter += 1
        name = "%03d-%s" % (self.counter, label)
        argv = self.git_base + ["-C", str(self.worktree)] + list(args)
        self.current_streams = tuple(self.commands/(name+"."+kind+".original")
                                     for kind in ("stdout", "stderr"))
        row = owned.run_owned(argv, cwd=self.worktree, env=self.env,
                              output=self.commands, name=name, budget=self.budget,
                              seconds=seconds, monitor=self.monitor,
                              post_reserve=0 if finalizing else CLOSING_RESERVE_SECONDS)
        self.rows.append(row)
        if allow_failure:
            return row, None
        self.monitor()
        if not allow_failure:
            owned.require_success(row)
            require(row["cleanup"].get("after", {}).get("state") == "ABSENT" and
                    row["cleanup"].get("parentReaped") is True and
                    row["cleanup"].get("signals", []) == [] and
                    row["cleanup"].get("errors", []) == [] and
                    row.get("streamHashIncomplete", False) is False and
                    all(row[key]["complete"] for key in ("stdout", "stderr")),
                    "EXACT_PROCESS_AND_STREAM_CLOSURE")
        return row, self.read(self.commands/(name+".stdout.original"))

    def git(self, *args, finalizing=False):
        return self.command("git", args, finalizing=finalizing)[1]

    def snapshot(self, expected_head, expected_tree, expected_files, finalizing=False):
        self.budget.check()
        w = self.worktree
        require(w.is_absolute() and w.resolve(strict=True) == w and w.is_dir() and
                not w.is_symlink() and (w/".git").is_dir() and
                not (w/".git").is_symlink(), "ORDINARY_SOURCE_REQUIRED")
        for name in ("objects/info/alternates", "info/grafts", "commondir", "info/sparse-checkout"):
            require(not os.path.lexists(w/".git"/name), "NO_ALTERNATES_GRAFTS_WORKTREE_OR_SPARSE")
        require(self.git("rev-parse", "--is-shallow-repository", finalizing=finalizing) == b"false\n",
                "COMPLETE_ORDINARY_HISTORY")
        require(not self.git("replace", "-l", finalizing=finalizing), "NO_REPLACE_REFS")
        metadata = {}
        for key, args in (
                ("head", ("rev-parse", "HEAD")),
                ("tree", ("rev-parse", "HEAD^{tree}")),
                ("branch", ("branch", "--show-current")),
                ("parents", ("rev-list", "--parents", "-n", "1", "HEAD")),
                ("status", ("status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none")),
                ("origin", ("remote", "get-url", "--all", "origin")),
                ("pushOrigin", ("remote", "get-url", "--push", "--all", "origin"))):
            raw = self.git(*args, finalizing=finalizing).decode()
            metadata[key] = raw if key == "status" else raw.strip()
        require(metadata["head"] == expected_head and metadata["tree"] == expected_tree and
                metadata["branch"] == "" and metadata["status"] == "" and
                metadata["origin"] == metadata["pushOrigin"] == REMOTE,
                "EXACT_CLEAN_DETACHED_SOURCE_AND_ORIGIN")
        for args in (("ls-files", "--others", "--exclude-standard", "-z"),
                     ("ls-files", "--others", "--ignored", "--exclude-standard", "-z")):
            require(not self.git(*args, finalizing=finalizing), "NO_UNTRACKED_OR_IGNORED_FILES")
        flags = self.git("ls-files", "-v", "-z", finalizing=finalizing)
        require(flags and all(not item or item.startswith(b"H ") for item in flags.split(b"\0")),
                "NO_HIDDEN_INDEX_FLAGS")
        rows = tree_rows(self.git("ls-tree", "-rz", "--full-tree", "HEAD", finalizing=finalizing))
        stages = {}
        for item in self.git("ls-files", "--stage", "-z", finalizing=finalizing).split(b"\0"):
            if not item:
                continue
            left, name = item.split(b"\t", 1)
            mode, digest, stage = left.decode().split()
            path = name.decode()
            require(stage == "0" and path not in stages, "EXACT_STAGE_ZERO_INDEX")
            stages[path] = {"mode": mode, "blob": digest}
        require(rows == stages and len(rows) == expected_files, "FULL_INDEX_TREE_INVENTORY")
        tracked = {}
        for index, (name, row) in enumerate(sorted(rows.items())):
            self.budget.check()
            if index % 128 == 0:
                self.monitor()
            path = w/name
            for parent in path.parents:
                if parent == w:
                    break
                require(parent.is_dir() and not parent.is_symlink(), "NO_LINKED_SOURCE_ANCESTRY")
            info = path.lstat()
            if row["mode"] == "120000":
                require(stat.S_ISLNK(info.st_mode), "TRACKED_LINK_KIND")
                raw = os.fsencode(os.readlink(path))
            else:
                require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and
                        bool(info.st_mode & 0o111) == (row["mode"] == "100755"), "TRACKED_FILE_MODE")
                raw = self.read(path)
            require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest() == row["blob"],
                    "PHYSICAL_GIT_BLOB_MISMATCH")
            tracked[name] = {**row, "bytes": len(raw), "sha256": sha(raw)}
        metadata["trackedPhysicalInputs"] = tracked
        metadata["sourceRootIdentity"] = list(identity(w.lstat())[:6])
        metadata["gitRootIdentity"] = list(identity((w/".git").lstat())[:6])
        return metadata

def tree_rows(raw):
    result = {}
    for item in raw.split(bytes([0])):
        if not item:
            continue
        left, path = item.split(bytes([9]), 1)
        mode, kind, digest = left.decode().split()
        name = path.decode()
        require(kind == "blob" and mode in ("100644", "100755", "120000") and
                name not in result and not name.startswith("/") and
                all(part not in ("", ".", "..") for part in name.split("/")),
                "EXACT_SAFE_TREE_ENTRY")
        result[name] = {"mode": mode, "blob": digest}
    return result



def remote_rows(raw):
    rows = {}
    for line in raw.decode("utf-8").splitlines():
        fields = line.split("\t")
        require(len(fields) == 2 and re.fullmatch(r"[0-9a-f]{40}", fields[0]) and
                fields[1].startswith("refs/heads/") and fields[1] not in rows,
                "EXACT_REMOTE_HEAD_ROW")
        rows[fields[1]] = fields[0]
    require(rows, "NONEMPTY_REMOTE_HEADS")
    return rows


def context(budget):
    budget.check()
    require(all(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value)
                for value in (SOURCE, SOURCE_TREE, COMPILER_SOURCE, PREVIOUS_MAIN)) and
            SOURCE != PREVIOUS_MAIN and isinstance(SOURCE_PARENTS, list) and
            SOURCE_PARENTS and all(re.fullmatch(r"[0-9a-f]{40}", x) for x in SOURCE_PARENTS) and
            type(SOURCE_FILES) is int and SOURCE_FILES > 0 and
            isinstance(AUTHORITY_SHA256, str) and re.fullmatch(r"[0-9a-f]{64}", AUTHORITY_SHA256) and
            isinstance(CONTROLLER_REF, str) and CONTROLLER_REF.startswith("refs/heads/probe/"),
            "ACTUAL_QUALIFIED_DOCS_BINDING_REQUIRED")
    env = os.environ
    require(env.get("GITHUB_ACTIONS") == "true" and env.get("GITHUB_REPOSITORY") == REPOSITORY and
            env.get("GITHUB_EVENT_NAME") == "create" and env.get("GITHUB_REF") == CONTROLLER_REF and
            env.get("GITHUB_RUN_ATTEMPT") == "1" and
            re.fullmatch(r"[1-9][0-9]{0,19}", env.get("GITHUB_RUN_ID", "")) is not None and
            re.fullmatch(r"[a-f0-9]{40}", env.get("GITHUB_SHA", "")) is not None and
            env.get("GITHUB_WORKFLOW_SHA") == env["GITHUB_SHA"] and
            env.get("GITHUB_WORKFLOW_REF") == REPOSITORY+"/"+WORKFLOW+"@"+CONTROLLER_REF,
            "EXACT_SINGLE_PUBLICATION_CREATE_EVENT")
    require(platform.system() == "Linux" and os.getuid() != 0, "UNPRIVILEGED_LINUX_OWNER")
    event_path = Path(env["GITHUB_EVENT_PATH"])
    before = event_path.lstat()
    require(stat.S_ISREG(before.st_mode) and not event_path.is_symlink() and
            0 < before.st_size <= 1048576, "BOUNDED_CREATE_EVENT")
    event_raw = event_path.read_bytes()
    require(identity(before) == identity(event_path.lstat()), "STABLE_CREATE_EVENT")
    event = json.loads(event_raw)
    require(event.get("ref_type") == "branch" and
            event.get("ref") == CONTROLLER_REF.removeprefix("refs/heads/") and
            event.get("repository", {}).get("full_name") == REPOSITORY, "ACTUAL_BRANCH_EVENT")
    workspace, temporary = (Path(env[key]) for key in ("GITHUB_WORKSPACE", "RUNNER_TEMP"))
    for path in (workspace, temporary):
        require(path.is_absolute() and path.resolve(strict=True) == path and
                path.is_dir() and not path.is_symlink(), "REAL_RUNNER_ROOT")
    controller, producer = workspace/"controller", workspace/"producer"
    require(Path(__file__).resolve().parents[3] == controller and
            controller.resolve(strict=True) == controller and producer.resolve(strict=True) == producer and
            controller != producer, "DISTINCT_ORDINARY_CHECKOUTS")
    output = temporary/("cherri-docs-main-publish-"+env["GITHUB_RUN_ID"]+"-1")/"evidence"
    require(not os.path.lexists(output.parent), "FRESH_PUBLICATION_OUTPUT")
    output.mkdir(parents=True, mode=0o700)
    return {"runId": env["GITHUB_RUN_ID"], "runAttempt": 1, "controllerSha": env["GITHUB_SHA"],
            "controller": controller, "producer": producer, "output": output,
            "eventRaw": event_raw, "workflowRef": env["GITHUB_WORKFLOW_REF"],
            "workflowSha": env["GITHUB_WORKFLOW_SHA"]}


def authority(owner, controller):
    raw = owner.read(P/"source-authority.json")
    require(sha(raw) == AUTHORITY_SHA256, "EXACT_REVIEWED_SOURCE_AUTHORITY")
    value = json.loads(raw)
    require(value.get("schema") == "cherri-docs-main-publisher-source-authority/1" and
            value.get("source") == SOURCE and value.get("tree") == SOURCE_TREE and
            value.get("parents") == SOURCE_PARENTS and value.get("fileCount") == SOURCE_FILES and
            value.get("compilerSource") == COMPILER_SOURCE and
            value.get("previousMain") == PREVIOUS_MAIN and
            value.get("controllerRef") == CONTROLLER_REF and
            value.get("repository") == REPOSITORY and value.get("targetRef") == TARGET_REF,
            "EXACT_SOURCE_AUTHORITY_TUPLE")
    require(isinstance(value.get("files"), dict) and len(value["files"]) == SOURCE_FILES,
            "COMPLETE_INDEPENDENT_DOCS_MAP")
    require(not set(value["files"]).intersection(CONTROLLER_PATHS), "FOUR_NEW_CONTROLLER_PATHS")
    for key in ("sourceMapOriginal", "sourcePublicationOriginal", "sourceQualificationOriginal",
                "docsCICustodyOriginal"):
        pin = value.get(key)
        require(isinstance(pin, dict) and type(pin.get("bytes")) is int and pin["bytes"] > 0 and
                re.fullmatch(r"[0-9a-f]{64}", pin.get("sha256", "")) and
                isinstance(pin.get("path"), str) and pin["path"].startswith("/"),
                "ACTUAL_REQUIRED_ORIGINAL_AUTHORITY")
    require(value.get("operationKind") == "VERIFY_ALREADY_API_PROMOTED_DOCS_MAIN" and
            value.get("refAdvancedByThisPush") is False, "EXPLICIT_VERIFICATION_ONLY_OPERATION")
    api_pin = value.get("apiPromotionOriginal")
    api_text = value.get("apiPromotionOriginalText")
    require(isinstance(api_pin, dict) and isinstance(api_text, str) and
            len(api_text.encode()) == api_pin.get("bytes") and
            sha(api_text.encode()) == api_pin.get("sha256"), "EXACT_SEPARATE_API_ORIGINAL")
    api = json.loads(api_text)
    require(api.get("schema") == "cherri-docs-main-api-ref-promotion/1" and
            api.get("status") == "PASS_ACTUAL_EXPECTED_HEAD_API_FAST_FORWARD_AND_READBACK" and
            api.get("operation") == "github_update_ref" and api.get("source") == SOURCE and
            api.get("tree") == SOURCE_TREE and api.get("parents") == SOURCE_PARENTS and
            api.get("previous") == PREVIOUS_MAIN and api.get("compilerSource") == COMPILER_SOURCE and
            api.get("repository") == REPOSITORY and api.get("ref") == TARGET_REF and
            api.get("force") is False and api.get("expectedHeadMatched") is True and
            api.get("APIReportedSuccess") is True and api.get("actualReadbackMatches") is True and
            api.get("allOtherRefsUnchanged") is True and api.get("gitProcessReceipt") is None and
            api.get("originalGitProcessPush") is False and
            api.get("formalProvenanceConsumerCredit") is False, "HONEST_PRIOR_API_PROMOTION")
    require(value.get("workflowSHA256") == sha(owner.read(controller/WORKFLOW)),
            "EXACT_WORKFLOW_BYTES")
    owned.original(owner.out/"source-authority.original.json", raw)
    return value


def assert_source(owner, snapshot, auth):
    require(snapshot["parents"].split() == [SOURCE]+SOURCE_PARENTS, "ORIGINAL_ORDERED_DOCS_PARENTS")
    rows = snapshot["trackedPhysicalInputs"]
    expected = {name: {"mode": row["mode"], "blob": row["gitBlob"], "bytes": row["bytes"],
                       "sha256": row["sha256"]} for name, row in auth["files"].items()}
    require(rows == expected, "ALL_INDEPENDENT_DOCS_SOURCE_ROWS")
    commit = owner.git("cat-file", "commit", SOURCE)
    pin = auth["rawCommit"]
    require(len(commit) == pin["bytes"] and sha(commit) == pin["sha256"] and
            hashlib.sha1(b"commit "+str(len(commit)).encode()+b"\0"+commit).hexdigest() == SOURCE,
            "EXACT_RAW_DOCS_COMMIT")
    owned.original(owner.out/"docs-commit.original.txt", commit)
    for path, variable in (("scripts/smoke_test_snippets.py", "PINNED_CHERRI_COMMIT"),
                           ("scripts/verify_generated_reference.py", "COMPILER_SHA")):
        module = ast.parse(owner.read(owner.worktree/path))
        values = [ast.literal_eval(item.value) for item in module.body
                  if isinstance(item, ast.Assign) and any(isinstance(x, ast.Name) and
                     x.id == variable for x in item.targets)]
        require(values == [COMPILER_SOURCE], "ACTUAL_TWO_DOCS_COMPILER_PINS")


def push_record(owner, row):
    require(row is not None, "ACTUAL_PUSH_PROCESS_REQUIRED")
    value = {
        "schema": "cherri-docs-d-main-push/1",
        "source": SOURCE, "tree": SOURCE_TREE, "previousMain": PREVIOUS_MAIN,
        "targetRef": TARGET_REF, "argv": row["argv"], "exitCode": row["exitCode"],
        "attempt": 1 if row.get("pid") is not None else 0,
        "force": False, "retryExecuted": False,
        "operationKind": "VERIFY_ALREADY_API_PROMOTED_DOCS_MAIN",
        "refAdvancedByThisPush": False, "remoteMainExpectedBefore": SOURCE,
        "apiPreviousMain": PREVIOUS_MAIN,
        "startedAt": row["startedAt"], "finishedAt": row["finishedAt"],
        "timedOut": row["timedOut"], "cancelled": row["cancelled"],
        "process": {"path": "commands/"+row["name"]+".process.original.json",
                    **owned_pin(owner, owner.commands/(row["name"]+".process.original.json"))},
        "start": {"path": "commands/"+row["name"]+".start.original.json",
                  **owned_pin(owner, owner.commands/(row["name"]+".start.original.json"))}
                 if row.get("pid") is not None else None,
        "cleanup": row["cleanup"],
    }
    for key in ("stdout", "stderr"):
        pin = row.get(key)
        if pin is not None:
            raw = owner.read(owner.commands/(row["name"]+"."+key+".original"))
            require(pin["complete"] and pin["bytes"] == len(raw) and pin["sha256"] == sha(raw),
                    "COMPLETE_ACTUAL_PUSH_STREAM")
            value[key+"SHA256"] = sha(raw)
            value[key+"Bytes"] = len(raw)
            value[key+"Path"] = "commands/"+row["name"]+"."+key+".original"
    return owned.original(owner.out/"push-result.original.json", value)


def owned_pin(owner, path):
    raw = owner.read(path)
    return {"bytes": len(raw), "sha256": sha(raw)}


def seal(owner, report, result_pin):
    owner.budget.check()
    rows, total = [], 0
    for path in sorted(owner.out.rglob("*")):
        owner.budget.check()
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            continue
        name = path.relative_to(owner.out).as_posix()
        require(".git" not in path.relative_to(owner.out).parts and
                name not in ("artifact-manifest.original.json", "artifact-summary.original.json") and
                stat.S_ISREG(info.st_mode) and not path.is_symlink() and
                len(rows)+2 < MAX_ARTIFACT_MEMBERS and info.st_size <= MAX_FILE_BYTES and
                total+info.st_size <= MAX_ARTIFACT_BYTES, "BOUNDED_ORIGINAL_PUBLICATION_ARTIFACT")
        raw = owner.read(path)
        rows.append({"path": name, "bytes": len(raw), "sha256": sha(raw)})
        total += len(raw)
    identity_fields = {key: report[key] for key in ("runId", "runAttempt", "controllerSha",
                                                   "source", "sourceTree", "previousMain", "targetRef")}
    manifest = owned.original(owner.out/"artifact-manifest.original.json", {
        "schema": "cherri-docs-main-process-publication-artifacts/1", **identity_fields,
        "files": rows, "totalBytes": total, "tokensOrGitConfigurationRetained": False})
    owned.original(owner.out/"artifact-summary.original.json", {
        "schema": "cherri-docs-main-process-publication-summary/1", **identity_fields,
        "status": report["status"], "result": result_pin, "manifest": manifest,
        "authenticatedAPIReadbackPending": True, "formalAcceptance": False})
    owner.budget.check()


def main():
    os.umask(0o077)
    with owned.WholeBudget(WHOLE_SECONDS, cleanup_seconds=CLEANUP_SECONDS,
                           final_reserve=CLOSING_RESERVE_SECONDS) as budget:
        ctx = context(budget)
        out = ctx["output"]
        owner = PublisherOwner(ctx["producer"], out, budget)
        failures = []
        before_source = before_controller = after_source = after_controller = None
        before_refs = after_refs = None
        push_row = None
        push_pin = None
        push_requested = push_passed = False
        auth = None
        owned.original(out/"event.original.json", ctx["eventRaw"])
        owned.original(out/"publisher.original.py", owner.read(P/"publish.py"))
        owned.original(out/"helper.original.py", helper_bytes)
        owned.original(out/"workflow.original.yml", owner.read(ctx["controller"]/WORKFLOW))
        owned.original(out/"invocation.original.json", {
            "schema": "cherri-docs-main-process-publication-invocation/1",
            "runId": ctx["runId"], "runAttempt": 1, "controllerSha": ctx["controllerSha"],
            "source": SOURCE, "sourceTree": SOURCE_TREE, "sourceParents": SOURCE_PARENTS,
            "sourceFiles": SOURCE_FILES, "previousMain": PREVIOUS_MAIN, "targetRef": TARGET_REF,
            "compilerSource": COMPILER_SOURCE, "workflowRef": ctx["workflowRef"],
            "workflowSha": ctx["workflowSha"], "uid": os.getuid(), "gid": os.getgid(),
            "wholeSeconds": WHOLE_SECONDS, "metadataSeconds": METADATA_SECONDS,
            "pushSeconds": PUSH_SECONDS, "cleanupSeconds": CLEANUP_SECONDS,
            "closingReserveSeconds": CLOSING_RESERVE_SECONDS,
            "managedCheckoutCredentialRetainedOnlyByCheckout": True,
            "environmentOrGitConfigurationArchived": False, "pushAttemptLimit": 1})
        try:
            auth = authority(owner, ctx["controller"])
            owner.worktree = ctx["controller"]
            controller_tree = owner.git("rev-parse", "HEAD^{tree}").decode().strip()
            before_controller = owner.snapshot(ctx["controllerSha"], controller_tree, SOURCE_FILES+4)
            owned.original(out/"controller-before.original.json", before_controller)
            require(before_controller["parents"].split() == [ctx["controllerSha"], SOURCE],
                    "SOLE_DOCS_PARENT_CONTROLLER")
            require(sorted(owner.git("diff", "--name-status", "--no-renames", SOURCE, "HEAD").decode().splitlines()) ==
                    sorted("A\t"+name for name in CONTROLLER_PATHS), "ONLY_FOUR_ADDITIVE_CONTROLLER_PATHS")
            owner.worktree = ctx["producer"]
            before_source = owner.snapshot(SOURCE, SOURCE_TREE, SOURCE_FILES)
            owned.original(out/"source-before.original.json", before_source)
            assert_source(owner, before_source, auth)
            require(all(before_controller["trackedPhysicalInputs"].get(path) == row
                        for path, row in before_source["trackedPhysicalInputs"].items()),
                    "CONTROLLER_DOCS_BASE_EXACT")
            owner.git("merge-base", "--is-ancestor", PREVIOUS_MAIN, SOURCE)
            before_raw = owner.git("ls-remote", "--heads", "origin")
            before_refs = remote_rows(before_raw)
            owned.original(out/"remote-heads-before.original.txt", before_raw)
            require(before_refs.get(TARGET_REF) == SOURCE, "EXACT_ALREADY_PROMOTED_MAIN")
            budget.check(PUSH_SECONDS+CLEANUP_SECONDS+CLOSING_RESERVE_SECONDS)
            push_requested = True
            push_row, _ = owner.command("docs-main-push", ["push", "origin", SOURCE+":"+TARGET_REF],
                                        seconds=PUSH_SECONDS, allow_failure=True)
            push_pin = push_record(owner, push_row)
            owned.require_success(push_row)
            require(push_row["cleanup"].get("parentReaped") is True and
                    push_row["cleanup"].get("after", {}).get("state") == "ABSENT" and
                    push_row["cleanup"].get("signals", []) == [] and
                    push_row["cleanup"].get("errors", []) == [] and
                    not push_row.get("streamHashIncomplete", False) and
                    all(push_row[k]["complete"] for k in ("stdout", "stderr")),
                    "ORIGINAL_PUSH_FULL_PROCESS_CLOSURE")
            push_stdout = owner.read(owner.commands/(push_row["name"]+".stdout.original"))
            push_stderr = owner.read(owner.commands/(push_row["name"]+".stderr.original")).decode()
            require(push_stdout == b"" and push_stderr == "Everything up-to-date\n",
                    "ACTUAL_SINGLE_NONFORCE_UNCHANGED_REF_OUTPUT")
            push_passed = True
        except BaseException as error:
            failures.append({"stage": "publication", "type": type(error).__name__, "message": str(error)})
        finally:
            with budget.finalizing():
                if push_requested:
                    try:
                        owner.worktree = ctx["producer"]
                        after_raw = owner.git("ls-remote", "--heads", "origin", finalizing=True)
                        after_refs = remote_rows(after_raw)
                        owned.original(out/"remote-heads-after.original.txt", after_raw)
                        require(before_refs is not None and before_refs.get(TARGET_REF) == SOURCE and
                                after_refs == before_refs, "ALL_REMOTE_REFS_UNCHANGED_AFTER_VERIFICATION")
                    except BaseException as error:
                        failures.append({"stage": "remote-readback", "type": type(error).__name__, "message": str(error)})
                try:
                    owner.worktree = ctx["producer"]
                    after_source = owner.snapshot(SOURCE, SOURCE_TREE, SOURCE_FILES, finalizing=True)
                    owned.original(out/"source-after.original.json", after_source)
                    require(before_source is not None and after_source == before_source,
                            "COMPLETE_DOCS_SOURCE_AND_INDEX_UNCHANGED")
                    owner.worktree = ctx["controller"]
                    require(before_controller is not None, "BEFORE_CONTROLLER_REQUIRED")
                    after_controller = owner.snapshot(ctx["controllerSha"], before_controller["tree"],
                                                       SOURCE_FILES+4, finalizing=True)
                    owned.original(out/"controller-after.original.json", after_controller)
                    require(after_controller == before_controller, "COMPLETE_CONTROLLER_UNCHANGED")
                except BaseException as error:
                    failures.append({"stage": "source-closure", "type": type(error).__name__, "message": str(error)})
                if budget.cancel_signal is not None or time.monotonic() >= budget.deadline:
                    failures.append({"stage": "owner", "type": "CANCELLED_OR_DEADLINE",
                                     "signal": budget.cancel_signal})
                passed = not failures and push_requested and push_passed and push_pin is not None
                report = {
                    "schema": "cherri-docs-main-process-publication/1",
                    "status": "PASS_ORIGINAL_NONFORCE_DOCS_MAIN_VERIFICATION_PUSH" if passed else "FAIL",
                    "runId": ctx["runId"], "runAttempt": 1, "controllerSha": ctx["controllerSha"],
                    "source": SOURCE, "sourceTree": SOURCE_TREE, "sourceParents": SOURCE_PARENTS,
                    "sourceFiles": SOURCE_FILES, "compilerSource": COMPILER_SOURCE,
                    "previousMain": PREVIOUS_MAIN, "targetRef": TARGET_REF,
                    "operationKind": "VERIFY_ALREADY_API_PROMOTED_DOCS_MAIN",
                    "refAdvancedByThisPush": False,
                    "apiPromotionOriginal": None if auth is None else auth["apiPromotionOriginal"],
                    "pushRequested": push_requested, "pushChildStarted": push_row is not None and
                    push_row.get("pid") is not None, "pushCommandPassed": push_passed,
                    "pushResult": push_pin, "pushProcessName": None if push_row is None else push_row["name"],
                    "sourceCleanAfter": before_source is not None and after_source == before_source,
                    "controllerUnchanged": before_controller is not None and after_controller == before_controller,
                    "remoteMainBefore": None if before_refs is None else before_refs.get(TARGET_REF),
                    "remoteMainAfter": None if after_refs is None else after_refs.get(TARGET_REF),
                    "processes": owner.rows, "wholeOwnerSeconds": WHOLE_SECONDS,
                    "elapsedSeconds": time.monotonic()-budget.started,
                    "metadataSeconds": METADATA_SECONDS, "pushSeconds": PUSH_SECONDS,
                    "cleanupSeconds": CLEANUP_SECONDS, "closingReserveSeconds": CLOSING_RESERVE_SECONDS,
                    "failures": failures, "retryExecuted": False, "sourceCommitCreated": False,
                    "goExecuted": False, "testsExecuted": False, "deploymentExecuted": False,
                    "authenticatedAPIReadbackPending": True, "formalAcceptance": False,
                    "credentialOrGitConfigurationRetained": False,
                    "pushTriggeredCIClaimed": False,
                }
                with budget.defer():
                    result_pin = owned.original(out/"result.original.json", report)
                seal(owner, report, result_pin)
        print(json.dumps({"result": str(out/"result.original.json"), **result_pin,
                          "status": report["status"], "source": SOURCE, "targetRef": TARGET_REF}), flush=True)
        return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
