"""Pure original Docs predicates plus one explicitly NEW file-only site ingress.
No producer main, process, cache invocation, Git command, test, or network function
is imported. Path is supplied by the reader's read-only ZIP/source view.
"""
from collections import Counter
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit
import ast,hashlib,json,math,re


COMPILER_SHA = "10fb71d70414509aceeeaf12c0e26f26992c5b8e"


DOCS_ORIGIN = "https://github.com/davidpovarsky/cherrilang.org"


PACKAGE = "github.com/electrikmilk/cherri/tools/language-docs"


PARENTS = (
    "TestGeneratedReferenceIncludesSeparateMacroContracts",
    "TestP15D01PrimaryParameterContract",
    "TestP15D01AllGeneratedSignaturesAndCategories",
    "TestP15D01CheckGateProducesAndRejectsFaults",
)


MUTATIONS = (
    "optional_primary", "typed_default", "callable_identity", "wire_key",
    "return_type", "macro_identity", "scoped_dialect", "scoped_void_result",
    "block_header", "block_input_type", "block_optionality",
    "selector_cardinality", "selector_dialect",
    "missing_category", "extra_section",
)


EXPECTED_TESTS = frozenset(PARENTS + tuple(PARENTS[-1] + "/" + name for name in MUTATIONS))


TEST_PATTERN = "^(" + "|".join(PARENTS) + ")$"


EXPECTED_MACROS = (
    b"cache", b"debugAssert", b"debugClearLogs", b"debugExport", b"debugExportTrace",
    b"debugFinish", b"debugLog", b"debugLogPrevious", b"debugShowLogs",
    b"debugStartTimer", b"debugStopTimer", b"debugTrace", b"debugTraceEvent",
    b"measure", b"paginate", b"paginateSelect", b"require",
)


FRONTMATTER = (b"---\ntitle: Actions Reference\nparent: Language v2.0\nlayout: default\n"
               b"nav_order: 2\npermalink: /fork-language/actions\n---\n\n")


MAX_LOG = 16 * 1024 * 1024


MAX_REFERENCE = 4 * 1024 * 1024


DOCS_FILES = (
    ".github/workflows/docs-smoke-test.yml", "scripts/smoke_test_snippets.py",
    "scripts/test_smoke_test_snippets.py", "scripts/verify_generated_reference.py",
    "scripts/test_generated_reference_contract.py",
    "scripts/fixtures/generated-reference-s708-go-controls.jsonl",
    "scripts/fixtures/generated-reference-s708-go-process.json",
    "fork-language/actions.md", "fork-language/triggers.md",
)


