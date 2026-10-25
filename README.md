# מערכת גיוס חכמה מבוססת AI

## אודות הפרויקט

מערכת מידע לניהול תהליכי גיוס, למועמדים ולמגייסי HR.

המערכת מכסה פרסום וחיפוש משרות, העלאת קורות חיים, הגשת מועמדות, הערכת התאמה מייעצת, והחלטת קבלה או דחייה של מגייס.

סוכן ה-AI רץ בתהליך נפרד מ-Flask. הוא מנתח צילום קורות חיים מול דרישות המשרה באמצעות RAG, חיפוש באינטרנט, ושני כלי GitHub ציבוריים. ההערכה היא המלצה בלבד. ההחלטה הסופית שייכת לסשן Recruiter מאומת.

הפרויקט מפותח בקורס **"הנדסת תוכנה בעידן AI"**, בגישת **Specification-Driven Application Development (SDAD)**.

דרישות הקורס נשמרות ב-`SPEC.md`. סעיף 11 שם מפריד בין נוסח המרצה לבין המימוש הנוכחי.

## מצב המימוש

נכון ל-25 באוקטובר 2026, בעץ העבודה:

- Phase 1 עד Phase 14 ממומשים: חשבון אחד עם מצבי התחברות, משרות, גילוי משרות, קורות חיים, מועמדות, מעקב, ניהול מועמדים, הערכת AI, החלטת מגייס, ודשבורד.
- שני כלי GitHub נכתבו עם FastMCP וחבילת `mcp` 1.30.0. לא נעשה שימוש במוצר MCP Studio נפרד.
- אירועי דומיין נשמרים ביומן append-only. טבלאות רלציוניות מחזיקות את המצב הנוכחי. אין מנוע replay, וזה אינו Event Sourcing מלא.
- Pytest מה-25 באוקטובר 2026: **316 passed**, 25 אזהרות. הפירוט בסעיף הבדיקות.

Phase 16 (מסע משתמש חי אחד) ו-Phase 17 (התקנה נקייה, הדגמה, וביקורת אחרונה) עדיין פתוחים ב-`TASKS.md`.

שתי שאלות ממתינות להבהרת המרצה, ואינן בקשה לפתח יכולת חדשה:

- האם יומן אירועים append-only בלי replay עונה על "Event Sourcing".
- האם FastMCP ו-SDK הרשמי עונים על "developed using MCP Studio".

## משתמשי המערכת

יש חשבון User אחד. Candidate ו-Recruiter הם מצבי סשן, לא סוג חשבון קבוע. אין שדה role על המשתמש.

במסך ההתחברות המשתמש בוחר מצב. בביקור ראשון ברירת המחדל היא Candidate. המצב האחרון נשמר ב-`localStorage` כהעדפת ממשק בלבד (`aiRecruitment.lastLoginMode`). Remember Me הוא הגדרה נפרדת. המעבר בין מצבים דורש התנתקות והתחברות מחדש. ההרשאה נקבעת בסשן השרת (`user_id` ו-`mode`).

### מצב מועמד — Candidate

- חיפוש משרות פתוחות וצפייה בפרטים.
- העלאה, החלפה ומחיקה של קורות חיים נוכחיים, אחד לכל מועמד (PDF, DOCX, או טקסט מודבק).
- אישור אופציונלי לניתוח פרופיל GitHub ציבורי. תיבת הסימון אינה מסומנת כברירת מחדל.
- הגשת מועמדות אחת למשרה, עדכון צילום קורות החיים, ביטול, והגשה מחדש לאותה שורה כשהמשרה פתוחה.
- צפייה במועמדויות ובסטטוס השמור, כולל `accepted` ו-`rejected` אחרי החלטת מגייס.

### מצב מגייס — Recruiter

