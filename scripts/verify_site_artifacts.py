#!/usr/bin/env python3
"""Verify built Jekyll artifacts against the checked-in canonical reference."""
import argparse
import ast
from collections import Counter
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urljoin, urlsplit


class PageText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.links = []
        self.resources = []
        self.frames = []
        self.start_links = []
        self.navigation_links = []
        self.in_navigation = 0
        self.headings = []
        self.section_headings = []
        self.action_headings = []
        self.id_counts = Counter()
        self.current_section = None
        self.heading = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.id_counts[attrs["id"]] += 1
        if tag in ("h1", "h2", "h3"):
            self.heading = {"level": tag, "id": attrs.get("id", ""), "parts": [], "links": []}
        if tag == "nav":
            self.in_navigation += 1
        if tag == "a" and "href" in attrs:
            self.links.append(attrs["href"])
            if self.heading is not None:
                self.heading["links"].append((attrs["href"], attrs.get("aria-labelledby", "")))
            if self.in_navigation:
                self.navigation_links.append(attrs["href"])
            if attrs.get("id") == "start-authoring":
                self.start_links.append(attrs["href"])
        if tag in ("img", "script") and attrs.get("src"):
            self.resources.append(attrs["src"])
        if tag == "link" and attrs.get("href"):
            self.resources.append(attrs["href"])
        if tag == "iframe":
            self.frames.append(attrs)

    def handle_endtag(self, tag):
        if self.heading is not None and tag == self.heading["level"]:
            anchor, name = self.heading["id"], "".join(self.heading["parts"]).strip()
            if tag == "h2":
                # Preserve the original trigger-family interface.
                self.headings.append((anchor, name))
            if tag in ("h1", "h2"):
                self.section_headings.append((anchor, name))
                self.current_section = anchor
            else:
                self.action_headings.append({"id": anchor, "name": name,
                                             "section": self.current_section,
                                             "links": self.heading["links"]})
            self.heading = None
        if tag == "nav":
            self.in_navigation = max(0, self.in_navigation - 1)

    def handle_data(self, data):
        self.parts.append(data)
        if self.heading is not None:
            self.heading["parts"].append(data)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def built_page(site, route):
    target = site / route.lstrip("/")
    candidates = (target, Path(str(target) + ".html"), target / "index.html")
    pages = [path for path in candidates if path.is_file()]
    if len(pages) != 1:
        raise RuntimeError("Built site is missing a unique page: " + route)
    return pages[0]


def inspect_page(path):
    parser = PageText()
    parser.feed(path.read_text(encoding="utf-8"))
    return parser


