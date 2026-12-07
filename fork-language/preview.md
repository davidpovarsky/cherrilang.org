---
title: Shortcut Preview
parent: Language v2.0
layout: default
nav_order: 5
permalink: /fork-language/preview
---

# Shortcut Preview

Open a compiled shortcut to explore its actions, nested groups, parameters and
variable references. Use **Details** to search the action outline and inspect
parameters, or **Variables** to follow references back to their source action.

Use **Action details** on a card to inspect its stored app information. Unknown
or changed app information stays visible in the card. The **Details** panel
always provides the complete stored parameters.

The example below includes a Repeat group, an If/Otherwise group and Hebrew
text. Its source and unsigned shortcut are available inside the preview.

<iframe
  src="{{ '/assets/shortcut-preview/index.html' | relative_url }}"
  title="Interactive Shortcut Preview with local file selection"
  style="display:block;width:100%;height:850px;border:1px solid #d7d7dc;border-radius:8px;"
  loading="lazy"></iframe>

[Open Preview in its own tab]({{ '/assets/shortcut-preview/index.html' | relative_url }})

Files you select stay in your browser. Preview reads unsigned Shortcut, XML
plist, binary plist and JSON files; it does not execute actions or send files
to a compiler. To preview your own Cherri script, first compile it locally:

```text
cherri compile example.cherri --mode=v2 --skip-sign --output example.shortcut
```

Then choose `example.shortcut` with **Open a local shortcut**. Use
**Text direction** to inspect right-to-left content.
Long input lists and unfamiliar labels wrap to fit narrow screens.