- יצירה, עריכה, סגירה ופתיחה מחדש של משרות בבעלותו.
- רשימת מועמדים ופרטי מועמדות, כולל צילום קורות החיים כשהמועמדות אינה `withdrawn`.
- תצוגה לקריאה בלבד של הערכת ה-AI לגרסת הצילום הנוכחית. מועמדות שבוטלה אינה חושפת הערכה.
- קבלה או דחייה רק למועמדות `submitted`. ההחלטה סופית.
- דשבורד של המשרות שלו, כולל סגורות, עם ספירת מועמדים.

## ניווט

הלקוח הוא React + TypeScript + Vite. הנתיבים נבחרים ב-`frontend/src/App.tsx` לפי `window.location.pathname`. אין React Router. `frontend/src/navigation.ts` מעדכן את היסטוריית הדפדפן.

`/` שולח משתמש מחובר אל `/recruiter` או `/candidate` לפי מצב הסשן, ומשתמש לא מחובר אל `/login`.

| נתיב | מסך |
| --- | --- |
| `/login`, `/register` | התחברות והרשמה |
| `/candidate` | משרות פתוחות |
| `/candidate/jobs/<id>` | פרטי משרה והגשה |
| `/candidate/applications` | המועמדויות שלי |
| `/candidate/cv` | קורות חיים ואישור GitHub |
| `/recruiter` | דשבורד ורשימת משרות |
| `/recruiter/jobs/new`, `/recruiter/jobs/<id>/edit` | טופס משרה |
| `/recruiter/jobs/<id>` | פרטי משרה |
| `/recruiter/jobs/<id>/applicants` | מועמדים למשרה |
| `/recruiter/applications/<id>` | פרטי מועמדות, הערכת AI, והחלטה |

סרגל הצד של מועמד: משרות, המועמדויות שלי, קורות החיים. סרגל הצד של מגייס: רשימת משרות והוספת משרה. בסרגל הצד, ליד התנתקות, יש כפתור מעבר בין מצב מועמד למצב מגייס, באותו חשבון וללא התחברות מחדש.

בקשות הדפדפן אל `/api/*` מועברות בזמן פיתוח אל Flask ב-`http://127.0.0.1:5000`, והקידומת `/api` מוסרת.

## סוכן הערכת מועמדים

הסוכן הוא `DeepEvaluationAgent` מעל `deepagents.create_deep_agent`. נקודת הכניסה היא `python -m agent.worker`. Flask רק יוצר שורת הערכה `pending`. מטפלי HTTP אינם קוראים למודל.

ה-worker טוען את המשרה ואת טקסט הצילום, בונה embeddings לצילום, שולף ראיות CV ב-RAG, ומחפש הקשר מקצועי לטכנולוגיות המשרה דרך Tavily. הוא אינו מחפש אנשים.

כלי GitHub רצים רק אם לצילום יש הסכמה מפורשת וכתובת פרופיל `github.com` אחת חד-משמעית. הכלי `get_github_portfolio` מציג מאגרים ציבוריים. הכלי `inspect_github_repository` בודק מאגר ציבורי אחד מאותו פרופיל. השרת הוא FastMCP מקומי. שם המשתמש קבוע בצילום. אין אסימון GitHub, אין שכפול מאגר, ואין הרצת קוד. כישלון GitHub מדלג על הניתוח ואינו מפיל את ההערכה ואינו מוריד ציון מעצמו. ראיות GitHub מסומנות `github_mcp`.

`AI_USE_FAKES=1` מריץ את ה-worker בלי קריאות Gemini או Tavily. בדיקות pytest משתמשות בכפילויות ואינן קוראות לספקים חיים.

## טכנולוגיות

