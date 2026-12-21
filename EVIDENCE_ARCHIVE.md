# Evidence archive

This repository holds product code, tests and real documentation only.
Agent evidence, validation captures, QA run outputs and logs are stored outside the code repository.

| | |
|---|---|
| Enforcement date | 2026-12-21 |
| Branch | `repair/cherri-source-s812fce1e-a49175c8` |
| Parent commit | `0bb62ab8bd538d7057bebcda7576c1693163d4d8` |
| Files offloaded | 0 (0 bytes) |
| Server archive | `-` |
| Archive SHA256 | `-` |
| Manifest | `-` |

Restore any offloaded file: `git checkout 0bb62ab8bd538d7057bebcda7576c1693163d4d8 -- <path>` (history is unchanged), or extract the archive.

Files referenced by code, scripts, CI workflows, Xcode/SPM/build manifests or agent instructions,
team docs (`ai-team`), license/provenance files, top-level guides and every path that exists in the
upstream project are kept in place.

New evidence and logs: write them to `/mnt/development/projects/agent-evidence/cherrilang.org/<task>/` or to the
untracked `.reports/` folder of your worktree, and reference them from Asana by path and SHA256.
`.gitignore` and `.github/workflows/evidence-hygiene-guard.yml` (on both `pull_request` and `push`) enforce this.

See [`CODE_ATLAS.md`](CODE_ATLAS.md) and `.github/code-atlas/current/` for the live repository catalog.
