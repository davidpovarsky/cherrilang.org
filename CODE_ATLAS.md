# cherrilang.org · מפת קוד וקטלוג מאגר

<!-- code-atlas-live-sync-20261221 -->
## קטלוג חי לענף הנוכחי (`final/compiler634-docs-af233cf2`)

- **מאגר:** `davidpovarsky/cherrilang.org` · **ענף:** `final/compiler634-docs-af233cf2` · **בסיס מסונכרן:** `9b0a27e7d1cb` · **תאריך סנכרון:** `2026-12-21`
- **סה״כ נתיבים במעקב (אחרי ניקיון):** `119` · **תיקיות קוד:** `2`
- **קבצי הקטלוג החי:** [תיקיות מימוש](.github/code-atlas/current/MODULES.md) · [עץ מלא](.github/code-atlas/current/TREE.txt) · [מפתח נתיבים](.github/code-atlas/current/paths.tsv) · [הצהרות קוד](.github/code-atlas/current/symbols.tsv)
- **כללי נקיות וראיות:** [`EVIDENCE_ARCHIVE.md`](EVIDENCE_ARCHIVE.md) · [`.github/workflows/evidence-hygiene-guard.yml`](.github/workflows/evidence-hygiene-guard.yml)

### עץ ברמה העליונה (final/compiler634-docs-af233cf2)

```text
  .github/  (4)
  .gitignore
  AGENTS.md
  CLAUDE.md
  CONTRIBUTING.md
  EVIDENCE_ARCHIVE.md
  Gemfile
  Gemfile.lock
  PROJECT_BOARD.md
  README.md
  _config.yml
  _includes/  (3)
  _sass/  (1)
  assets/  (10)
  brand.md
  compiler/  (7)
  decompilation.md
  distribution.md
  docs/  (14)
  donate.md
  faq.md
  fork-language/  (5)
  getting-started.md
  index.md
  install.md
  language/  (46)
  migration.md
  scripts/  (9)
  whats-new.md
```

### התפלגות נתיבים (final/compiler634-docs-af233cf2)

| סוג משוער | כמות | דוגמאות |
|---|---:|---|
| תיעוד | 79 | `AGENTS.md` · `CLAUDE.md` |
| משאבים ונכסים | 25 | `.gitignore` · `Gemfile` |
| מימוש | 6 | `scripts/smoke_test_snippets.py` · `scripts/test_site_artifacts.py` |
| בנייה וכלים | 5 | `.github/workflows/docs-smoke-test.yml` · `.github/workflows/evidence-hygiene-guard.yml` |
| מודלים וחוזים | 3 | `docs/ai-team/evidence/reference-contract-20261126/manifest.json` · `docs/ai-team/evidence/reference-contract-20261126/originals.zip` |
| מסכים וממשק | 1 | `assets/preview.js` |
<!-- /code-atlas-live-sync-20261221 -->

## לפני כתיבה ובדיקות

1. בדקו את הענף ואת השינויים המקומיים (`git status --short --branch` ו־`git rev-parse HEAD`).
2. קראו את `AGENTS.md` / `CLAUDE.md` ואת `EVIDENCE_ARCHIVE.md` לפני הוספת קבצים.
3. שמרו על הפרדת Upstream/Downstream; אל תשמרו ראיות, לוגים או `.xcresult` בתוך המאגר (שמרו תחת `/mnt/development/projects/agent-evidence/cherrilang.org/` או `.reports/`).
4. ודאו שכל קובץ קוד חדש רשום ב־`Package.swift` / `.xcodeproj` / מניפסט הבנייה המתאים.
