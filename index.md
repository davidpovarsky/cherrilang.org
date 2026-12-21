---
title: Cherri Fork V2
nav_exclude: true
search_exclude: false
layout: home
nav_order: 1
---

## Your first program

Save this example as a `.cherri` file:

```cherri
let name = "Cherri"
show(f"Hello from {name}!")
```

The default compiler language is V2. The examples on this site are checked
against an immutable compiler revision before publication.

## Read the current documentation

- [Language guide]({{ '/fork-language/guide' | relative_url }}) — bindings, strings, types, functions, control flow, and diagnostics.
- [Action reference]({{ '/fork-language/actions' | relative_url }}) — generated native action signatures and separately identified compiler macros.
- [Migration guide]({{ '/fork-language/migration' | relative_url }}) — moving existing programs to V2.
- [Fork source and build instructions](https://github.com/davidpovarsky/cherri) — compiler, tests, and supported workflows.

A catalog entry describes compiler support; Apple runtime acceptance is
established separately. See each feature's documented constraints.

## Historical reference

The [reference archive]({{ '/language/' | relative_url }}) retains upstream
material and previously migrated pages. It is outside this site's default
search and navigation. Use the current guide above when writing new code.
[What's new in upstream Cherri 3]({{ '/whats-new' | relative_url }}) is part of the archive.
Compile a Legacy program with `cherri compile example.cherri --mode=legacy`.
For an unsigned local validation build, add `--skip-sign`.

Cherri originated in the [upstream project](https://github.com/electrikmilk/cherri).
This site documents the fork; upstream releases and tools may use different syntax.