COMPILER_FILES = (
    "go.mod", "go.sum", "tools/language-docs/main.go",
    "tools/language-docs/macro_metadata_test.go", "tools/language-docs/p15_contract_test.go",
    "docs/language-v2/actions-reference.md", "tools/language-docs/triggers.go",
    "internal/language/schema/trigger_catalog.go", "docs/language-v2/triggers-reference.md",
)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def utc(value):
    require(isinstance(value, str), "missing UTC timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(parsed.utcoffset() is not None and parsed.utcoffset().total_seconds() == 0,
            "timestamp is not UTC")
    return parsed


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result

    def invalid(_):
        raise RuntimeError("nonfinite JSON value")

    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def _verify_go_events(raw, process, expected_tests, mutations):
    """Validate one explicitly bound inventory; current CI uses verify_go_events."""
    require(expected_tests == frozenset(PARENTS + tuple(PARENTS[-1] + "/" + name for name in mutations)),
            "Go inventory binding differs")
    run, passed = Counter(), Counter()
    package_start = package_pass = 0
    start, finish = utc(process["started_utc"]), utc(process["finished_utc"])
    for number, line in enumerate(raw.splitlines(), 1):
        require(line.strip(), "blank/non-JSON Go event")
        event = strict_json(line)
        require(isinstance(event, dict) and event.get("Package") == PACKAGE, "foreign Go package")
        require(start <= utc(event.get("Time")) <= finish, "Go event outside actual process interval")
        action = event.get("Action")
        require(action in ("start", "run", "pass", "output"), "failed/skipped/unknown Go event")
        require(not package_pass, "Go event after package terminal")
        if "Elapsed" in event:
            elapsed = event["Elapsed"]
            require(type(elapsed) in (int, float) and math.isfinite(elapsed) and elapsed >= 0,
                    "invalid Go elapsed value")
        if "Test" in event:
            name = event["Test"]
            require(isinstance(name, str) and name in expected_tests and package_start == 1,
                    "unexpected Go test identity")
            if action == "run":
                require(run[name] == 0 and passed[name] == 0, "duplicate/reordered Go test run")
                run[name] += 1
            elif action == "pass":
                require(run[name] == 1 and passed[name] == 0, "Go test pass without unique run")
                require(all(passed[child] == 1 for child in expected_tests if child.startswith(name + "/")),
                        "parent passed before required child")
                passed[name] += 1
            else:
                require(action == "output" and run[name] == 1 and passed[name] == 0,
                        "Go output outside running test")
        elif action == "start":
            package_start += 1
            require(package_start == 1 and not run, "duplicate/reordered package start")
        elif action == "pass":
            require(package_start == 1 and set(run) == set(passed) == expected_tests and
                    all(run[name] == passed[name] == 1 for name in expected_tests), "incomplete fixed Go inventory")
            package_pass += 1
        else:
            require(action == "output" and package_start == 1, "invalid package event")
    require(package_start == package_pass == 1 and len(run) == len(expected_tests) and len(passed) == len(expected_tests),
            "missing complete package/fixed-test execution")
    return {"package": PACKAGE, "parents": list(PARENTS), "mutations": list(mutations),
            "run_once": sorted(run), "passed_once": sorted(passed), "package_pass": True, "skipped": 0}


def verify_go_events(raw, process):
    """Require all current four parents and thirteen causal children."""
    return _verify_go_events(raw, process, EXPECTED_TESTS, MUTATIONS)


def verify_reference(generated, canonical, docs):
    require(len(FRONTMATTER) == 119 and docs.startswith(FRONTMATTER), "Docs frontmatter bytes differ")
    require(generated == canonical == docs[len(FRONTMATTER):], "generated/source/Docs reference bytes differ")
    marker = b"## Compiler macros\n"
    require(generated.count(marker) == 1, "missing/duplicate macro section")
    native, macros = generated.split(marker)
    pattern = rb"^### `([^`\r\n]+)`$"
    native_names = re.findall(pattern, native, re.MULTILINE)
    macro_names = re.findall(pattern, macros, re.MULTILINE)
    require(len(native_names) == 505 and macro_names == list(EXPECTED_MACROS) and
            len(set(native_names + macro_names)) == 505 + len(EXPECTED_MACROS),
            "reference heading inventory differs")
    require(b"**Total Actions:** 505  \n" in native and b"**Compiler Macros:** 17\n" in macros,
            "reference count headers differ")
    return {"native_actions": 505, "compiler_macros": len(EXPECTED_MACROS),
            "headings": 505 + len(EXPECTED_MACROS),
            "frontmatter_bytes": 119, "complete_byte_equality": True,
            "reference_sha256": hashlib.sha256(generated).hexdigest()}


TRIGGER_FRONTMATTER = (b"---\ntitle: Trigger Reference\nparent: Language v2.0\nlayout: default\n"
                       b"nav_order: 3\npermalink: /fork-language/triggers\n---\n\n")