- Backend: Python 3.12, Flask, Flask-SQLAlchemy, Flask-Migrate, pytest.
- מסד רלציוני: Supabase PostgreSQL. טבלאות המצב: `users`, `jobs`, `cvs`, `applications`, `ai_evaluations`, `domain_events`.
- וקטורים: אותו פרויקט Postgres עם pgvector, טבלה `cv_embedding_chunks`. הבדיקות משתמשות ב-`InMemoryVectorStore`.
- קבצי קורות חיים: Supabase Storage, bucket פרטי. ברירת המחדל `resumes`.
- Frontend: React, TypeScript, Vite.
- AI: `deepagents`, Gemini לצ'אט ול-embeddings, Tavily לחיפוש. מזהי צ'אט נקראים ממשתני סביבה וחייבים להופיע ב-`config/approved_ai_models.yaml`. הקובץ הוא בקרת בטיחות ידנית, לא הבטחת תמחור.
- MCP: FastMCP ושני כלי GitHub ציבוריים. חיפוש האינטרנט אינו כלי MCP.

## ארכיטקטורה

- MVC: Controllers דקים. הלוגיקה ב-Commands, Queries ומודולים סמוכים.
- CQRS: Commands משנים מצב. Queries קוראים בלבד.
- אירועים: `append_event` מוסיף רשומה ל-`domain_events` עם `aggregate_version` עולה. אין עדכון או מחיקה של אירועים בקוד האפליקציה, ואין שחזור מצב מתוך האירועים. המצב הנוכחי נשמר בטבלאות הרלציוניות.
- תהליך AI נפרד משרת Flask.
- ההערכה מייעצת. רק המגייס שבבעלותו המשרה כותב `accepted` או `rejected`.

אירועים שנכתבים היום כוללים, בין השאר: `UserRegistered`, `JobCreated`, `JobUpdated`, `JobClosed`, `JobReopened`, `CvStored`, `CvReplaced`, `CvDeleted`, `GithubAnalysisConsentUpdated`, `ApplicationSubmitted`, `ApplicationCvUpdated`, `ApplicationWithdrawn`, `ApplicationResubmitted`, `EvaluationRequested`, `EvaluationStarted`, `EvaluationFailed`, `EvaluationCancelled`, `AIEvaluationCompleted`, `ApplicationAccepted`, `ApplicationRejected`.

## אישור GitHub

`PUT /candidate/cv/github-consent` מעדכן את קורות החיים הנוכחיים בלבד. צילומי מועמדות קיימים אינם משתנים עד עדכון צילום או הגשה חדשה.

ההסכמה אינה מוסקת מנוכחות קישור. קישור חסר, מרובה, או לא חד-משמעי אינו מאושר לניתוח. ההסכמה וכתובת הפרופיל המאושרת מועתקות אל שורת המועמדות ואל שורת ההערכה.

במסך פרטי המשרה של המועמד מוצג אחד משלושה מצבים: אין אישור; יש אישור אך אין פרופיל ולכן הניתוח דולג; יש אישור עבור כתובת פרופיל. דף המגייס אינו מציג את שלושת הנוסחים האלה.

מיגרציה `007_github_analysis_consent.py` מוסיפה את עמודות ההסכמה. ההערה בקובץ אומרת שהמיגרציה לא הוחלה על מסד הענן כחלק ממשימת המימוש. מעבר התיעוד הזה לא הריץ מיגרציות ולא קרא את סכמת Supabase.

## החלטת מגייס ודשבורד

`POST /recruiter/applications/<id>/status` עם `accepted` או `rejected`. רק בעל המשרה, ורק כשהסטטוס `submitted`. ערך אחר מחזיר 400. אנונימי מקבל 401, מצב Candidate מקבל 403, ומגייס אחר או מועמדות לא ידועה מקבלים 404. החלטה חוזרת, סותרת, או מועמדות `withdrawn` מחזירות 409 בלי אירוע חדש. כל החלטה מוסיפה `ApplicationAccepted` או `ApplicationRejected`. ביטול מועמדות אינו דורס החלטה שכבר נשמרה.

נעילת השורה ב-PostgreSQL (`FOR UPDATE`) נבדקת בקומפילציית SQL. היא לא הורצה מול Supabase חי.