def verify_current_entry_points(site, root, search, baseurl):
    config = (root / "_config.yml").read_text(encoding="utf-8")
    configured = re.search(r'^baseurl:\s*["\']?([^"\'\n]*)["\']?\s*$', config, re.MULTILINE)
    if not configured or configured.group(1).rstrip("/") != baseurl:
        raise RuntimeError("Built base URL differs from the fork configuration")
    origin = "https://davidpovarsky.github.io"
    if not re.search(r'^url:\s*["\']?' + re.escape(origin) + r'["\']?\s*$', config, re.MULTILINE):
        raise RuntimeError("Fork publication origin differs from its configuration")
    if (root / "CNAME").exists() or (site / "CNAME").exists():
        raise RuntimeError("Fork publication must not carry the upstream custom domain")

    routes = {"/"}
    for source in (root / "fork-language").glob("*.md"):
        match = re.search(r"^permalink:\s*(/\S+)\s*$", source.read_text(encoding="utf-8"), re.MULTILINE)
        if not match:
            raise RuntimeError("Current documentation page has no stable route: " + source.name)
        routes.add(match.group(1))
    active_paths = {(baseurl + route).rstrip("/") for route in routes}
    relative_paths = {route.rstrip("/") for route in routes}
    client = (site / "assets/js/just-the-docs.js").read_text(encoding="utf-8")
    request = "request.open('GET', '" + baseurl + "/assets/js/search-data.json', true)"
    if request not in client or "resultLink.setAttribute('href', doc.url)" not in client:
        raise RuntimeError("Search client does not load and use the verified project URLs")
    indexed_paths = set()
    for row in search.values():
        if not isinstance(row, dict):
            raise RuntimeError("Jekyll search index contains a non-object entry")
        relative = urlsplit(str(row.get("relUrl", "")))
        path = unquote(relative.path).rstrip("/")
        if relative.scheme or relative.netloc or path not in relative_paths:
            raise RuntimeError("Default search includes a historical route: " + path)
        target = urlsplit(str(row.get("url", "")))
        if (target.scheme or target.netloc or target.path != baseurl + relative.path
                or target.query != relative.query or target.fragment != relative.fragment):
            raise RuntimeError("Search result URL does not match its project-base route")
        indexed_paths.add(unquote(target.path).rstrip("/"))
    if indexed_paths != active_paths:
        raise RuntimeError("Default search omits a current documentation route")

    checked_links = 0
    for route in sorted(routes):
        page = built_page(site, route)
        parsed = inspect_page(page)
        if route == "/":
            expected_start = baseurl + "/fork-language/guide"
            if parsed.start_links != [expected_start]:
                raise RuntimeError("Home page lacks its unique current-guide entry point")
            if "https://github.com/davidpovarsky/cherri" not in parsed.links:
                raise RuntimeError("Home page does not identify the fork source")
        elif not any(link.startswith("https://github.com/davidpovarsky/cherrilang.org/tree/main/")
                     for link in parsed.links):
            raise RuntimeError("Current page edit link does not identify the fork repository")
        for link in parsed.navigation_links:
            target = urlsplit(urljoin(origin + baseurl + route, link))
            if target.netloc == urlsplit(origin).netloc and unquote(target.path).rstrip("/") not in active_paths:
                raise RuntimeError("Default navigation recommends a historical route: " + target.path)
        for link in parsed.links + parsed.resources:
            if not link or link.startswith("#") or urlsplit(link).scheme in ("mailto", "data", "javascript"):
                continue
            target = urlsplit(urljoin(origin + baseurl + route, link))
            if target.netloc != urlsplit(origin).netloc:
                continue
            path = unquote(target.path)
            if not path.startswith(baseurl + "/"):
                raise RuntimeError("Current page contains a link outside the project base URL: " + path)
            local = path[len(baseurl):]
            candidate = site / local.lstrip("/")
            if not candidate.is_file():
                built_page(site, local)
            checked_links += 1
    archive = inspect_page(built_page(site, "/language/"))
    if "Reference archive." not in " ".join(archive.parts):
        raise RuntimeError("Historical page is missing the current-guide notice")
    return {"baseUrl": baseurl, "publicationOrigin": origin,
            "currentSearchRoutes": sorted(indexed_paths),
            "verifiedLocalLinks": checked_links, "historicalSearchEntries": 0}



