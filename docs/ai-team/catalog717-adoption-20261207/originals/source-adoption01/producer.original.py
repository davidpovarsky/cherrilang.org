from pathlib import Path
import argparse
import datetime
import hashlib
import json
import subprocess

ROOT = Path("/mnt/development/projects/cherri-continuous-docs717-11243ca6")
SOURCE = ROOT / "source"
BASE = "4e54f216132f274f0a2b134e314a9d590d52d734"
OLD_S = "4939c84014eb165ad7a47847ea970c74a604e0bd"
OLD_CATALOG_SHA = "40bae346ab7046010dd13c1974e5950304a2ac6d5245e1d5bb3c2f1d5b28bc14"
def sha(raw):
    return hashlib.sha256(raw).hexdigest()
def read(path):
    return Path(path).read_bytes()
def git(*arguments):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(SOURCE), *arguments], timeout=15)
def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()
def write_new(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes() == raw
def frontmatter(raw):
    assert raw.startswith(b"---\n")
    end = raw.index(b"\n---\n", 4) + len(b"\n---\n")
    while raw[end:end + 1] == b"\n":
        end += 1
    return raw[:end]

parser = argparse.ArgumentParser()
parser.add_argument("--plan", type=Path, required=True)
parser.add_argument("--plan-sha", required=True)
args = parser.parse_args()
assert sha(read(args.plan)) == args.plan_sha
plan = json.loads(args.plan.read_text())
assert plan["schema"] == "cherri-docs717-adoption-plan/1" and plan["frozen"] is True
S = plan["compilerCommit"]
assert len(S) == 40 and S != OLD_S
assert git("rev-parse", "HEAD").decode().strip() == BASE
assert not git("status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching")
compiler = Path(plan["compilerSource"])
assert subprocess.check_output(["git", "-C", str(compiler), "rev-parse", "HEAD"], timeout=15).decode().strip() == S
assert not subprocess.check_output(["git", "-C", str(compiler), "status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching"], timeout=15)
catalog_bytes = read(plan["catalog"])
capability_bytes = read(plan["capabilities"])
assert sha(catalog_bytes) == plan["catalogSHA256"]
assert sha(capability_bytes) == plan["capabilitiesSHA256"]
catalog = json.loads(catalog_bytes)
capabilities = json.loads(capability_bytes)
assert catalog["count"] == len(catalog["actions"]) == 717
sample = json.loads((ROOT / "evidence/sample01/receipt.original.json").read_text())
assert sample["status"] == "PASS_ORIGINAL_UNSIGNED_SAMPLE"
assert sample["compilerCommit"] == S and sample["compilerInvocations"] == 1
assert sample["sample"]["compilerBinarySHA256"] == plan["compilerBinarySHA256"]
baseline = json.loads((ROOT / "evidence/baseline01/result.original.json").read_text())
assert baseline["actualCatalogCount"] == 674 and baseline["inputsUnchanged"] is True
assert len(baseline["cases"]) == 3
assert baseline["compilerCommit"] == S
expected_bytes = read(plan["expectations"])
expected = json.loads(expected_bytes)
assert expected["compilerCommit"] == S and expected["catalogSHA256"] == sha(catalog_bytes)
assert expected["status"] == "FROZEN_SOURCE_BOUND_EXPECTATIONS"
catalog_relative = "assets/vendor/preview-shortcut/compiler-" + S[:8] + "/catalog.original.json"
assert expected["catalogPath"] == catalog_relative
tracked = [name.decode() for name in git("ls-files", "-z").split(b"\0") if name]
before = {name: sha(read(SOURCE / name)) for name in tracked}
changes = {}
for rel, prefix in (
    ("scripts/smoke_test_snippets.py", 'PINNED_CHERRI_COMMIT = "'),
    ("scripts/verify_generated_reference.py", 'COMPILER_SHA = "'),
):
    raw = read(SOURCE / rel)
    old = (prefix + OLD_S + '"').encode()
    new = (prefix + S + '"').encode()
    assert raw.count(old) == 1
    changes[rel] = raw.replace(old, new)
for target, canonical in (
    ("fork-language/actions.md", "docs/language-v2/actions-reference.md"),
    ("fork-language/triggers.md", "docs/language-v2/triggers-reference.md"),
):
    raw = read(compiler / canonical)
    assert sha(raw) == plan["canonicalSHA256"][canonical]
    if target.endswith("actions.md"):
        assert capabilities["schemaFingerprint"].encode() in raw
        assert b"**Total Actions:** 717" in raw
    changes[target] = frontmatter(read(SOURCE / target)) + raw
controller = read(SOURCE / "assets/shortcut-preview/preview.js")
old_url = b"../vendor/preview-shortcut/6e346d0e/catalog.original.json"
new_url = ("../vendor/preview-shortcut/compiler-" + S[:8] + "/catalog.original.json").encode()
assert controller.count(old_url) == 1 and controller.count(OLD_CATALOG_SHA.encode()) == 1
changes["assets/shortcut-preview/preview.js"] = controller.replace(old_url, new_url).replace(
    OLD_CATALOG_SHA.encode(), sha(catalog_bytes).encode())
changes["assets/shortcut-preview/sample.shortcut"] = read(ROOT / "evidence/sample01/sample.shortcut")
changes["assets/shortcut-preview/sample-provenance.json"] = read(ROOT / "evidence/sample01/sample-provenance.json")
new_files = {
    catalog_relative: catalog_bytes,
    "scripts/test_preview_catalog717.mjs": read(ROOT / "prepared/test_preview_catalog717.mjs"),
    "scripts/fixtures/preview-catalog717/expectations.json": expected_bytes,
}
provenance = {
    "schema": "cherri-preview-compiler-catalog/1",
    "repository": "https://github.com/davidpovarsky/cherri",
    "compilerCommit": S,
    "compilerBinarySHA256": plan["compilerBinarySHA256"],
    "compilerBuildReceiptSHA256": plan["compilerBuildReceiptSHA256"],
    "schemaFingerprint": capabilities["schemaFingerprint"],
    "catalog": {"version": catalog["version"], "count": catalog["count"], "sha256": sha(catalog_bytes)},
    "capabilitiesSHA256": sha(capability_bytes),
    "renderer": {"sourceCommit": "9ba2ef136756ed0978630e9de0bbcc28202aff78",
                 "moduleSHA256": "8f0f038ee711a47ce7df73d2ce1b23d56e3dbde3b5f7eeb26e474af752f68415",
                 "cssSHA256": "c4901b220979857aa96dfa7790fb1e885ab785ce5aabe4728548ca010099e836"},
    "scope": "Canonical compiler action metadata only. No Apple action execution, native UI, public publication or release acceptance.",
}
new_files[str(Path(catalog_relative).parent / "provenance.json")] = encode(provenance)
fixture_root = ROOT / "evidence/browser-fixture-intake01"
for family in ("notes", "voice"):
    for name in ("legacy.shortcut", "legacy.cherri", "receipt.original.json"):
        new_files["scripts/fixtures/preview-catalog717/" + family + "/" + name] = read(fixture_root / family / name)
history = "docs/ai-team/catalog717-adoption-20261207/previous/"
new_files[history + "sample.shortcut"] = read(SOURCE / "assets/shortcut-preview/sample.shortcut")
new_files[history + "sample-provenance.json"] = read(SOURCE / "assets/shortcut-preview/sample-provenance.json")
for name in new_files:
    assert not (SOURCE / name).exists(), name
evidence = ROOT / "evidence/source-adoption01"
evidence.mkdir()
write_new(evidence / "source-before.original.json", encode(before))
write_new(evidence / "plan.original.json", read(args.plan))
write_new(evidence / "producer.original.py", Path(__file__).read_bytes())
for rel, raw in changes.items():
    (SOURCE / rel).write_bytes(raw)
    assert read(SOURCE / rel) == raw
for rel, raw in new_files.items():
    write_new(SOURCE / rel, raw)
after = {name: sha(read(SOURCE / name)) for name in tracked}
assert all(before[name] == after[name] for name in tracked if name not in changes)
assert sha(read(SOURCE / "assets/shortcut-preview/sample.cherri")) == "d3092a875db43f1fda0459b30fa0eab51f6b53444473f0490756b830a4a92daf"
write_new(evidence / "source-after.original.json", encode(after))
diff = git("diff", "--binary")
write_new(evidence / "tracked.diff.original", diff)
receipt = {
    "schema": "cherri-docs717-source-adoption/1",
    "atUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "base": BASE, "compilerCommit": S, "planSHA256": args.plan_sha,
    "existingFiles": len(tracked), "oldFilesPreserved": len([name for name in tracked if name not in changes]),
    "changedFiles": {name: {"beforeSHA256": before[name], "afterSHA256": after[name]}
                     for name in changes if before[name] != after[name]},
    "newFiles": {name: {"bytes": len(raw), "sha256": sha(raw)} for name, raw in new_files.items()},
    "trackedDiffSHA256": sha(diff), "old674AssetsAndProvenancePreserved": True,
    "rendererPackageUnchanged": True, "allThreeOldBrowserDriversUnchanged": True,
    "compilerBuilds": 0, "generatorInvocations": 0, "nativeInvocations": 0,
    "candidateBrowserStatus": "NOT_RUN", "originalPRCI": "PENDING", "publication": False,
}
write_new(evidence / "receipt.original.json", encode(receipt))
print(json.dumps({"changedFiles": list(receipt["changedFiles"]), "newFiles": len(new_files),
                  "receipt": str(evidence / "receipt.original.json"),
                  "sha256": sha(read(evidence / "receipt.original.json"))}), flush=True)
