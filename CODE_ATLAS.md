# Cherri · אתר התיעוד

<!-- code-atlas-live-sync-20261221 -->
## קטלוג חי לענף הנוכחי (`upstream-sync/cherrilang.org-20261222`)

- **מאגר:** `davidpovarsky/cherrilang.org` · **ענף:** `upstream-sync/cherrilang.org-20261222` · **בסיס מסונכרן:** `86151741a5ab` · **תאריך סנכרון:** `2026-12-21`
- **סה״כ נתיבים במעקב (אחרי ניקיון):** `556` · **תיקיות קוד:** `31`
- **קבצי הקטלוג החי:** [תיקיות מימוש](.github/code-atlas/current/MODULES.md) · [עץ מלא](.github/code-atlas/current/TREE.txt) · [מפתח נתיבים](.github/code-atlas/current/paths.tsv) · [הצהרות קוד](.github/code-atlas/current/symbols.tsv)
- **כללי נקיות וראיות:** [`EVIDENCE_ARCHIVE.md`](EVIDENCE_ARCHIVE.md) · [`.github/workflows/evidence-hygiene-guard.yml`](.github/workflows/evidence-hygiene-guard.yml)

### עץ ברמה העליונה (upstream-sync/cherrilang.org-20261222)

```text
  .github/  (4)
  .gitignore
  AGENTS.md
  CLAUDE.md
  CODE_ATLAS.md
  CONTRIBUTING.md
  EVIDENCE_ARCHIVE.md
  Gemfile
  Gemfile.lock
  PROJECT_BOARD.md
  README.md
  _config.yml
  _data/  (2)
  _includes/  (13)
  _layouts/  (1)
  _plugins/  (1)
  _sass/  (3)
  assets/  (64)
  brand.md
  compiler/  (10)
  decompilation.md
  distribution.md
  docs/  (329)
  donate.md
  faq.md
  fork-language/  (6)
  getting-started.md
  index.md
  install.md
  language/  (51)
  migration.md
  scripts/  (51)
  whats-new.md
```

### התפלגות נתיבים (upstream-sync/cherrilang.org-20261222)

| סוג משוער | כמות | דוגמאות |
|---|---:|---|
| משאבים ונכסים | 227 | `.gitignore` · `Gemfile` |
| מסכים וממשק | 182 | `_includes/components/aux_nav.html` · `_includes/components/site_nav.html` |
| תיעוד | 105 | `AGENTS.md` · `CLAUDE.md` |
| מימוש | 24 | `_includes/mermaid_config.js` · `_plugins/cherri_lexer.rb` |
| מודלים וחוזים | 8 | `docs/ai-team/catalog717-adoption-20261207/originals/compiler-build02/commands/binary-identity-1.process.original.json` · `docs/ai-team/catalog717-adoption-20261207/originals/compiler-build02/commands/binary-identity-1.start.original.json` |
| בנייה וכלים | 5 | `.github/workflows/docs-smoke-test.yml` · `.github/workflows/evidence-hygiene-guard.yml` |
| שירותים וליבה | 5 | `docs/ai-team/title-label-adoption-20261207/originals/evidence/provider-originals01/baseline-dispatch.structured-original.json` · `docs/ai-team/title-label-adoption-20261207/originals/evidence/provider-originals01/baseline-terminal.structured-original.json` |
<!-- /code-atlas-live-sync-20261221 -->

[תיקיות מימוש](.github/code-atlas/MODULES.md) · [עץ מלא](.github/code-atlas/TREE.txt) · [מפתח נתיבים](.github/code-atlas/paths.tsv) · [הצהרות נבחרות](.github/code-atlas/symbols.tsv)

**בחירת גרסה** · המדריך להלן מתייחס לענף ברירת המחדל `main`. לפני עריכה השוו את ענף העבודה ואת מזהה הגרסה. המפה מתעדת את מבנה הפרויקט ואינה מעניקה הרשאות כתיבה.