def verify_trigger_page(site, root, search):
    reference = root / "fork-language/triggers.md"
    source = reference.read_text(encoding="utf-8")
    route = re.search(r"^permalink:\s*(/\S+)\s*$", source, re.MULTILINE)
    fingerprints = re.findall(r"^\*\*Trigger Fingerprint:\*\* ([0-9a-f]{64})$", source, re.MULTILINE)
    families = re.findall(r"^## ([A-Za-z][A-Za-z0-9]*)$", source, re.MULTILINE)
    if not route or len(fingerprints) != 1 or len(families) != 28 or families != sorted(set(families)):
        raise RuntimeError("Generated trigger reference has incomplete metadata")
    route = route.group(1).rstrip("/")
    page = built_page(site, route)
    rows = [row for row in search.values()
            if isinstance(row, dict) and urlsplit(str(row.get("relUrl", ""))).path.rstrip("/") == route]
    if not rows:
        raise RuntimeError("Trigger reference is absent from Jekyll search")
    parsed = inspect_page(page)
    page_text = " ".join(parsed.parts)
    search_text = " ".join(str(row.get(field, "")) for row in rows for field in ("title", "content"))
    for label, text in (("rendered trigger page", page_text), ("trigger search index", search_text)):
        if fingerprints[0] not in text:
            raise RuntimeError(label + " lost canonical trigger metadata")
    # A substring is insufficient: the family "app" also occurs in other
    # families' "apps" parameters. Bind each actual heading to its search row.
    anchors = [anchor for anchor, _ in parsed.headings]
    if ([name for _, name in parsed.headings] != families
            or any(not anchor for anchor in anchors) or len(set(anchors)) != len(anchors)):
        raise RuntimeError("rendered trigger page lost canonical trigger metadata: family headings")
    for anchor, family in parsed.headings:
        matches = [row for row in rows if str(row.get("title", "")).strip() == family]
        if (len(matches) != 1
                or unquote(urlsplit(str(matches[0].get("relUrl", ""))).fragment) != anchor):
            raise RuntimeError("trigger search index lost canonical trigger metadata: family entries")
    return {"sourceTriggerReferenceSha256": sha256(reference),
            "renderedTriggerPage": page.relative_to(site).as_posix(),
            "renderedTriggerPageSha256": sha256(page),
            "triggerFingerprint": fingerprints[0], "triggerFamilyCount": len(families),
            "triggerSearchEntries": len(rows)}


def verify_action_identities(parsed, names, action_rows, page_title):
    """Bind source callables to real headings, self-links and search sections."""
    headings = parsed.action_headings
    if ([row["name"] for row in headings] != names or len(set(names)) != len(names)):
        raise RuntimeError("rendered action page lost canonical heading identities")
    anchors = [row["id"] for row in headings]
    if (any(not anchor or re.search(r"\s", anchor) for anchor in anchors)
            or len(set(anchors)) != len(anchors)
            or any(parsed.id_counts[anchor] != 1 for anchor in anchors)):
        raise RuntimeError("rendered action page lost unique action anchors")
    for row in headings:
        if row["links"] != [("#" + row["id"], row["id"])]:
            raise RuntimeError("rendered action page has an unbound action heading link")

    sections = parsed.section_headings
    section_anchors = [anchor for anchor, _ in sections]
    if (any(not anchor for anchor in section_anchors)
            or len(set(section_anchors)) != len(section_anchors)
            or any(parsed.id_counts[anchor] != 1 for anchor in section_anchors)):
        raise RuntimeError("rendered action page lost unique search-section anchors")
    # Jekyll also indexes one whole-page overview without a fragment.
    # Bind it to source frontmatter instead of ignoring empty-anchor rows.
    expected_search = sections + [("", page_title)]
    observed = []
    rows_by_anchor = {}
    for row in action_rows:
        title, relative = row.get("title"), row.get("relUrl")
        if not isinstance(title, str) or not isinstance(relative, str):
            raise RuntimeError("action search index lost canonical section anchors")
        anchor = unquote(urlsplit(relative).fragment)
        observed.append((anchor, title.strip()))
        rows_by_anchor[anchor] = row
    if (len(observed) != len(expected_search) or set(observed) != set(expected_search)
            or len(rows_by_anchor) != len(expected_search)):
        raise RuntimeError("action search index lost canonical section anchors")
    # Index each search section once; the large general module has hundreds
    # of callables, so rescanning its entire text for each name is unnecessary.
    contents = {anchor: str(row.get("content", "")) for anchor, row in rows_by_anchor.items()}
    tokens = {anchor: set(re.findall(r"[A-Za-z0-9_]+", content))
              for anchor, content in contents.items()}
    for row in headings:
        name, section = row["name"], row["section"]
        if re.fullmatch(r"[A-Za-z0-9_]+", name):
            found = name in tokens.get(section, set())
        else:
            found = re.search(r"(?<![A-Za-z0-9_])" + re.escape(name) +
                              r"(?![A-Za-z0-9_])", contents.get(section, "")) is not None
        if not found:
            raise RuntimeError("action search index lost action identity in its canonical section")
    return {"actionHeadingCount": len(headings),
            "actionSearchSectionCount": len(sections),
            "actionPageSearchEntries": 1,
            "actionAnchorBindingsVerified": True}


