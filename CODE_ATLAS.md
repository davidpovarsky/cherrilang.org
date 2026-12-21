# cherrilang.org · מפת קוד וקטלוג מאגר

<!-- code-atlas-live-sync-20261221 -->
## קטלוג חי לענף הנוכחי (`agent/action-docs-sync`)

- **מאגר:** `davidpovarsky/cherrilang.org` · **ענף:** `agent/action-docs-sync` · **בסיס מסונכרן:** `0978eb354ab0` · **תאריך סנכרון:** `2026-12-21`
- **סה״כ נתיבים במעקב (אחרי ניקיון):** `91` · **תיקיות קוד:** `2`
- **קבצי הקטלוג החי:** [תיקיות מימוש](.github/code-atlas/current/MODULES.md) · [עץ מלא](.github/code-atlas/current/TREE.txt) · [מפתח נתיבים](.github/code-atlas/current/paths.tsv) · [הצהרות קוד](.github/code-atlas/current/symbols.tsv)
- **כללי נקיות וראיות:** [`EVIDENCE_ARCHIVE.md`](EVIDENCE_ARCHIVE.md) · [`.github/workflows/evidence-hygiene-guard.yml`](.github/workflows/evidence-hygiene-guard.yml)

### עץ ברמה העליונה (agent/action-docs-sync)

```text
  .github/  (2)
  .gitignore
  AGENTS.md
  CLAUDE.md
  CNAME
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
  donate.md
  faq.md
  getting-started.md
  index.md
  install.md
  language/  (46)
  migration.md
  scripts/  (1)
  whats-new.md
```

### התפלגות נתיבים (agent/action-docs-sync)

| סוג משוער | כמות | דוגמאות |
|---|---:|---|
| תיעוד | 69 | `AGENTS.md` · `CLAUDE.md` |
| משאבים ונכסים | 17 | `.gitignore` · `CNAME` |
| בנייה וכלים | 3 | `.github/workflows/evidence-hygiene-guard.yml` · `.github/workflows/pages.yml` |
| מסכים וממשק | 1 | `assets/preview.js` |
| מימוש | 1 | `scripts/validate-project-board.sh` |
<!-- /code-atlas-live-sync-20261221 -->

## לפני כתיבה ובדיקות

1. בדקו את הענף ואת השינויים המקומיים (`git status --short --branch` ו־`git rev-parse HEAD`).
2. קראו את `AGENTS.md` / `CLAUDE.md` ואת `EVIDENCE_ARCHIVE.md` לפני הוספת קבצים.
3. שמרו על הפרדת Upstream/Downstream; אל תשמרו ראיות, לוגים או `.xcresult` בתוך המאגר (שמרו תחת `/mnt/development/projects/agent-evidence/cherrilang.org/` או `.reports/`).
4. ודאו שכל קובץ קוד חדש רשום ב־`Package.swift` / `.xcodeproj` / מניפסט הבנייה המתאים.
