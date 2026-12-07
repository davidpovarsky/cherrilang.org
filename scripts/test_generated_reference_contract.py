#!/usr/bin/env python3
"""Exercise the exact reference contract with a real canonical reference.

CHERRI_REFERENCE_FIXTURE selects an existing compiler-produced/reference file
during a staged update. The default is the repository's committed reference.
CHERRI_ACTION_CATALOG_FIXTURE and CHERRI_CAPABILITIES_FIXTURE must point to
the original stdout captured from the same pinned compiler by the generator
gate. Expected native identities are never derived from the document under test.
These are in-memory reference controls, not a generated or published site.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import unittest

sys.dont_write_bytecode = True
import verify_generated_reference as verifier

ROOT = Path(__file__).resolve().parents[1]
MACROS = (
    "cache", "debugAssert", "debugClearLogs", "debugExport", "debugExportTrace",
    "debugFinish", "debugLog", "debugLogPrevious", "debugShowLogs",
    "debugStartTimer", "debugStopTimer", "debugTrace", "debugTraceEvent",
    "measure", "paginate", "paginateSelect", "require",
)


class GeneratedReferenceContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = Path(os.environ.get("CHERRI_REFERENCE_FIXTURE",
                                       ROOT / "fork-language/actions.md"))
        cls.before = cls.path.read_bytes()
        cls.reference = cls.before
        if cls.reference.startswith(verifier.FRONTMATTER):
            cls.reference = cls.reference[len(verifier.FRONTMATTER):]
        cls.native, cls.macros = cls.reference.split(b"## Compiler macros\n")
        cls.cli_files = {}
        for variable, attribute in (
                ("CHERRI_ACTION_CATALOG_FIXTURE", "catalog"),
                ("CHERRI_CAPABILITIES_FIXTURE", "capabilities")):
            value = os.environ.get(variable)
            if not value:
                raise RuntimeError(variable + " must name original pinned-compiler CLI stdout")
            path = Path(value)
            raw = path.read_bytes()
            cls.cli_files[path] = raw
            setattr(cls, attribute, verifier.strict_json(raw))
        cls.count = cls.catalog["count"]
        names = re.findall(rb"^### " + bytes([96]) + rb"([^" + bytes([96]) +
                           rb"\r\n]+)" + bytes([96]) + rb"$",
                           cls.macros, re.MULTILINE)
        if names != [name.encode() for name in MACROS]:
            raise RuntimeError("actual fixture does not have the selected canonical17 macro inventory")

    @classmethod
    def tearDownClass(cls):
        if cls.path.read_bytes() != cls.before:
            raise RuntimeError("reference controls changed the actual fixture")
        for path, before in cls.cli_files.items():
            if path.read_bytes() != before:
                raise RuntimeError("reference controls changed original CLI stdout")

    def consistent(self, data):
        return verifier.verify_reference(data, data, verifier.FRONTMATTER + data,
                                         self.catalog, self.capabilities)

    def rejected(self, data, diagnostic):
        self.assertNotEqual(data, self.reference, "fault did not change reference")
        with self.assertRaisesRegex(RuntimeError, re.escape(diagnostic)):
            self.consistent(data)

    def test_actual_reference_is_accepted(self):
        result = self.consistent(self.reference)
        self.assertEqual(result["native_actions"], self.count)
        self.assertEqual(result["compiler_macros"], 17)
        self.assertEqual(result["headings"], self.count + len(MACROS))
        self.assertTrue(result["native_identity_match"])
        self.assertTrue(result["catalog_cli_match"])
        self.assertEqual(result["schema_fingerprint"], self.capabilities["schemaFingerprint"])
        self.assertEqual(result["reference_sha256"],
                         hashlib.sha256(self.reference).hexdigest())
        self.assertTrue(result["complete_byte_equality"])

    def test_exact_macro_identities_and_order(self):
        tick = bytes([96])
        heading = lambda name: b"### " + tick + name + tick + b"\n"
        chunks = re.split(rb"(?=^### )", self.macros, flags=re.MULTILINE)
        self.assertEqual(len(chunks), 18)
        changed = (
            ("foreign", self.macros.replace(heading(b"cache"), heading(b"foreignMacro"), 1)),
            ("duplicate", self.macros.replace(heading(b"cache"), heading(b"require"), 1)),
            ("missing", b"".join([chunks[0]] + chunks[2:])),
            ("reordered", b"".join(chunks[:1] + [chunks[2], chunks[1]] + chunks[3:])),
            ("selector_missing", b"".join(chunk for chunk in chunks
                                          if not chunk.startswith(heading(b"paginateSelect")))),
            ("selector_foreign", self.macros.replace(heading(b"paginateSelect"),
                                                     heading(b"foreignSelector"), 1)),
        )
        for name, tail in changed:
            with self.subTest(name=name):
                self.rejected(self.native + b"## Compiler macros\n" + tail,
                              "reference heading inventory differs")

    def test_native_inventory_stays_exact(self):
        chunks = re.split(rb"(?=^### )", self.native, flags=re.MULTILINE)
        self.assertEqual(len(chunks), self.count + 1)
        for name, native in (
                ("missing", b"".join(chunks[:1] + chunks[2:])),
                ("duplicate", self.native + chunks[1])):
            with self.subTest(name=name):
                self.rejected(native + b"## Compiler macros\n" + self.macros,
                              "reference heading inventory differs")

    def test_section_and_count_metadata(self):
        for name, changed, diagnostic in (
            ("duplicate_section", self.reference + b"\n## Compiler macros\n",
             "missing/duplicate macro section"),
            ("old_macro_count", self.reference.replace(b"**Compiler Macros:** 17\n",
                                                       b"**Compiler Macros:** 16\n", 1),
             "reference count headers differ"),
            ("historical_macro_count", self.reference.replace(b"**Compiler Macros:** 17\n",
                                                              b"**Compiler Macros:** 15\n", 1),
             "reference count headers differ"),
            ("wrong_native_count", self.reference.replace(
                ("**Total Actions:** %d  \n" % self.count).encode(),
                ("**Total Actions:** %d  \n" % (self.count - 1)).encode(), 1),
             "reference count headers differ"),
        ):
            with self.subTest(name=name):
                self.rejected(changed, diagnostic)

    def test_complete_three_way_bytes_are_required(self):
        for name, canonical, docs in (
            ("compiler_source", self.reference + b"\nchanged\n",
             verifier.FRONTMATTER + self.reference),
            ("docs_source", self.reference,
             verifier.FRONTMATTER + self.reference + b"\nchanged\n"),
        ):
            with self.subTest(name=name):
                with self.assertRaisesRegex(RuntimeError,
                                            "generated/source/Docs reference bytes differ"):
                    verifier.verify_reference(self.reference, canonical, docs,
                                              self.catalog, self.capabilities)

    def test_original_frontmatter_is_required(self):
        changed = verifier.FRONTMATTER.replace(b"Actions Reference", b"Changed Reference")
        with self.assertRaisesRegex(RuntimeError, "Docs frontmatter bytes differ"):
            verifier.verify_reference(self.reference, self.reference, changed + self.reference,
                                      self.catalog, self.capabilities)


    def test_same_count_native_name_substitution_is_rejected(self):
        heading = re.search(rb"^### `([^`\r\n]+)`$", self.native, re.MULTILINE).group(0)
        self.rejected(self.reference.replace(heading, b"### `syntheticForeignHeading`", 1),
                      "reference heading inventory differs")

    def test_native_identifiers_match_original_cli(self):
        identifier = re.search(rb"^\*\*Apple Identifier:\*\* `([^`\r\n]+)`  $",
                               self.native, re.MULTILINE)
        other = next(row["shortcutIdentifier"].encode() for row in self.catalog["actions"]
                     if row["shortcutIdentifier"].encode() != identifier.group(1))
        original = identifier.group(0)
        for name, replacement in (
                ("changed", original.replace(identifier.group(1), other)),
                ("missing", b""),
                ("duplicate", original + b"\n" + original)):
            with self.subTest(name=name):
                self.rejected(self.reference.replace(original, replacement, 1),
                              "reference native identifiers differ")

    def rejected_catalog(self, catalog, capabilities, diagnostic):
        with self.assertRaisesRegex(RuntimeError, re.escape(diagnostic)):
            verifier.verify_reference(self.reference, self.reference,
                                      verifier.FRONTMATTER + self.reference, catalog, capabilities)

    def test_cli_catalog_requires_success_and_typed_count(self):
        for name, value in (("not_object", []), ("no_payload", None),
                            ("failed", dict(self.catalog, ok=False)),
                            ("wrong_version", dict(self.catalog, version="1"))):
            with self.subTest(name=name):
                self.rejected_catalog(value, self.capabilities, "invalid compiler action catalog")
        for value in (None, True, float(self.count), -1, 0, self.count - 1, self.count + 1):
            with self.subTest(count=value):
                self.rejected_catalog(dict(self.catalog, count=value), self.capabilities,
                                      "invalid compiler action catalog count")
        for rows in (None, {}, [], self.catalog["actions"][:-1]):
            with self.subTest(rows=type(rows).__name__):
                self.rejected_catalog(dict(self.catalog, actions=rows), self.capabilities,
                                      "invalid compiler action catalog count")

    def test_cli_catalog_requires_complete_unique_identities(self):
        for field in ("name", "shortcutIdentifier"):
            for value in (None, True, 5, "", "bad\nfield", "bad`field"):
                with self.subTest(field=field, value=value):
                    changed = copy.deepcopy(self.catalog)
                    changed["actions"][0][field] = value
                    self.rejected_catalog(changed, self.capabilities,
                                          "invalid compiler action catalog identity")
        changed = copy.deepcopy(self.catalog)
        changed["actions"][0] = None
        self.rejected_catalog(changed, self.capabilities, "invalid compiler action catalog identity")
        changed = copy.deepcopy(self.catalog)
        changed["actions"][0] = copy.deepcopy(changed["actions"][1])
        self.rejected_catalog(changed, self.capabilities, "duplicate compiler action catalog identity")

    def test_catalog_and_capability_counts_must_agree(self):
        for capabilities in (None, [], {}, dict(self.capabilities, actionCount=True),
                             dict(self.capabilities, actionCount=float(self.count)),
                             dict(self.capabilities, actionCount=self.count + 1)):
            with self.subTest(capabilities=capabilities):
                self.rejected_catalog(self.catalog, capabilities,
                                      "compiler catalog/capabilities count differs")

    def test_schema_fingerprint_is_bound_to_original_cli(self):
        original = self.capabilities["schemaFingerprint"]
        for value in (None, True, 0, "", "f" * 63, original.upper()):
            with self.subTest(value=value):
                self.rejected_catalog(self.catalog, dict(self.capabilities, schemaFingerprint=value),
                                      "capabilities lack an exact action schema fingerprint")
        self.rejected_catalog(self.catalog, dict(self.capabilities, schemaFingerprint="0" * 64),
                              "reference schema fingerprint differs from compiler capabilities")
        line = b"**Schema Fingerprint:** `" + original.encode() + b"`  "
        for name, replacement in (("removed", b""), ("duplicate", line + b"\n" + line)):
            with self.subTest(name=name):
                self.rejected(self.reference.replace(line, replacement, 1),
                              "reference schema fingerprint differs from compiler capabilities")

    def test_duplicate_count_headers_are_rejected(self):
        for line in (("**Total Actions:** %d  " % self.count).encode(),
                     b"**Compiler Macros:** 17"):
            with self.subTest(line=line):
                self.rejected(self.reference.replace(line, line + b"\n" + line, 1),
                              "reference count headers differ")

    def test_duplicate_keys_in_original_cli_are_rejected(self):
        for raw in (b'{"ok":true,"ok":false}', b'{"count":1,"co\\u0075nt":2}',
                    b'{"actions":[{"name":"one","name":"two"}]}'):
            with self.subTest(raw=raw):
                with self.assertRaisesRegex(RuntimeError, "duplicate JSON key"):
                    verifier.strict_json(raw)



class GeneratedTriggerReferenceContractTests(unittest.TestCase):
    """Causal validator controls over the actual generated body, not runtime evidence."""
    @classmethod
    def setUpClass(cls):
        cls.path = ROOT / "fork-language/triggers.md"
        cls.before = cls.path.read_bytes()
        cls.reference = cls.before[len(verifier.TRIGGER_FRONTMATTER):]
        cls.families = re.findall(rb"^## ([A-Za-z][A-Za-z0-9]*)$", cls.reference, re.MULTILINE)
        identifiers = re.findall(rb"^Native identifier: `([^`\r\n]+)`\.$", cls.reference, re.MULTILINE)
        fingerprint = re.findall(rb"^\*\*Trigger Fingerprint:\*\* ([0-9a-f]{64})$", cls.reference, re.MULTILINE)
        if len(cls.families) != 28 or len(identifiers) != 28 or len(fingerprint) != 1:
            raise RuntimeError("trigger control fixture lacks the actual complete generated reference")
        # This is an explicitly modeled capabilities input for pure validator
        # controls. Production main always obtains capabilities from the pinned CLI.
        cls.capabilities = {"triggerFingerprint": fingerprint[0].decode(),
                            "triggers": [{"family": family.decode(), "identifier": identifier.decode()}
                                         for family, identifier in zip(cls.families, identifiers)]}

    @classmethod
    def tearDownClass(cls):
        if cls.path.read_bytes() != cls.before:
            raise RuntimeError("trigger controls changed the actual reference")

    def consistent(self, body, capabilities=None):
        return verifier.verify_trigger_reference(body, body, verifier.TRIGGER_FRONTMATTER + body,
                                                  capabilities or self.capabilities)

    def test_complete_trigger_reference_matches_selected_catalog(self):
        result = self.consistent(self.reference)
        self.assertEqual(result["trigger_families"], 28)
        self.assertTrue(result["complete_byte_equality"])
        self.assertTrue(result["capabilities_match"])

    def test_trigger_identities_and_order_cannot_drift(self):
        chunks = re.split(rb"(?=^## )", self.reference, flags=re.MULTILINE)
        for name, body in (
            ("missing", b"".join(chunks[:1] + chunks[2:])),
            ("duplicate", self.reference + chunks[1]),
            ("reordered", b"".join(chunks[:1] + [chunks[2], chunks[1]] + chunks[3:])),
            ("native_identifier", self.reference.replace(b"`WFNotificationTrigger`", b"`WFUnknownTrigger`", 1)),
        ):
            with self.subTest(name=name), self.assertRaisesRegex(RuntimeError, "identity inventory differs"):
                self.consistent(body)

    def test_trigger_fingerprint_cannot_be_dropped_duplicated_or_changed(self):
        fingerprint = self.capabilities["triggerFingerprint"].encode()
        line = b"**Trigger Fingerprint:** " + fingerprint + b"\n"
        for name, body in (
            ("missing", self.reference.replace(line, b"", 1)),
            ("duplicate", self.reference + line),
            ("changed", self.reference.replace(fingerprint, b"0" * 64, 1)),
        ):
            with self.subTest(name=name), self.assertRaisesRegex(RuntimeError, "fingerprint differs"):
                self.consistent(body)

    def test_trigger_bytes_and_frontmatter_remain_exact(self):
        for name, canonical, docs in (
            ("canonical", self.reference + b"changed", self.before),
            ("docs", self.reference, self.before + b"changed"),
        ):
            with self.subTest(name=name), self.assertRaisesRegex(RuntimeError, "trigger reference bytes differ"):
                verifier.verify_trigger_reference(self.reference, canonical, docs, self.capabilities)
        with self.assertRaisesRegex(RuntimeError, "frontmatter bytes differ"):
            verifier.verify_trigger_reference(self.reference, self.reference,
                                               self.before.replace(b"nav_order: 3", b"nav_order: 4", 1),
                                               self.capabilities)

    def test_trigger_capabilities_are_complete_and_bound(self):
        for name, caps in (
            ("missing", {"triggers": self.capabilities["triggers"][:-1],
                         "triggerFingerprint": self.capabilities["triggerFingerprint"]}),
            ("duplicated", {"triggers": self.capabilities["triggers"][:-1] + self.capabilities["triggers"][:1],
                            "triggerFingerprint": self.capabilities["triggerFingerprint"]}),
            ("wrong_fingerprint", dict(self.capabilities, triggerFingerprint="0" * 64)),
        ):
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                self.consistent(self.reference, caps)


class GeneratedGoInventoryTests(unittest.TestCase):
    """Exercise sealed historical S708 streams independently of active compiler pins."""
    PACKAGE = "github.com/electrikmilk/cherri/tools/language-docs"
    PARENT = "TestP15D01CheckGateProducesAndRejectsFaults"
    SCOPED = ("scoped_dialect", "scoped_void_result")
    ORIGINAL_CHILDREN = (
        "optional_primary", "typed_default", "callable_identity", "wire_key",
        "return_type", "macro_identity", "missing_category", "extra_section",
    )

    HISTORICAL_MUTATIONS = (
        "optional_primary", "typed_default", "callable_identity", "wire_key",
        "return_type", "macro_identity", "scoped_dialect", "scoped_void_result",
        "missing_category", "extra_section",
    )

    @classmethod
    def verify_historical(cls, raw, process):
        # The immutable S708 fixture retains its original fourteen identities.
        # This pure inventory check never grants current compiler acceptance.
        expected = frozenset(verifier.PARENTS + tuple(
            cls.PARENT + "/" + name for name in cls.HISTORICAL_MUTATIONS))
        return verifier._verify_go_events(raw, process, expected, cls.HISTORICAL_MUTATIONS)

    @classmethod
    def setUpClass(cls):
        fixture = ROOT / "scripts/fixtures"
        cls.raw_path = fixture / "generated-reference-s708-go-controls.jsonl"
        cls.process_path = fixture / "generated-reference-s708-go-process.json"
        cls.raw = cls.raw_path.read_bytes()
        cls.process_raw = cls.process_path.read_bytes()
        if hashlib.sha256(cls.raw).hexdigest() != "96bd2bac51ece5f7d18793038e23bb1da12500894315339f5b98307e885b82ae":
            raise RuntimeError("original S708 Go stream changed")
        if hashlib.sha256(cls.process_raw).hexdigest() != "34be61664c09971b43229c64c1ca7a70ebf01ee19a070bc87b6b014d4147fe59":
            raise RuntimeError("original S708 process receipt changed")
        cls.process = json.loads(cls.process_raw)
        cls.events = [json.loads(line) for line in cls.raw.splitlines()]

    @classmethod
    def tearDownClass(cls):
        if cls.raw_path.read_bytes() != cls.raw or cls.process_path.read_bytes() != cls.process_raw:
            raise RuntimeError("inventory controls changed original fixture bytes")

    def encode(self, events):
        return b"".join(json.dumps(event, separators=(",", ":")).encode() + b"\n"
                        for event in events)

    def child(self, name):
        return self.PARENT + "/" + name

    def test_actual_fourteen_source_bound_identities(self):
        # Bind this historical fixture to its original process receipt. Fresh
        # compiler/source identity is enforced by verifier.main in the CI step.
        self.assertEqual(self.process["stdout"]["sha256"],
                         hashlib.sha256(self.raw).hexdigest())
        result = self.verify_historical(self.raw, self.process)
        original = {
            "TestGeneratedReferenceIncludesSeparateMacroContracts",
            "TestP15D01PrimaryParameterContract",
            "TestP15D01AllGeneratedSignaturesAndCategories",
            self.PARENT,
        } | {self.child(name) for name in self.ORIGINAL_CHILDREN}
        self.assertEqual(len(original), 12)
        expected = original | {self.child(name) for name in self.SCOPED}
        self.assertEqual(set(result["run_once"]), expected)
        self.assertEqual(set(result["passed_once"]), expected)
        self.assertEqual(len(expected), 14)
        self.assertTrue(result["package_pass"])
        self.assertEqual(result["skipped"], 0)

    def test_missing_scoped_child_rejected(self):
        for name in self.SCOPED:
            with self.subTest(name=name):
                events = [event for event in self.events if event.get("Test") != self.child(name)]
                with self.assertRaisesRegex(RuntimeError, "parent passed before required child"):
                    self.verify_historical(self.encode(events), self.process)

    def test_foreign_scoped_child_rejected(self):
        for name in self.SCOPED:
            with self.subTest(name=name):
                events = [dict(event, Test=self.child("foreign_" + name))
                          if event.get("Test") == self.child(name) else dict(event)
                          for event in self.events]
                with self.assertRaisesRegex(RuntimeError, "unexpected Go test identity"):
                    self.verify_historical(self.encode(events), self.process)

    def test_duplicate_scoped_run_rejected(self):
        for name in self.SCOPED:
            with self.subTest(name=name):
                events = [dict(event) for event in self.events]
                index = next(index for index, event in enumerate(events)
                             if event.get("Test") == self.child(name) and event["Action"] == "run")
                events.insert(index + 1, dict(events[index]))
                with self.assertRaisesRegex(RuntimeError, "duplicate/reordered Go test run"):
                    self.verify_historical(self.encode(events), self.process)

    def test_parent_cannot_pass_before_scoped_child(self):
        for name in self.SCOPED:
            with self.subTest(name=name):
                events = [dict(event) for event in self.events]
                terminal = next(index for index, event in enumerate(events)
                                if event.get("Test") == self.PARENT and event["Action"] == "pass")
                parent_event = events.pop(terminal)
                child_terminal = next(index for index, event in enumerate(events)
                                      if event.get("Test") == self.child(name) and event["Action"] == "pass")
                events.insert(child_terminal, parent_event)
                with self.assertRaisesRegex(RuntimeError, "parent passed before required child"):
                    self.verify_historical(self.encode(events), self.process)


class CurrentGeneratedGoInventoryTests(unittest.TestCase):
    """Synthetic current streams extend, but never relabel, original S708 data."""
    PACKAGE = "github.com/electrikmilk/cherri/tools/language-docs"
    PARENT = "TestP15D01CheckGateProducesAndRejectsFaults"
    PARENTS = (
        "TestGeneratedReferenceIncludesSeparateMacroContracts",
        "TestP15D01PrimaryParameterContract",
        "TestP15D01AllGeneratedSignaturesAndCategories",
        PARENT,
    )
    MUTATIONS = (
        "optional_primary", "typed_default", "callable_identity", "wire_key",
        "return_type", "macro_identity", "scoped_dialect", "scoped_void_result",
        "block_header", "block_input_type", "block_optionality",
        "selector_cardinality", "selector_dialect",
        "missing_category", "extra_section",
    )
    ADDED = ("block_header", "block_input_type", "block_optionality",
             "selector_cardinality", "selector_dialect")

    @classmethod
    def setUpClass(cls):
        fixture = ROOT / "scripts/fixtures"
        cls.raw_path = fixture / "generated-reference-s708-go-controls.jsonl"
        cls.process_path = fixture / "generated-reference-s708-go-process.json"
        cls.original_raw = cls.raw_path.read_bytes()
        cls.original_process = cls.process_path.read_bytes()
        if hashlib.sha256(cls.original_raw).hexdigest() != "96bd2bac51ece5f7d18793038e23bb1da12500894315339f5b98307e885b82ae":
            raise RuntimeError("original S708 Go stream changed")
        if hashlib.sha256(cls.original_process).hexdigest() != "34be61664c09971b43229c64c1ca7a70ebf01ee19a070bc87b6b014d4147fe59":
            raise RuntimeError("original S708 process receipt changed")
        cls.process = json.loads(cls.original_process)
        original = [json.loads(line) for line in cls.original_raw.splitlines()]
        terminals = [index for index, event in enumerate(original)
                     if event.get("Test") == cls.PARENT and event["Action"] == "pass"]
        if len(terminals) != 1:
            raise RuntimeError("historical parent terminal is not unique")
        index = terminals[0]
        # These ten records are synthetic validator inputs, not observed Go
        # execution. Keep their separate bytes and the historical originals.
        added = []
        for name in cls.ADDED:
            event = {"Time": original[index]["Time"], "Package": cls.PACKAGE,
                     "Test": cls.PARENT + "/" + name}
            added.extend((dict(event, Action="run"),
                          dict(event, Action="pass", Elapsed=0.0)))
        cls.events = original[:index] + added + original[index:]
        cls.raw = cls.encode(cls.events)
        if cls.raw == cls.original_raw:
            raise RuntimeError("synthetic current control did not change input")

    @classmethod
    def tearDownClass(cls):
        if (cls.raw_path.read_bytes() != cls.original_raw or
                cls.process_path.read_bytes() != cls.original_process):
            raise RuntimeError("current controls changed historical originals")

    @staticmethod
    def encode(events):
        return b"".join(json.dumps(event, separators=(",", ":")).encode() + b"\n"
                        for event in events)

    def child(self, name):
        return self.PARENT + "/" + name

    def test_current_exact_seventeen_identities(self):
        # Preserve the original test identity while extending its exact set to
        # the two existing selector children in the current compiler parent.
        self.assertEqual(verifier.PARENTS, self.PARENTS)
        self.assertEqual(verifier.MUTATIONS, self.MUTATIONS)
        expected = frozenset(self.PARENTS + tuple(self.child(name) for name in self.MUTATIONS))
        self.assertEqual(len(expected), 19)
        self.assertEqual(verifier.EXPECTED_TESTS, expected)
        result = verifier.verify_go_events(self.raw, self.process)
        self.assertEqual(set(result["run_once"]), expected)
        self.assertEqual(set(result["passed_once"]), expected)
        self.assertEqual(result["mutations"], list(self.MUTATIONS))
        self.assertTrue(result["package_pass"])
        self.assertEqual(result["skipped"], 0)

    def test_historical_fourteen_cannot_satisfy_current_inventory(self):
        with self.assertRaisesRegex(RuntimeError, "parent passed before required child"):
            verifier.verify_go_events(self.original_raw, self.process)

    def test_new_block_children_are_exact_and_ordered(self):
        for name in self.ADDED:
            child = self.child(name)
            for fault in ("missing", "foreign", "duplicate_run", "missing_run", "early_parent"):
                with self.subTest(name=name, fault=fault):
                    events = [dict(event) for event in self.events]
                    if fault == "missing":
                        events = [event for event in events if event.get("Test") != child]
                        error = "parent passed before required child"
                    elif fault == "foreign":
                        events = [dict(event, Test=self.child("foreign_" + name))
                                  if event.get("Test") == child else event for event in events]
                        error = "unexpected Go test identity"
                    elif fault == "duplicate_run":
                        index = next(index for index, event in enumerate(events)
                                     if event.get("Test") == child and event["Action"] == "run")
                        events.insert(index + 1, dict(events[index]))
                        error = "duplicate/reordered Go test run"
                    elif fault == "missing_run":
                        events = [event for event in events
                                  if not (event.get("Test") == child and event["Action"] == "run")]
                        error = "Go test pass without unique run"
                    else:
                        parent = next(index for index, event in enumerate(events)
                                      if event.get("Test") == self.PARENT and event["Action"] == "pass")
                        terminal = events.pop(parent)
                        child_terminal = next(index for index, event in enumerate(events)
                                              if event.get("Test") == child and event["Action"] == "pass")
                        events.insert(child_terminal, terminal)
                        error = "parent passed before required child"
                    raw = self.encode(events)
                    self.assertNotEqual(raw, self.raw, "fault did not change synthetic stream")
                    with self.assertRaisesRegex(RuntimeError, error):
                        verifier.verify_go_events(raw, self.process)

    def test_new_block_child_failure_and_skip_rejected(self):
        for name in self.ADDED:
            for action in ("fail", "skip"):
                with self.subTest(name=name, action=action):
                    events = [dict(event, Action=action)
                              if event.get("Test") == self.child(name) and event["Action"] == "pass"
                              else dict(event) for event in self.events]
                    raw = self.encode(events)
                    self.assertNotEqual(raw, self.raw, "fault did not change synthetic stream")
                    with self.assertRaisesRegex(RuntimeError, "failed/skipped/unknown Go event"):
                        verifier.verify_go_events(raw, self.process)


if __name__ == "__main__":
    unittest.main(verbosity=2)
