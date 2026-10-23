# מערכת גיוס חכמה מבוססת AI

## אודות הפרויקט

מערכת מידע לניהול תהליכי גיוס עובדים, המיועדת למועמדים ולמגייסי HR.

המערכת מאפשרת לנהל את תהליך הגיוס החל מפרסום וחיפוש משרות, דרך העלאת קורות חיים והגשת מועמדות, ועד להערכת התאמת המועמד למשרה וקבלת החלטה על ידי מגייס HR.

כחלק מהמערכת יפעל סוכן AI עצמאי אשר יסייע בהערכת ההתאמה בין מועמד למשרה באמצעות ניתוח קורות החיים, דרישות המשרה, חיפוש סמנטי, RAG ומידע חיצוני.

הערכת ה-AI היא בגדר המלצה בלבד. ההחלטה הסופית לגבי קבלה או דחייה של מועמד מתקבלת על ידי מגייס HR מורשה.

הפרויקט מפותח במסגרת הקורס **"הנדסת תוכנה בעידן AI"**, תוך שימוש בגישת **Specification-Driven Application Development (SDAD)** ופיתוח אינקרמנטלי מבוסס Features.

---

## משתמשי המערכת

יש חשבון User אחד עם אותם פרטי התחברות. Candidate ו-Recruiter הם מצבי
התחברות (session modes), לא סוגי חשבון קבועים.

במסך ההתחברות המשתמש בוחר מצב. בביקור ראשון ברירת המחדל היא Candidate.
מעבר מצב דורש התנתקות והתחברות מחדש. המצב האחרון יכול להיזכר בדפדפן
כהעדפת UX בלבד, ואינו מהווה הרשאה.

### מצב מועמד — Candidate

בסשן Candidate המשתמש יוכל:

- לחפש משרות פתוחות.
- לצפות בפרטי משרה.
- להעלות קורות חיים.
- להגיש מועמדות למשרה.
- לצפות במועמדויות שהגיש.
- לעקוב אחר סטטוס המועמדות.

### מצב מגייס — Recruiter

בסשן Recruiter המשתמש יוכל:

- ליצור ולנהל משרות.
- לצפות ברשימת המועמדים למשרה.
- לצפות בפרטי מועמד ובקורות החיים שלו.
- לצפות בהערכת ההתאמה שנוצרה על ידי סוכן ה-AI.
- לקבל או לדחות מועמדות.
- לצפות בדשבורד המציג את המשרות הפתוחות ומספר המועמדים לכל משרה.

---

## סוכן הערכת מועמדים

המערכת תכלול **Candidate Evaluation Agent** שיפעל בתהליך עצמאי ונפרד משרת ה-Flask.

הסוכן מיועד לסייע למגייס בהערכת ההתאמה בין מועמד לבין משרה.

תהליך ההערכה מתוכנן לכלול:

- קריאת נתוני המשרה והמועמד.
- ניתוח תוכן קורות החיים.
- יצירת Embeddings לקורות החיים.
- שמירת המידע המתאים במסד נתונים וקטורי.
- חיפוש סמנטי בין קורות החיים לדרישות המשרה.
- שימוש בגישת RAG.
- חיפוש מידע באינטרנט כחלק מתהליך ההערכה.
- שימוש בכלים חיצוניים באמצעות MCP.
- שני כלי MCP ציבוריים ל-GitHub: `get_github_portfolio` ו-`inspect_github_repository`.
- הביטוי MCP Studio עדיין ממתין לאישור המרצה. לא נעשה שימוש במוצר Studio מסוים.
- יצירת הערכת התאמה מובנית עבור מגייס ה-HR.

סוכן הערכת המועמדים יפותח באמצעות תשתית **Deep Agent**.

הסוכן אינו מוסמך לקבל החלטת גיוס סופית.

---

## טכנולוגיות מתוכננות

### Backend

- Python 3.12
- Flask
- pytest
- מסד נתונים רלציוני בענן

### Frontend

- React
- TypeScript
- Vite

### AI

- Deep Agent
- Vector Database
- Embeddings
- Semantic Search
- RAG
- Internet Search
- MCP
- MCP Studio (named product still unconfirmed by the lecturer)

בחירת ספקי AI, מסד הנתונים הווקטורי ושירותי החיפוש החיצוניים תיעשה בשלבים המתאימים במהלך הפיתוח.

---

## ארכיטקטורה

המערכת מתוכננת בהתאם לעקרונות ולתבניות שנדרשו במסגרת הקורס.

### MVC

שירותי שרת ה-Flask יאורגנו תוך הפרדה בין:

- Models
- Views / API responses
- Controllers

### CQRS

המערכת תפריד בין פעולות שמשנות את מצב המערכת לבין פעולות קריאה:

- **Commands** — פעולות המשנות מידע.
- **Queries** — פעולות לקריאת מידע בלבד.

Queries לא אמורים לשנות את מצב המערכת.

### Event Sourcing ו-Domain Events

פעולות עסקיות משמעותיות ייצרו Domain Events מתאימים שיישמרו כחלק ממימוש Event Sourcing של המערכת.

לדוגמה:

- יצירת משרה.
- הגשת מועמדות.
- השלמת הערכת AI.
- קבלת מועמד.
- דחיית מועמד.

### תהליך AI עצמאי

Candidate Evaluation Agent ירוץ בתהליך עצמאי משרת Flask ולא כחלק ממחזור החיים של בקשת HTTP רגילה.

### הפרדת מאגרי מידע

המערכת תפריד בין:

- מסד הנתונים הרלציוני עבור המידע העסקי והתפעולי.
- מסד הנתונים הווקטורי עבור Embeddings, חיפוש סמנטי ו-RAG.

---

## מסמכי הפרויקט

הפיתוח מתבצע בגישת SDAD ומבוסס על מספר מסמכי מקור מרכזיים:

- `SPEC.md` — דרישות המערכת והיקף הפרויקט.
- `ARCHITECTURE.md` — הארכיטקטורה והגבולות הטכנולוגיים.
- `FEATURES.md` — הגדרת ה-Features והתנהגותם.
- `TESTS.md` — אסטרטגיית הבדיקות ותרחישי הבדיקה.
- `TASKS.md` — סדר משימות המימוש.

יש להתייחס למסמכים אלה כמקורות המרכזיים המנחים את תהליך הפיתוח.

---

## Rules ו-Skills

הפרויקט משתמש ב-Rules וב-Skills לצורך הנחיית סוכן הקוד.

### Project Rule

Rule ייעודי לפרויקט נמצא תחת:

```text
.cursor/rules/project-development.mdc
```

ה-Rule מגדיר עקרונות עבודה קבועים כגון שמירה על הארכיטקטורה, עבודה אינקרמנטלית, ביצוע בדיקות והימנעות משינוי דרישות ללא אישור.

### Project Skill

Skill ייעודי למימוש Features במערכת נמצא תחת:

```text
.cursor/skills/recruitment-feature-implementation/
```

ה-Skill מגדיר Workflow למימוש Feature החל מקריאת המשימה והדרישות ועד לבדיקות ודוח השלמה.

### External Skill

הפרויקט משתמש גם ב-Skill חיצוני מסוג TDD שהותקן באמצעות Skills.sh.

```text
.agents/skills/tdd/
```

ה-Skill משמש לתהליך Test-Driven Development במקרים המתאימים.

---

## מבנה הפרויקט

מבנה הפרויקט המתוכנן:

```text
.
├── .agents/
│   └── skills/
│       └── tdd/
│
├── .cursor/
│   ├── rules/
│   │   └── project-development.mdc
│   └── skills/
│       └── recruitment-feature-implementation/
│           └── SKILL.md
│
├── backend/
│   ├── app/
│   └── tests/
│
├── frontend/
│
├── agent/
│
├── SPEC.md
├── ARCHITECTURE.md
├── FEATURES.md
├── TESTS.md
├── TASKS.md
├── README.md
├── requirements.txt
├── .env.example
└── .gitignore
```

חלק מהתיקיות והקבצים ייווצרו באופן אינקרמנטלי במהלך הפיתוח.

---

## משתני סביבה

המערכת תשתמש במשתני סביבה עבור הגדרות התלויות בסביבת ההרצה ועבור מידע רגיש.

הקובץ:

```text
.env
```

מיועד לערכים המקומיים והאמיתיים של סביבת הפיתוח ואינו אמור להיכלל ב-Git.

הקובץ:

```text
.env.example
```

משמש כתבנית המתעדת אילו משתני סביבה נדרשים להפעלת המערכת, ללא סיסמאות או מפתחות סודיים.

Phase 2 דורש ב-`.env` המקומי (לא ב-Git):

```text
DATABASE_URL=
SECRET_KEY=
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=
SUPABASE_RESUMES_BUCKET=resumes
```

`SUPABASE_SERVICE_ROLE_KEY` is backend-only. Create a private Storage
bucket named `resumes` (or the configured bucket name) in the Supabase
dashboard. Do not expose this key to the frontend.

אין להעתיק ערכים אמיתיים ל-`.env.example`. Suite הבדיקות הרגיל אינו קורא את מסד הענן.

---

## התקנה מקומית

מהשורש, עם Python 3.12 ו-`.venv` קיים:

```text
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Frontend:

```text
cd frontend
npm install
```

---

## הפעלת Backend

מהשורש:

```text
.\.venv\Scripts\python.exe -m flask --app backend.wsgi run
```

אימות שבוצע: `GET http://127.0.0.1:5000/health` החזיר `200` ו-`{"status":"ok"}`.