`GET /recruiter/dashboard` מחזיר את כל המשרות של המגייס, כולל סגורות, עם `applicant_count`. נספרות מועמדויות `submitted`, `accepted` ו-`rejected`. `withdrawn` אינו נספר. `summary` סופר רק משרות פתוחות ואת המועמדים בהן. השאילתה לקריאה בלבד ואינה מחזירה פרטי מועמדים. המסך הוא `/recruiter`.

## מסמכי הפרויקט

- `SPEC.md` — דרישות הקורס, וסעיף 11 להבחנה מול המימוש.
- `ARCHITECTURE.md` — גבולות טכניים והחלטות.
- `FEATURES.md` — התנהגות ה-Features.
- `TESTS.md` — תרחישי בדיקה, ומה אומת אוטומטית מול מה שלא הורץ חי.
- `TASKS.md` — סדר המימוש ומה סומן כמושלם לפי קוד ובדיקות.

Rule של הפרויקט: `.cursor/rules/project-development.mdc`.

Skill למימוש Feature: `.cursor/skills/recruitment-feature-implementation/`.

Skill חיצוני ל-TDD: `.agents/skills/tdd/`.

## מבנה הפרויקט

```text
.
├── agent/
│   ├── evaluation_agent.py
│   ├── worker.py
│   ├── mcp/          FastMCP GitHub server and client
│   └── tools/
├── backend/
│   ├── app/          Flask factory, MVC, commands, queries, events
│   ├── tests/
│   └── wsgi.py
├── config/approved_ai_models.yaml
├── frontend/         React + TypeScript + Vite
├── migrations/versions/   001 through 007
├── scripts/live_isolated_e2e_evaluation.py
├── requirements.txt
├── .env.example
└── SPEC.md, ARCHITECTURE.md, FEATURES.md, TESTS.md, TASKS.md, README.md
```

אין תיקיית `backend/app/views/` או `backend/app/services/`. ה-RAG נמצא ב-`backend/app/rag/`, לא תחת `agent/rag/`.

## שלושה תהליכים

הדגמה מקומית צריכה שלושה תהליכים נפרדים. pytest אינו מפעיל אותם.

מהשורש, אחרי Python 3.12 ו-`python -m venv .venv`:

```text
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

1. Flask, מהשורש:

```text
.\.venv\Scripts\python.exe -m flask --app backend.wsgi run
```

2. Frontend, מתיקיית `frontend`:

```text
cd frontend
npm install
npm run dev
```

3. AI worker, מהשורש, בטרמינל נוסף:

```text
.\.venv\Scripts\python.exe -m agent.worker
```

`--once` מעבד לכל היותר הערכה ממתינה אחת ויוצא. `--evaluation-id` דורש `--once` ואינו עובר להערכה אחרת.

להרצה בלי ספקי AI חיים:

```text
$env:AI_USE_FAKES = "1"
.\.venv\Scripts\python.exe -m agent.worker
```

`python -m agent.mcp` הוא שרת stdio לבדיקת הכלים, למשל מול MCP Inspector. הוא אינו התהליך השלישי של ההדגמה. `GITHUB_MCP_PROFILE_URL` אופציונלי ורק עבור ההרצה הזו.

מיגרציות, רק כשמכוונים במודע אל מסד הפיתוח:

```text
.\.venv\Scripts\python.exe -m flask --app backend.wsgi db upgrade
```

הפקודה הזו לא הורצה במעבר התיעוד.

## משתני סביבה

הערכים האמיתיים נמצאים ב-`.env` המקומי ואינם נכנסים ל-Git. `.env.example` מתעד שמות בלבד. אין להעתיק אליו סודות.

נדרשים ל-Flask מול Supabase:

- `DATABASE_URL`
- `SECRET_KEY`
- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY` — שרת בלבד. אין לחשוף אותו ל-frontend.
- `SUPABASE_RESUMES_BUCKET` — ברירת מחדל `resumes`. ה-bucket פרטי.

נדרשים ל-worker חי, בנוסף:

