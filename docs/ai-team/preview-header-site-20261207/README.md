# Website input-header wrapping — original qualification

Long Shortcut input lists and unfamiliar labels were clipped in the actual website viewer on narrow screens. This change adopts the already reviewed shared Preview PR39 package. Only the two website import paths change. The copied JavaScript module is byte-identical to the preceding package; the accepted component adds 197 stylesheet bytes. The original 674-entry catalog, compiler pin, examples, eight consumer cases and three descriptor cases are unchanged.

## Exact source and scope

- Published baseline: 0a7b9b475c6dce68e56065b2cf09fdfaaabd97e7.
- Tested website implementation: 5c7cb175ee549664d70654db31bb824dffa27ee0 (clean during candidate execution).
- Shared implementation: 9ba2ef136756ed0978630e9de0bbcc28202aff78; frozen PR39 delivery: 8263c8a1c8fefda431218a6ed88050d85849af79.
- Exact package SHA-256: 0a8bc58b03d536b0d6f58007e5f4b284f0babb1766b0326e43392a841496f843.
- Independent component review: d78fa58435c5aded1965592ff1998e786bbdb85fdbbb3095cff7ca88ec5073ce.
- Catalog: 674 entries from compiler 4939c84014eb165ad7a47847ea970c74a604e0bd, SHA-256 40bae346ab7046010dd13c1974e5950304a2ac6d5245e1d5bb3c2f1d5b28bc14.

## Actual execution and original failures

| Attempt | Actual result | Cases | Process |
| --- | --- | --- | --- |
| baseline01 | Infrastructure failure: original browser cache absent before launch | 0 executed | exit 1, 0.918663804 s |
| browser-restore01 | Exact original Chromium 1255 restored through already pinned Playwright 1.65.2 official installer | no website cases | exit 0, 7.732703528 s |
| baseline02 | Original website header text crossed its visible title bounds | 3 FAIL; clipped ranges 1, 1, 6 | exit 1, 3.200349744 s |
| candidate01 | Same driver and original assertions passed | 3 PASS; clipped ranges 0, 0, 0 | exit 0, 5.334112943 s |

The missing-browser attempt is retained as an infrastructure failure, not a product result. Bounded existing-cache and custody inspection established the original locator and absence. One authorized normal official installer restored only the pinned headless shell and its pinned automatic FFmpeg dependency into an owned cache. The restored shell is 216,255,824 bytes, SHA-256 24eb0a14de64ab0c9c2e283a5512ca817db64af8fd853cdb4d818f19a8e23b9b, matching prior retained custody. Actual incremental cache allocation is 300,068,864 bytes (299,138,940 logical bytes), with 423,783,790 peak observed owned bytes. There was no npm reinstall, dependency version change, system dependency installation, permission change or foreign-cache deletion. The original failed controller and successful successor controller are both retained.

The actual three website cases upload a public seven-action Shortcut through the existing file input and select the existing text-direction control: 390px RTL, 320px LTR, and 320px RTL with explicitly synthetic unknown header strings. The synthetic fixture preserves all seven original actions; its document field is JSON-serialized for upload. Its source-file hash and actual uploaded-byte hash are recorded separately. Unknown Hebrew/Latin strings remain exact, and literal HTML-looking text stays escaped.

Both executed cohorts used the same immutable driver and restored browser binary. Baseline runtime inputs equal the published Git blobs; only unused candidate assets, new tests and board notes were pending in that baseline worktree. The candidate ran on a clean commit. Browser and owned-process receipts preserve original output, timestamps, admissions, source maps, geometry and screenshots. Candidate requests were 27 same-origin GETs with 27 HTTP 200 responses and no console or page errors. Process groups were reaped, and all 163 source files remained unchanged during each attempt.

## Review and acceptance limits

All three candidate full-page screenshots were actually viewed. The input header stays readable within its card, without horizontal document overflow. The visual receipt also records existing truncation of other action titles and parameter-label ellipsis outside this repair's scope. This is qualified input-header adoption, not complete page or native UI acceptance.

The eight original website cases, three accepted descriptor cases and component suites were not rerun. No compiler, package generator, Apple action or native producer was invoked. Required repository CI, independent integration review and actual public publication remain separate. This proof does not close any of the compiler's 56 gates or 179 requirements.

## Original evidence and path resolution

verification.json is the complete evidence index. **Every evidenceFiles key is relative to this exact directory, docs/ai-team/preview-header-site-20261207/.** This includes README.md. There is no mixed worktree-relative base. sourceInputs keys are repository-root relative.

originals/ contains byte-exact copies of all locally retained website attempts, screenshots, process receipts, admissions, source maps and restoration records. controllers/ contains the exact controllers and source-pinned owned-process helper. The browser binary/cache is reproducible infrastructure and is not committed. Its actual original and restored hashes, revision, installer plan, command, complete stdout/stderr and measured allocation remain in the proof.