def verify_preview_page(site, root, search, baseurl, current_routes):
    reference = root / "fork-language/preview.md"
    if not reference.exists():
        return {}
    if not reference.is_file() or reference.is_symlink():
        raise RuntimeError("Preview source must be a regular current documentation page")
    source = reference.read_text(encoding="utf-8")
    frontmatter = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|$)", source, re.DOTALL)
    titles = re.findall(r"^title:\s*(\S[^\r\n]*?)\s*$", frontmatter[1], re.MULTILINE) if frontmatter else []
    routes = re.findall(r"^permalink:\s*(/\S+)\s*$", frontmatter[1], re.MULTILINE) if frontmatter else []
    if len(titles) != 1 or routes != ["/fork-language/preview"]:
        raise RuntimeError("Preview source has no unique canonical title and route")
    source_parser = PageText()
    source_parser.feed(source)
    if (len(source_parser.frames) != 1 or
            not re.fullmatch(r"\{\{\s*(['\"])/assets/shortcut-preview/index\.html\1\s*\|\s*relative_url\s*\}\}",
                             source_parser.frames[0].get("src", "")) or
            not source_parser.frames[0].get("title")):
        raise RuntimeError("Preview source does not bind its original interactive entry")
    page = built_page(site, routes[0])
    parsed = inspect_page(page)
    entry = baseurl + "/assets/shortcut-preview/index.html"
    if (len(parsed.frames) != 1 or parsed.frames[0].get("src") != entry or
            parsed.frames[0].get("title") != source_parser.frames[0]["title"]):
        raise RuntimeError("rendered preview page has an unbound interactive frame")
    if parsed.links.count(entry) != 1:
        raise RuntimeError("rendered preview page has an unbound standalone entry")
    if sum(name == titles[0] for _, name in parsed.section_headings) != 1:
        raise RuntimeError("rendered preview page lost its canonical heading identity")
    built_page(site, "/assets/shortcut-preview/index.html")
    for current in current_routes:
        current_page = inspect_page(built_page(site, current[len(baseurl):] or "/"))
        if current_page.navigation_links.count(baseurl + routes[0]) != 1:
            raise RuntimeError("rendered preview page is absent from current navigation: " + current)
    rows = [row for row in search.values()
            if urlsplit(str(row.get("relUrl", ""))).path.rstrip("/") == routes[0]]
    if (len(rows) != 1 or rows[0].get("relUrl") != routes[0] or
            rows[0].get("url") != baseurl + routes[0] or
            rows[0].get("doc") != titles[0] or rows[0].get("title") != titles[0] or
            not isinstance(rows[0].get("content"), str) or not rows[0]["content"].strip()):
        raise RuntimeError("preview search index lost its canonical page identity")
    return {"sourcePreviewPageSha256": sha256(reference),
            "renderedPreviewPage": page.relative_to(site).as_posix(),
            "renderedPreviewPageSha256": sha256(page), "previewSearchEntries": len(rows),
            "previewEntryPointBindingsVerified": True}