**davidpovarsky/cherrilang.org** · [עץ הגרסה](https://github.com/davidpovarsky/cherrilang.org/tree/3d371c002739c39c3020ff238f0eb5f90565abb0/) · 512 נתיבים

`main` · `3d371c002739c39c3020ff238f0eb5f90565abb0`

מקור ההשוואה — [electrikmilk/cherrilang.org](https://github.com/electrikmilk/cherrilang.org/tree/767194fdd3cbb3fd362a4170cc4020724a934706) · 767194fdd3cbb3fd362a4170cc4020724a934706

## משימה לדוגמה · הוספת דוגמת תחביר לדף

| תפקיד | מקום בעץ | דוגמה או הצהרה | השוואת הדוגמה |
|---|---|---|---|
| דפי השפה | [`language`](https://github.com/davidpovarsky/cherrilang.org/tree/3d371c002739c39c3020ff238f0eb5f90565abb0/language) | [`language/enums.md`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/language/enums.md)  | נתיב משותף שהשתנה |
| תבניות אתר | [`_includes`](https://github.com/davidpovarsky/cherrilang.org/tree/3d371c002739c39c3020ff238f0eb5f90565abb0/_includes) | [`_includes/head_custom.html`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/_includes/head_custom.html)  | נתיב משותף שהשתנה |
| בדיקת דוגמאות | [`scripts/smoke_test_snippets.py`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/scripts/smoke_test_snippets.py) | ↩ [command](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/scripts/smoke_test_snippets.py#L28) | ללא התאמה במקור |
| בדיקת תוצרי האתר | [`scripts/verify_site_artifacts.py`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/scripts/verify_site_artifacts.py) | ↩ [PageText](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/scripts/verify_site_artifacts.py#L15) | ללא התאמה במקור |

תיקון התנהגות של המהדר מתחיל ב־cherri. סמנו דוגמה ייחודית לפורק באזור ההרחבות, ובדקו קישור פנימי ותצוגת קוד משמאל לימין.

## איפה משלבים שינוי

| תפקיד | מקום בעץ | דוגמה או הצהרה | השוואת הדוגמה |
|---|---|---|---|
| תיעוד מהדר | [`compiler`](https://github.com/davidpovarsky/cherrilang.org/tree/3d371c002739c39c3020ff238f0eb5f90565abb0/compiler) | [`compiler/index.md`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/compiler/index.md)  | נתיב משותף שהשתנה |
| תיעוד הרחבות | [`fork-language`](https://github.com/davidpovarsky/cherrilang.org/tree/3d371c002739c39c3020ff238f0eb5f90565abb0/fork-language) | [`fork-language/guide.md`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/fork-language/guide.md)  | ללא התאמה במקור |
| תצוגה מוטמעת | [`assets/shortcut-preview`](https://github.com/davidpovarsky/cherrilang.org/tree/3d371c002739c39c3020ff238f0eb5f90565abb0/assets/shortcut-preview) | [`assets/shortcut-preview/preview.js`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/assets/shortcut-preview/preview.js)  | ללא התאמה במקור |
| אימות תיעוד מופק | [`scripts/verify_generated_reference.py`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/scripts/verify_generated_reference.py) | ↩  | ללא התאמה במקור |

הטבלה מתארת סדר בדיקה מומלץ. הדוגמאות בתיקיות הן נקודות עיון. התאימו את השינוי למחלקה או לממשק הקיימים לאחר בדיקת הקריאות והבעלות.

## לפני כתיבה ובדיקות

1. בדקו את הענף ואת השינויים המקומיים. קראו את הוראות המאגר והוראות התיקיות החלות על הקובץ. [`AGENTS.md`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/AGENTS.md)
2. השוו את שורות היעד למקור ולהיסטוריה. שמרו את קוד המקור ואת החוזים הקיימים. הרחבה מקומית שייכת לשכבת הפורק. נתיב חדש או שונה אינו הוכחת בעלות.
3. ודאו שהקובץ נכלל ביעד, בחבילה או ברישום הנכון. [`_config.yml`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/_config.yml)
4. התחילו בבדיקה הקרובה לפעולה, שחזרו את המקרה המקורי והוסיפו מקרה גבול. [`scripts/smoke_test_snippets.py`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/scripts/smoke_test_snippets.py) · [`scripts/test_site_artifacts.py`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/scripts/test_site_artifacts.py) · [`scripts/test_preview_consumer.mjs`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/scripts/test_preview_consumer.mjs) · [`scripts/test_preview_catalog717.mjs`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/scripts/test_preview_catalog717.mjs) · [`scripts/test_preview_catalog719.mjs`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/scripts/test_preview_catalog719.mjs)
5. ודאו שההפרש כולל רק את השינוי שלכם. תעדו גרסה, קבצים ובדיקות בפועל.

```sh
git status --short --branch
git rev-parse HEAD
git log -5 --oneline -- "language"
git diff --check
```

## עץ ברמה העליונה

```text
  .github/  (3)
  AGENTS.md
  _config.yml
  _includes/  (3)
  _sass/  (1)
  assets/  (51)
  compiler/  (7)
  docs/  (327)
  fork-language/  (6)
  language/  (46)
  scripts/  (50)
```

## אינדקס לפי שמות ונתיבים

| סוג משוער | כמות | דוגמאות |
|---|---:|---|
| בדיקות | 47 | [`scripts/test_site_artifacts.py`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/scripts/test_site_artifacts.py) · [`scripts/test_preview_consumer.mjs`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/scripts/test_preview_consumer.mjs) |
| בנייה וכלים | 8 | [`scripts/smoke_test_snippets.py`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/scripts/smoke_test_snippets.py) · [`scripts/verify_site_artifacts.py`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/scripts/verify_site_artifacts.py) |
| מימוש נוסף | 4 | [`_includes/head_custom.html`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/_includes/head_custom.html) · [`_includes/header_custom.html`](https://github.com/davidpovarsky/cherrilang.org/blob/3d371c002739c39c3020ff238f0eb5f90565abb0/_includes/header_custom.html) |

העץ משקף את גרסת המקור שלפני הוספת המדריך. הסיווג האוטומטי הוא כלי איתור. סימוני ההצהרות נלקחו מסריקה טקסטואלית של קובצי מפתח לפי מזהה Git. היקף הבדיקות במדריך הוא המלצה בלבד.
