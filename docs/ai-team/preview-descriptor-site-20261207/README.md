# Exact App Intent details in the website Preview

The website now adopts the independently accepted Preview package from
[preview-shortcut PR38](https://github.com/davidpovarsky/preview-shortcut/pull/38).
Exact stored app descriptors use the card's native **Action details** disclosure.
Unknown or changed descriptors remain visible, and the original **Details**
panel still exposes every stored parameter.

## Source and artifact identity

The tested website source is 764298a59c5260007b052ee5b1bb0781683d1aa8,
based on main 56942d63681d508de5ccba121f58c51a239c81c9.
The shared implementation is ac789b82b4167f8d47f2310adee212f578d5f4ad,
delivered by afe9b289bbc0f958636cdcfdf05deeccccdbbfb0.
The original package SHA-256 is
1038cf900246b9874dbded59830a7218bcb89ef0d2cdc280fe8d6df4c65686a1.
Its module, stylesheet and license were copied byte-for-byte into a new immutable
asset directory. The unchanged 674-entry catalog remains at its original asset
path and retains compiler source 4939c84014eb165ad7a47847ea970c74a604e0bd.

Only the viewer's module and stylesheet URLs select the new runtime. The existing
file-loader flow, catalog verification, sample, compiler pins, workflows and
original eight-case website driver remain unchanged. No package or compiler
rebuild was needed.

## Actual browser qualification

The unchanged new driver first ran its disclosure case against the original
runtime. It failed with **0 actual disclosures versus 7 expected**. New tests,
fixture and documentation had already been prepared, but the active module and
stylesheet URLs still selected the original runtime. That original failure is
preserved in [browser-baseline.original.json](browser-baseline.original.json).

After adopting the exact package, three new cases passed once on the clean tested
source in Chromium 159.0.8154.6:

1. The actual local-file chooser loads the original seven-action fixture. At
   390px width and RTL, touch opens a card's native disclosure and Enter closes
   it. The original Details explorer exposes the complete stored descriptor.
   Clear and reload restore seven closed disclosures.
2. Unknown and changed descriptors stay visible after the actual JSON file
   chooser loads them. Escaped markup remains text, Hebrew and zero are
   preserved, and the document does not overflow horizontally.
3. An altered catalog fails the existing hash check. The actual viewer warns the
   user and still renders all seven original action cards with their stored app
   fields visible.

[The original candidate result](browser-candidate.original.json) contains all
three cases, 27 same-origin GET requests, no page or console errors, and unchanged
before/after input hashes. The measured browser process completed in 5.060 seconds
without timing out. [The verification record](verification.json) binds all
originals and their SHA-256 values.

The first browser admission was refused before dispatch because free space was
below the retained 64 MiB budget plus 1 GiB reserve. The root agent recovered
closed, regenerable cache storage. Both actual runs passed the same admission
guard. The [original refusal](capacity-admission-refusal.original.json) is retained.

## Original screenshots

Both screenshots were inspected after the original run. They show the actual
website viewer, local-file controls and mobile RTL cards.

![Exact descriptors use Action details](site-descriptors-mobile-rtl.png)

![Unknown descriptors remain visible](site-unknown-descriptors-mobile-rtl.png)

## Acceptance boundaries

The original eight-case driver and its prior evidence remain unchanged; those
cases were not rerun or relabelled as results for this new source. The three
new website cases qualify this adoption. Shared package component evidence
and its independent review remain separate records.

This proof-only delivery does not rebuild Jekyll, publish the candidate, run
Apple actions or establish native Inspector acceptance. Independent integration
review and actual website publication remain root-owned.