- `GOOGLE_API_KEY`
- `GEMINI_CHAT_MODEL` — חייב להופיע גם ב-`config/approved_ai_models.yaml`
- `GEMINI_EMBEDDING_MODEL`
- `GEMINI_EMBEDDING_DIMENSIONS`
- `TAVILY_API_KEY`

אופציונליים, עם ברירות מחדל בקוד או ב-`.env.example`:

- `GEMINI_CHAT_FALLBACK_MODELS` — ריק משמעו שאין fallback
- `APPROVED_AI_MODELS_PATH`
- `GEMINI_CHAT_TIMEOUT_SECONDS`, `GEMINI_EMBEDDING_TIMEOUT_SECONDS`, `TAVILY_TIMEOUT_SECONDS`
- `AI_WORKER_POLL_SECONDS`, `AI_WORKER_STALE_PROCESSING_SECONDS`
- `AI_AGENT_RECURSION_LIMIT` — ברירת מחדל 11, גבול צעדי גרף ולא תקרת קריאות API
- `AI_EVALUATION_MAX_GEMINI_CHAT`, `AI_EVALUATION_MAX_GEMINI_EMBEDDINGS`, `AI_EVALUATION_MAX_TAVILY`, `AI_EVALUATION_MAX_GITHUB`, `AI_EVALUATION_MAX_MCP`
- `GITHUB_API_TIMEOUT_SECONDS`
- `AI_USE_FAKES`

דוגמה מתועדת ל-embeddings, לא סוד: `gemini-embedding-001` בממד 768, עם נרמול L2. אחרי שנשמרו וקטורים, החלפת מודל או ממד דורשת embedding מחדש. אין לערבב מודלים או ממדים.

שכבת Gemini החינמית עלולה להשתמש בנתונים לשיפור מוצרי Google. אין לשלוח קורות חיים אמיתיים.

רק לסקריפט המבודד `scripts/live_isolated_e2e_evaluation.py`, ולא להרצה רגילה:

- `ALLOW_LIVE_ISOLATED_E2E`
- `LIVE_ISOLATED_DATABASE_URL`

הסקריפט מסרב לרוץ אם כתובת המסד היא Supabase המוגדר. הוא לא הורץ במעבר הזה.

## הרצת בדיקות

מהשורש:

```text
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

תוצאה שאומתה ב-25 באוקטובר 2026: **316 passed, 25 warnings**. האזהרות הן `LegacyAPIWarning` של SQLAlchemy `Query.get()`.

ה-suite משתמש ב-SQLite בזיכרון ובכפילויות. הוא אינו מתחבר ל-Supabase, אינו קורא ל-Gemini, ל-Tavily או ל-GitHub חי, אינו מפעיל את תהליך ה-worker, ואינו מריץ מיגרציות.

אין חבילת בדיקות אוטומטית ל-frontend. `npm run build` לא הורץ מחדש במעבר התיעוד.

E2E-001 ב-`TESTS.md` הוא מסע דפדפן מלא. הוא לא בוצע כתרחיש חי אחד במעבר הזה. הבדיקות האוטומטיות מכסות את החלקים בנפרד.

## אבטחת מידע

אין לשמור ב-Git סיסמאות, מפתחות API, `DATABASE_URL` אמיתי, או `.env`. `.gitignore` מתעלם מ-`.env` ומאפשר במפורש את `.env.example`.

מצב ההתחברות בדפדפן אינו הרשאה. בדיקות ה-backend בודקות 401, 403 ו-404 לפי סשן השרת.

## שיטת הפיתוח

העבודה אינקרמנטלית לפי `TASKS.md`: קריאת הדרישה הרלוונטית, בדיקת הקוד, בדיקות, מימוש מצומצם, והרצת הבדיקות של אותה משימה. אין לסמן משימה כמושלמת בלי ראיה בקוד ובבדיקות, ואין לדווח על בדיקה שעברה אם לא הורצה.
