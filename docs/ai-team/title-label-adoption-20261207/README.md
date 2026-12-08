# Website adoption of readable action titles and parameter labels

## Result and scope

This candidate adopts the independently accepted shared Preview CSS in the actual documentation website. It changes the stylesheet and JavaScript package import paths to the frozen `a5c9adf8` package, retains the renderer JavaScript and license byte for byte, and leaves the canonical 717-action catalog, compiler sample, and original website fixtures unchanged.

The shared component is delivered by Preview PR40 at `6bf4919db61cdd0c6001483c159e5554bf24328b`; the runtime package is from `a5c9adf83eab7cee05166ac80f4a9108a5a76241`. Root independently accepted the component source and actual browser evidence in receipt `49238b56a4d412e5e9e981f23ec5ac55cb49ab1c4607e6218929c063646ada16`. Its only package change is 93 bytes of CSS; 101 of 102 tar members, including all JavaScript, remain exact.

Root reviewed the complete website driver and bounded controller before execution in receipt `8e3f58fb509f42ec4e39450f14c8c9c75afd6d7f06ac5ace7eba2780d5b4b20f`.

## Actual website browser evidence

The same frozen driver ran once against the accepted website source and once against this candidate, using the existing pinned Chromium installation. It uploaded original Shortcut files through the real file input and selected the native text-direction control.

| New case | Baseline | Candidate | Scope |
| --- | --- | --- | --- |
| Shortcuts, 320 px, LTR | FAIL | PASS | Seven titles, 15 visible parameter labels, seven original details summaries |
| Shortcuts, 320 px, RTL | FAIL | PASS | The same original cards and exact texts in RTL |
| Voice Memos, 390 px, RTL | PASS | PASS | Four native action titles and labels, original token values, four details summaries |

The baseline failures were actual clipping of the `name` label and `Add Shortcut to Home Screen` title. The Voice case already passed on the baseline; it is a preservation control. The baseline process exited 1, and that failure remains intact. The candidate process exited 0 with all three cases passing. The browser reported no page errors, console errors, or failed HTTP responses.

All 18 original `Action details` summaries passed the added source-reviewed visibility and geometry controls in both runs. The driver requires one direct native summary per card, exact text, a closed disclosure marker, visible ancestors, nonempty text rectangles, and bounds inside the original card. The 47 added lines preserve every byte of the preceding proposed driver after their removal.

The original 17 website cases and 56 component test files were not rerun. This evidence does not grant additional compiler, native app, Apple action execution, 56-gate, 179-requirement, release, or public deployment acceptance.

## Original image review and contradictory media rendering

All three candidate PNGs were viewed. Titles and labels are readable, including wrapped long titles and labels. The initial MCP-rendered 320 px RTL image appeared to omit summary rows, while the LTR image showed them. That observation is retained without altering any image or rerunning the browser.

A read-only PNG decoder then checked the original CRCs, scanline filters, and geometry-bound summary regions. All seven candidate RTL regions are byte-identical to their visibly readable LTR counterparts and contain both marker and text ink, with 297 dark pixels per region. All 25 inspected regions across baseline RTL, candidate LTR/RTL, and Voice contain marker and text ink. Four baseline regions match the candidate exactly; three differ, and no blanket baseline/candidate pixel equality is asserted. The actual PNG bytes and actual browser summary controls contradict the initial media-render impression. No missing-summary product defect is established.

## Bounds, source preservation, and custody

The original limits were 60 seconds per browser process, 90 seconds for the owned wrapper, CPUs 0–1, 1 GiB RSS, 64 MiB of evidence, and a 1 GiB disk floor. Baseline elapsed time was 4.358 seconds with 161,431,552 bytes peak RSS; candidate elapsed time was 3.776 seconds with 160,710,656 bytes peak RSS. Both process groups were reaped and absent afterward.

Both complete source snapshots (344 baseline files and 349 candidate input files) and all nine external input pins remained exact before and after each run. The candidate is based on the published website commit `8146b77c68a880cdb0337c407e8bc46eb853d4e0`, whose source tree equals the accepted D19a9 tree. All 342 other original tracked files are unchanged; only the two package imports change, with four new vendored files and the new driver added.

`verification.json` defines each locator explicitly: `sourceFiles` are relative to the website repository; `evidenceFiles` are relative to this directory; `originalCopies` maps absolute producer paths to byte-exact retained copies. Original streams, failed baseline results, PNGs, source and admission snapshots, plans, the source-reviewed controller, source-review records, provider structured responses, and pixel diagnostics are retained.

Source preparation and vendor provenance records retain their original pending-state text as historical records. This receipt records the later actual browser result separately. At proof sealing, root's final website intake, CI, merge, Pages deployment, and actual public-byte verification remain pending.