---

## הפעלת Frontend

מהתיקייה `frontend`:

```text
cd frontend
npm run dev
```

אימות שבוצע: Vite על `http://localhost:5173/`. בקשות `/api/*` מועברות ל-Flask ב-`http://127.0.0.1:5000` אחרי הסרת הקידומת `/api`.

בניית TypeScript/Vite שאומתה:

```text
cd frontend
npm run build
```

---

## הרצת בדיקות

מהשורש:

```text
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

תוצאה שאומתה: `40 passed`.

ה-suite משתמש ב-SQLite בזיכרון ואינו מתחבר ל-Supabase.

מיגרציה מול Supabase (אומתה בנפרד, לא כחלק מ-pytest):

```text
.\.venv\Scripts\python.exe -m flask --app backend.wsgi db upgrade
```

---

## אבטחת מידע

אין לשמור ב-Git מידע רגיש כגון:

- סיסמאות.
- API Keys.
- Database credentials.
- Tokens.
- קובץ `.env` מקומי.

מידע רגיש יועבר באמצעות משתני סביבה.

---

## שיטת הפיתוח

הפרויקט מפותח בצורה אינקרמנטלית.

בכל שלב:

1. נבחרת המשימה הנוכחית מתוך `TASKS.md`.
2. נקראים החלקים הרלוונטיים במסמכי הפרויקט.
3. נבדק הקוד הקיים.
4. מוגדרת ההתנהגות הצפויה.
5. נכתבות בדיקות מתאימות כאשר הדבר מעשי.
6. מתבצע המימוש המינימלי הנדרש.
7. מורצות הבדיקות הרלוונטיות.
8. נבדקת התאמה לארכיטקטורה.
9. רק לאחר השלמת השלב עוברים למשימה הבאה.

המטרה היא לפתח Features שלמים ומאומתים ולא לבנות את כל המערכת בבת אחת.

---

## סטטוס הפרויקט

Phase 1 עד Phase 10 הושלמו: Flask רץ מקומית, pytest עובר מול SQLite עם כפילויות AI, ויש תהליך נפרד `python -m agent.worker` להערכת מועמדים מייעצת. הערכת ה-AI נשמרת לפי גרסת צילום קורות החיים של המועמדות. תצוגת ההערכה למגייס היא Phase 12, וכלי MCP הם Phase 11.

לאחר מיגרציה 006 מול Supabase:

```text
.\.venv\Scripts\python.exe -m flask --app backend.wsgi db upgrade
```

הרצת ה-worker המקומית (תהליך נפרד מ-Flask):

```text
.\.venv\Scripts\python.exe -m agent.worker
```

`AI_USE_FAKES=1` מריץ את ה-worker בלי קריאות Gemini/Tavily. להרצה חיה נדרשים `GOOGLE_API_KEY`, `GEMINI_CHAT_MODEL`, `GEMINI_EMBEDDING_MODEL`, `GEMINI_EMBEDDING_DIMENSIONS` ו-`TAVILY_API_KEY`. מזהי מודל הצ'אט נבחרים מ-`.env` (`GEMINI_CHAT_MODEL`, ואופציונלית `GEMINI_CHAT_FALLBACK_MODELS`) וחייבים להופיע גם ב-`config/approved_ai_models.yaml`. הקובץ הזה הוא בקרת בטיחות ידנית, לא הבטחת תמחור. אם `GEMINI_CHAT_FALLBACK_MODELS` חסר או ריק, אין fallback. דוגמה מתועדת ל-embeddings: `gemini-embedding-001` ב-768 ממדים (עם נרמול L2). שינוי מודל או ממד embeddings אחרי שכבר נשמרו וקטורים דורש re-embedding; אין לערבב מודלים או ממדים. שכבת Gemini החינמית עלולה להשתמש בנתונים לשיפור מוצרי Google — אין לשלוח קורות חיים אמיתיים. `.env` נשאר מקומי ולא נכנס ל-Git.

Phase 11 מוסיף שני כלי GitHub MCP מקומיים. הם רצים רק כשלתמונת המועמדות יש אישור מפורש וכתובת פרופיל GitHub אחת חד-משמעית. מיגרציה `007` נוצרה ולא הוחלה על Supabase. הביטוי MCP Studio עדיין דורש אישור מהמרצה. השלב הבא במסמכי המשימות הוא Phase 12.

---

## GitHub

קוד המקור ומסמכי הפרויקט ינוהלו באמצעות GitHub Repository.

יש לוודא לפני כל Commit שלא נכללים ב-Repository סודות, Credentials או קבצים מקומיים שאינם מיועדים לניהול גרסאות.