def verify_trigger_reference(generated, canonical, docs, capabilities):
    require(docs.startswith(TRIGGER_FRONTMATTER), "Trigger Docs frontmatter bytes differ")
    require(generated == canonical == docs[len(TRIGGER_FRONTMATTER):],
            "generated/source/Docs trigger reference bytes differ")
    catalog = capabilities.get("triggers")
    fingerprint = capabilities.get("triggerFingerprint")
    require(isinstance(catalog, list) and len(catalog) == 28 and
            all(isinstance(row, dict) and isinstance(row.get("family"), str) and
                isinstance(row.get("identifier"), str) for row in catalog),
            "capabilities lack the complete trigger catalog")
    families = [row["family"] for row in catalog]
    identifiers = [row["identifier"] for row in catalog]
    require(families == sorted(set(families)) and len(set(identifiers)) == len(catalog),
            "capabilities trigger identities are duplicated or unordered")
    require(isinstance(fingerprint, str) and re.fullmatch(r"[0-9a-f]{64}", fingerprint),
            "capabilities lack an exact trigger fingerprint")
    observed_fingerprints = re.findall(rb"^\*\*Trigger Fingerprint:\*\* ([0-9a-f]{64})$", generated, re.MULTILINE)
    require(observed_fingerprints == [fingerprint.encode()],
            "trigger reference fingerprint differs from compiler capabilities")
    observed_families = re.findall(rb"^## ([A-Za-z][A-Za-z0-9]*)$", generated, re.MULTILINE)
    observed_identifiers = re.findall(rb"^Native identifier: `([^`\r\n]+)`\.$", generated, re.MULTILINE)
    require(observed_families == [name.encode() for name in families] and
            observed_identifiers == [name.encode() for name in identifiers],
            "trigger reference identity inventory differs")
    return {"trigger_families": len(families), "families": families,
            "fingerprint": fingerprint, "frontmatter_bytes": len(TRIGGER_FRONTMATTER),
            "complete_byte_equality": True, "capabilities_match": True,
            "reference_sha256": hashlib.sha256(generated).hexdigest()}


class PageText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.links = []
        self.resources = []
        self.start_links = []
        self.navigation_links = []
        self.in_navigation = 0
        self.headings = []
        self.heading = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "h2":
            self.heading = {"id": attrs.get("id", ""), "parts": []}
        if tag == "nav":
            self.in_navigation += 1
        if tag == "a" and "href" in attrs:
            self.links.append(attrs["href"])
            if self.in_navigation:
                self.navigation_links.append(attrs["href"])
            if attrs.get("id") == "start-authoring":
                self.start_links.append(attrs["href"])
        if tag in ("img", "script") and attrs.get("src"):
            self.resources.append(attrs["src"])
        if tag == "link" and attrs.get("href"):
            self.resources.append(attrs["href"])

    def handle_endtag(self, tag):
        if tag == "h2" and self.heading is not None:
            self.headings.append((self.heading["id"], "".join(self.heading["parts"]).strip()))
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


def verify_site_original_bytes(site, root, docs_source_state, baseurl="/cherrilang.org"):
    baseurl = baseurl.rstrip("/")
    if not baseurl.startswith("/") or "?" in baseurl or "#" in baseurl or ".." in baseurl:
        raise RuntimeError("Expected a project-site base URL")
    reference = root / "fork-language/actions.md"
    source = reference.read_text(encoding="utf-8")
    permalink = re.search(r"^permalink:\s*(/\S+)\s*$", source, re.MULTILINE)
    fingerprints = re.findall(r"Fingerprint:\*\*\s*`([0-9a-f]{64})`", source, re.IGNORECASE)
    names = re.findall(r"^###\s+`([^`]+)`\s*$", source, re.MULTILINE)
    native_count = re.search(r"\*\*Total Actions:\*\*\s*(\d+)", source)
    if not permalink or not fingerprints or not names or not native_count:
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
    # NEW file-only ingress: the native producer's preserved HEAD/status facts
    # are joined by intake.py; no subprocess result is fabricated or executed.
    require(docs_source_state["head"] == "da6abe06b37a98de7aabf2d4c33c157d7ef32b40"
            and docs_source_state["clean"] is True, "original Docs source facts differ")
    docs_commit = docs_source_state["head"]
    return {
        "formatVersion": 2,
        **entry_points,
        **triggers,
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
