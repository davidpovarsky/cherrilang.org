#!/usr/bin/env python3
"""Corrupt and restore actual built Jekyll artifacts; never synthesize a passing site."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
sys.dont_write_bytecode = True
import verify_site_artifacts as verifier


def inventory(site):
    return {p.relative_to(site).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in site.rglob("*") if p.is_file()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", required=True, type=Path)
    parser.add_argument("--baseurl", default="/cherrilang.org")
    parser.add_argument("--source-root", type=Path,
                        default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--evidence-out", required=True, type=Path)
    args = parser.parse_args()
    site = args.site.resolve()
    root = args.source_root.resolve()
    baseline = verifier.verify(site, root, args.baseurl)
    before = inventory(site)
    records = []
    def rejected(name, path, mutate, expected):
        original = path.read_bytes()
        try:
            changed = mutate(original)
            if changed == original:
                raise RuntimeError("Mutation did not change the actual artifact: " + name)
            path.write_bytes(changed)
            try:
                verifier.verify(site, root, args.baseurl)
            except RuntimeError as error:
                if expected not in str(error):
                    raise RuntimeError("Wrong rejection for " + name + ": " + str(error)) from error
                records.append({"name":name, "rejected":True, "diagnostic":str(error)})
            else:
                raise RuntimeError("Damaged built artifact was accepted: " + name)
        finally:
            path.write_bytes(original)
    search = site / "assets/js/search-data.json"

    # Use a copy so an interrupted control cannot leave evidence in the Pages upload.
    with tempfile.TemporaryDirectory() as temporary:
        copy = shutil.copytree(site, Path(temporary) / "site")
        evidence = copy / "docs/ai-team/nested"
        evidence.mkdir(parents=True)
        shutil.copyfile(search, evidence / "receipt.json")
        try:
            verifier.verify(copy, root, args.baseurl)
        except RuntimeError as error:
            if str(error) != "Built site includes repository-only development evidence":
                raise
            records.append({"name": "repository-evidence-in-pages", "rejected": True, "diagnostic": str(error)})
        else:
            raise RuntimeError("Built site with development evidence was accepted")

    def legacy(raw):
        data = json.loads(raw)
        data["synthetic-historical-control"] = {
            "title":"Historical control", "content":"Legacy syntax",
            "relUrl":"/language/raw-actions",
            "url":args.baseurl + "/language/raw-actions"}
        return json.dumps(data).encode()
    def wrong_base(raw):
        data = json.loads(raw)
        key = next(iter(data))
        data[key]["url"] = data[key]["relUrl"]
        return json.dumps(data).encode()
    rejected("historical-route-in-default-search", search, legacy,
             "Default search includes a historical route")
    rejected("search-result-without-project-base", search, wrong_base,
             "Search result URL does not match its project-base route")
    rejected("client-search-request-without-project-base", site / "assets/js/just-the-docs.js",
             lambda raw: raw.replace((args.baseurl + "/assets/js/search-data.json").encode(),
                                     b"/assets/js/search-data.json"),
             "Search client does not load and use the verified project URLs")
    rejected("missing-home-authoring-entry", site / "index.html",
             lambda raw: raw.replace(b'id="start-authoring"',b'id="removed-authoring-control"'),
             "Home page lacks its unique current-guide entry point")
    rejected("missing-home-image", site / "index.html",
             lambda raw: raw.replace(b"/assets/cherri_icon.png",b"/assets/missing-control.png"),
             "Built site is missing a unique page")
    action = site / baseline["renderedActionPage"]
    fingerprint = baseline["schemaFingerprints"][0].encode()
    rejected("damaged-canonical-action-fingerprint", action,
             lambda raw: raw.replace(fingerprint,b"0"*64),
             "rendered action page lost canonical metadata")
    trigger = site / baseline["renderedTriggerPage"]
    trigger_fingerprint = baseline["triggerFingerprint"].encode()
    rejected("damaged-canonical-trigger-fingerprint", trigger,
             lambda raw: raw.replace(trigger_fingerprint, b"0"*64),
             "rendered trigger page lost canonical trigger metadata")
    def missing_rendered_trigger_family(raw):
        # Remove the whole short-name family, retaining the unrelated "apps"
        # occurrences that defeated a substring-only inventory.
        changed, count = re.subn(rb'<h2\b[^>]*\bid="app"[^>]*>.*?(?=<h2\b|\Z)',
                                 b"", raw, count=1, flags=re.DOTALL)
        if count != 1 or b"apps" not in changed:
            raise RuntimeError("Short-family deletion did not retain overlapping parameter text")
        return changed
    rejected("missing-rendered-trigger-family", trigger, missing_rendered_trigger_family,
             "rendered trigger page lost canonical trigger metadata")
    def missing_trigger_family(raw):
        data = json.loads(raw)
        keys = [key for key, row in data.items()
                if row.get("relUrl", "").split("#")[0].rstrip("/") == "/fork-language/triggers"
                and str(row.get("title", "")).strip() == "app"]
        if len(keys) != 1:
            raise RuntimeError("Expected one actual app family search entry")
        del data[keys[0]]
        if not any("apps" in str(row.get("content", "")) for row in data.values()):
            raise RuntimeError("Short-family deletion lost the overlapping parameter text")
        return json.dumps(data).encode()
    rejected("missing-search-trigger-family", search, missing_trigger_family,
             "trigger search index lost canonical trigger metadata")
    # These faults retain the original signature text. Substring membership
    # alone accepted every original five-case baseline; real anchors matter.
    raw = action.read_bytes()
    headings = list(re.finditer(rb"<h3\b[^>]*>.*?</h3>", raw, re.DOTALL))
    if len(headings) != baseline["renderedReferenceSignatures"] or len(headings) < 2:
        raise RuntimeError("Expected the complete actual action heading inventory")
    first, second = headings[0].group(0), headings[1].group(0)
    first_id = re.search(rb'\bid="([^"]+)"', first).group(1)
    second_id = re.search(rb'\bid="([^"]+)"', second).group(1)
    first_name = re.search(rb"<code\b[^>]*>([^<]+)</code>", first).group(1)
    paragraph = re.sub(rb"<h3\b[^>]*>", b"<p>", first, count=1).replace(b"</h3>", b"</p>")
    rejected("missing-action-heading-with-text-retained", action,
             lambda raw: raw.replace(first, paragraph, 1),
             "rendered action page lost canonical heading identities")
    rejected("missing-action-anchor-with-text-retained", action,
             lambda raw: raw.replace(first, first.replace(b' id="' + first_id + b'"', b"", 1), 1),
             "rendered action page lost unique action anchors")
    rejected("broken-action-heading-self-link", action,
             lambda raw: raw.replace(first, first.replace(b'href="#' + first_id + b'"',
                                      b'href="#synthetic-broken-action-anchor"', 1), 1),
             "rendered action page has an unbound action heading link")
    rejected("broken-action-heading-accessible-label", action,
             lambda raw: raw.replace(first, first.replace(b'aria-labelledby="' + first_id + b'"',
                                      b'aria-labelledby="synthetic-broken-action-label"', 1), 1),
             "rendered action page has an unbound action heading link")
    duplicate = second.replace(b'id="' + second_id + b'"', b'id="' + first_id + b'"', 1)
    duplicate = duplicate.replace(b'href="#' + second_id + b'"', b'href="#' + first_id + b'"', 1)
    duplicate = duplicate.replace(b'aria-labelledby="' + second_id + b'"',
                                  b'aria-labelledby="' + first_id + b'"', 1)
    rejected("duplicate-action-anchor-with-text-retained", action,
             lambda raw: raw.replace(second, duplicate, 1),
             "rendered action page lost unique action anchors")
    rejected("changed-action-heading-with-signature-retained", action,
             lambda raw: raw.replace(first, first.replace(b">" + first_name + b"</code>",
                                      b">syntheticForeignHeading</code>", 1), 1),
             "rendered action page lost canonical heading identities")

    def action_section(data):
        keys = [key for key, row in data.items()
                if row.get("relUrl", "").split("#")[0].rstrip("/") == "/fork-language/actions"
                and str(row.get("title", "")).startswith("Module: ")]
        if not keys:
            raise RuntimeError("Expected actual generated action search modules")
        return keys[0]

    def broken_action_search_anchor(raw):
        data = json.loads(raw)
        row = data[action_section(data)]
        row["relUrl"] = "/fork-language/actions#synthetic-broken-module-anchor"
        row["url"] = args.baseurl + row["relUrl"]
        return json.dumps(data).encode()

    def duplicate_action_search_section(raw):
        data = json.loads(raw)
        if "synthetic-duplicate-action-module" in data:
            raise RuntimeError("Synthetic fault key already exists")
        data["synthetic-duplicate-action-module"] = dict(data[action_section(data)])
        return json.dumps(data).encode()

    rejected("broken-action-search-anchor-with-text-retained", search,
             broken_action_search_anchor, "action search index lost canonical section anchors")
    rejected("duplicate-action-search-module-with-text-retained", search,
             duplicate_action_search_section, "action search index lost canonical section anchors")

    def changed_action_page_title(raw):
        data = json.loads(raw)
        keys = [key for key, row in data.items()
                if row.get("relUrl") == "/fork-language/actions"]
        if len(keys) != 1:
            raise RuntimeError("Expected exactly one actual action page overview")
        data[keys[0]]["title"] = "Synthetic unbound action page overview"
        return json.dumps(data).encode()

    rejected("unbound-action-search-page-title", search,
             changed_action_page_title, "action search index lost canonical section anchors")

    def action_name_prefix_only(raw):
        data = json.loads(raw)
        key = action_section(data)
        name = first_name.decode("utf-8")
        pattern = r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])"
        content, count = re.subn(pattern, name + "SyntheticSuffix", data[key]["content"])
        if count == 0:
            raise RuntimeError("Actual action module does not contain its first callable")
        data[key]["content"] = content
        return json.dumps(data).encode()

    rejected("action-search-name-prefix-is-not-identity", search,
             action_name_prefix_only, "action search index lost action identity in its canonical section")
    if "sourcePreviewPageSha256" in baseline:
        def preview_keys(data):
            return [key for key, row in data.items()
                    if verifier.urlsplit(str(row.get("relUrl", ""))).path.rstrip("/") == "/fork-language/preview"]

        def missing_preview_route(raw):
            data = json.loads(raw)
            for key in preview_keys(data):
                del data[key]
            return json.dumps(data).encode()

        def duplicate_preview_overview(raw):
            data = json.loads(raw)
            keys = preview_keys(data)
            if len(keys) != 1 or "synthetic-duplicate-preview-overview" in data:
                raise RuntimeError("Expected the single actual Preview page overview")
            data["synthetic-duplicate-preview-overview"] = dict(data[keys[0]])
            return json.dumps(data).encode()

        def unbound_preview_title(raw):
            data = json.loads(raw)
            keys = preview_keys(data)
            if len(keys) != 1:
                raise RuntimeError("Expected the single actual Preview page overview")
            data[keys[0]]["title"] = "Synthetic unbound Preview overview"
            return json.dumps(data).encode()

        rejected("missing-preview-search-route", search, missing_preview_route,
                 "Default search omits a current documentation route")
        rejected("duplicate-preview-search-overview", search, duplicate_preview_overview,
                 "preview search index lost its canonical page identity")
        rejected("unbound-preview-search-title", search, unbound_preview_title,
                 "preview search index lost its canonical page identity")
        preview = site / baseline["renderedPreviewPage"]
        entry = (args.baseurl + "/assets/shortcut-preview/index.html").encode()
        rejected("broken-preview-frame-target-with-text-retained", preview,
                 lambda raw: raw.replace(b'<iframe src="' + entry + b'"',
                                         b'<iframe src="#broken-preview-frame"', 1),
                 "rendered preview page has an unbound interactive frame")
        rejected("missing-preview-fallback-with-text-retained", preview,
                 lambda raw: raw.replace(b'<a href="' + entry + b'">',
                                         b'<a href="#removed-standalone-preview-entry">', 1),
                 "rendered preview page has an unbound standalone entry")
        rejected("missing-preview-navigation-entry", site / "index.html",
                 lambda raw: raw.replace(('href="' + args.baseurl + '/fork-language/preview"').encode(),
                                         b'href="#removed-preview-navigation"', 1),
                 "rendered preview page is absent from current navigation")
    if inventory(site) != before:
        raise RuntimeError("Negative controls did not restore the exact built artifacts")
    restored = verifier.verify(site, root, args.baseurl)
    if restored != baseline:
        raise RuntimeError("Restored site receipt differs from its verified baseline")
    receipt = {"formatVersion":1,"docsCommit":baseline["docsCommit"],
               "compilerCommit":baseline["compilerCommit"],"passed":len(records),
               "failed":0,"skipped":0,"artifactsRestoredExactly":True,"controls":records}
    args.evidence_out.write_bytes((json.dumps(receipt,indent=2)+"\n").encode())
    print(json.dumps(receipt,indent=2))


if __name__ == "__main__":
    main()