def verify(site, root, baseurl="/cherrilang.org"):
    baseurl = baseurl.rstrip("/")
    if not baseurl.startswith("/") or "?" in baseurl or "#" in baseurl or ".." in baseurl:
        raise RuntimeError("Expected a project-site base URL")
    evidence = site / "docs/ai-team"
    if evidence.exists() or evidence.is_symlink():
        raise RuntimeError("Built site includes repository-only development evidence")
    reference = root / "fork-language/actions.md"
    source = reference.read_text(encoding="utf-8")
    permalink = re.search(r"^permalink:\s*(/\S+)\s*$", source, re.MULTILINE)
    page_titles = re.findall(r"^title:\s*(\S[^\r\n]*?)\s*$", source, re.MULTILINE)
    fingerprints = re.findall(r"Fingerprint:\*\*\s*`([0-9a-f]{64})`", source, re.IGNORECASE)
    names = re.findall(r"^###\s+`([^`]+)`\s*$", source, re.MULTILINE)
    native_count = re.search(r"\*\*Total Actions:\*\*\s*(\d+)", source)
    if not permalink or len(page_titles) != 1 or not fingerprints or not names or not native_count:
        raise RuntimeError("Generated action reference has incomplete metadata")
    if len(names) < int(native_count.group(1)):
        raise RuntimeError("Generated action reference lost declared native signatures")

    route = permalink.group(1).rstrip("/")
    action_page = built_page(site, route)
    parser = inspect_page(action_page)
    page_text = " ".join(parser.parts)

    search_path = site / "assets/js/search-data.json"
    search = json.loads(search_path.read_text(encoding="utf-8"))
    if not isinstance(search, dict) or not search:
        raise RuntimeError("Jekyll search index is empty or malformed")
    entry_points = verify_current_entry_points(site, root, search, baseurl)
    triggers = verify_trigger_page(site, root, search)
    action_rows = []
    for row in search.values():
        if not isinstance(row, dict):
            raise RuntimeError("Jekyll search index contains a non-object entry")
        if urlsplit(str(row.get("relUrl", ""))).path.rstrip("/") == route:
            action_rows.append(row)
    if not action_rows:
        raise RuntimeError("Action reference is absent from Jekyll search")
    search_text = " ".join(
        str(row.get(field, "")) for row in action_rows for field in ("title", "content")
    )
    for label, text in (("rendered action page", page_text), ("search index", search_text)):
        missing_fingerprints = [value for value in fingerprints if value not in text]
        missing_names = [name for name in names if name not in text]
        if missing_fingerprints or missing_names:
            raise RuntimeError(
                f"{label} lost canonical metadata: fingerprints={missing_fingerprints}, "
                f"signatures={missing_names[:10]}"
            )

    action_identities = verify_action_identities(parser, names, action_rows, page_titles[0])
    preview = verify_preview_page(site, root, search, baseurl, entry_points["currentSearchRoutes"])

    module = ast.parse((root / "scripts/smoke_test_snippets.py").read_text(encoding="utf-8"))
    compiler_commit = None
    for node in module.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "PINNED_CHERRI_COMMIT"
            for target in node.targets
        ):
            compiler_commit = ast.literal_eval(node.value)
    if not isinstance(compiler_commit, str) or not re.fullmatch(r"[0-9a-f]{40}", compiler_commit):
        raise RuntimeError("Documentation compiler pin is not immutable")
    docs_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    dirty = subprocess.check_output(
        ["git", "status", "--porcelain", "--untracked-files=normal"], cwd=root, text=True
    ).strip()
    if dirty:
        raise RuntimeError("Site build changed the source checkout: " + dirty)
    return {
        "formatVersion": 2,
        **entry_points,
        **triggers,
        **action_identities,
        **preview,
        "docsCommit": docs_commit,
        "compilerCommit": compiler_commit,
        "sourceTreeClean": True,
        "sourceReferenceSha256": sha256(reference),
        "renderedActionPage": action_page.relative_to(site).as_posix(),
        "renderedActionPageSha256": sha256(action_page),
        "searchIndexSha256": sha256(search_path),
        "schemaFingerprints": fingerprints,
        "nativeActionCount": int(native_count.group(1)),
        "renderedReferenceSignatures": len(names),
        "searchEntries": len(search),
        "actionSearchEntries": len(action_rows),
        "sitePublished": False,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", required=True, type=Path)
    parser.add_argument("--baseurl", default="/cherrilang.org")
    parser.add_argument("--evidence-out", required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    receipt = verify(args.site.resolve(), root, args.baseurl)
    args.evidence_out.parent.mkdir(parents=True, exist_ok=True)
    args.evidence_out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
