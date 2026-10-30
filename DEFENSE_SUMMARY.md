# סיכום פרויקט להגנה — מערכת גיוס חכמה מבוססת AI

> מסמך הכנה להגנה. נכתב על בסיס סריקת הקוד בתאריך 29.10.2026 (commit `236fe16`).

---

## 1. הפרויקט במשפט אחד

מערכת גיוס: **מגייס (Recruiter)** מפרסם משרות, **מועמד (Candidate)** מעלה קורות חיים ומגיש מועמדות,
ו**סוכן AI שרץ בתהליך נפרד** מעריך את ההתאמה (RAG על קורות החיים + חיפוש Tavily + שני כלי MCP של GitHub).
ההערכה היא **המלצה בלבד**. רק המגייס שבבעלותו המשרה מקבל או דוחה.

---

## 2. הכלים והטכנולוגיות

| שכבה | כלי | למה / איפה |
| --- | --- | --- |
| שרת אפליקציה | **Flask 3.1** + Flask-SQLAlchemy + Flask-Migrate (Alembic) | `backend/app/`, מיגרציות ב-`migrations/versions/` |
| שפה | Python 3.12 | backend + agent |
| מסד נתונים בענן | **Supabase PostgreSQL** (במקום somee.com, המרצה כתב "לדוגמה") | `DATABASE_URL` |
| מסד וקטורי | **pgvector** באותו Postgres, טבלה `cv_embedding_chunks` | `backend/app/rag/vector_store.py` |
| אחסון קבצים | Supabase Storage, bucket פרטי `resumes` | `backend/app/cvs/object_storage.py` |
| סוכן AI | **deepagents** (`create_deep_agent`) על LangChain | `agent/evaluation_agent.py` |
| מודל שפה | **Google Gemini** (`gemini-3.8-flash` + fallback) | `backend/app/evaluations/gemini_chat.py` |
| Embeddings | `gemini-embedding-001`, 768 ממדים, נרמול L2 | `backend/app/rag/embeddings.py` |
| חיפוש באינטרנט | **Tavily** (דרך ה-SDK `tavily-python`) | `backend/app/search/internet_search.py` |
| MCP | חבילת `mcp` 1.30.0, **FastMCP**: שרת + לקוח | `agent/mcp/` |
| קריאת קו"ח | `pypdf`, `python-docx` | `backend/app/cvs/extraction.py` |
| Frontend | **React 19 + TypeScript + Vite** (בלי React Router) | `frontend/src/` |
| בדיקות | **pytest**: 316 עוברות, על SQLite בזיכרון ועם fakes | `backend/tests/` |
| ניהול קוד | Git + GitHub | |
| פיתוח עם סוכן | Cursor: Rule + Skill משלנו + Skill חיצוני מ-skills.sh | `.cursor/`, `.agents/` |

---

## 3. מבנה התיקיות

```text
Resume/
├── SPEC.md            ← דרישות (כולל סעיף 11: פערים מול נוסח המרצה)
├── ARCHITECTURE.md    ← ארכיטקטורה והחלטות טכניות
├── FEATURES.md        ← התנהגות כל Feature וקריטריוני קבלה
├── TESTS.md           ← תרחישי בדיקה
├── TASKS.md           ← סדר המימוש לפי Phases
├── README.md
├── requirements.txt   ← תלויות Python
├── .env.example       ← שמות משתני הסביבה (בלי סודות)
├── skills-lock.json   ← נעילת ה-Skill החיצוני (tdd מ-mattpocock/skills)
│
├── .cursor/
│   ├── rules/project-development.mdc                  ← ה-Rule שלנו (alwaysApply)
│   └── skills/recruitment-feature-implementation/     ← ה-Skill שלנו
├── .agents/skills/tdd/                                ← Skill מ-skills.sh
│
├── backend/
│   ├── wsgi.py                ← נקודת כניסה ל-Flask
│   ├── app/
│   │   ├── __init__.py        ← App Factory
│   │   ├── config.py, extensions.py
│   │   ├── controllers/       ← MVC: Controllers דקים (auth, candidate, recruiter, health)
│   │   ├── models/            ← MVC: מודלים של SQLAlchemy (user, job, cv, application, ai_evaluation, domain_event)
│   │   ├── commands/          ← CQRS, צד הכתיבה: ~21 Commands (create_job, submit_application, ...)
│   │   ├── queries/           ← CQRS, צד הקריאה: ~17 Queries (get_recruitment_dashboard, ...)
│   │   ├── events/store.py    ← append_event: יומן אירועים append-only
│   │   ├── rag/               ← chunking, embeddings, vector_store (pgvector), retrieve
│   │   ├── search/            ← Tavily
│   │   ├── evaluations/       ← Gemini, fallback, תקציב קריאות, נרמול תוצאות
│   │   ├── auth/              ← סיסמאות, decorators להרשאות, מצבי סשן
│   │   ├── cvs/ jobs/ applications/ github/   ← לוגיקת דומיין
│   └── tests/                 ← 33 קבצי pytest
│
├── agent/                     ← סוכן ה-AI (תהליך נפרד!)
│   ├── worker.py              ← python -m agent.worker: לולאה שמושכת הערכות pending מה-DB
│   ├── evaluation_agent.py    ← DeepEvaluationAgent → create_deep_agent
│   ├── deep_agent_safety.py   ← הגבלות מערכת קבצים והרשאות לסוכן
│   ├── tools/                 ← retrieve_cv_evidence (RAG), search_professional_context (Tavily), github_mcp
│   └── mcp/                   ← server.py (FastMCP, שני Tools), client.py, github_http.py
│
├── frontend/src/
│   ├── App.tsx, navigation.ts ← ניתוב לפי pathname
│   ├── pages/                 ← 11 מסכים (Login, Register, CandidateJobs, RecruiterDashboard, ...)
│   ├── ui/                    ← AppShell, StatusBadge, FilterChips, ...
│   └── auth/ jobs/ cvs/ applications/   ← קריאות API
│
├── migrations/versions/       ← 001–007 (users+events, jobs, cvs, applications, ai, github consent)
├── config/approved_ai_models.yaml   ← רשימה לבנה של מודלי Gemini מותרים
└── scripts/                   ← E2E מבודד, מדידת latency
```

---

## 4. הארכיטקטורה (שאלות הגנה צפויות)

### MVC
- **Model**: `backend/app/models/`, טבלאות SQLAlchemy.
- **View**: ה-React ב-`frontend/`, שמקבל JSON מה-API.
- **Controller**: `backend/app/controllers/`. הם דקים: מקבלים בקשה, בודקים הרשאה, קוראים ל-Command או ל-Query ומחזירים JSON.

### CQRS
- `commands/base.py` מגדיר מחלקת `Command` עם `execute()`. כל פעולה שמשנה מצב היא Command
  (למשל `SubmitApplication`, `UpdateApplicationStatus`), והיא מוסיפה גם Domain Event.
- `queries/base.py` מגדיר מחלקת `Query` עם `execute()`. Queries **רק קוראים** (למשל `GetRecruitmentDashboard`).
- דוגמה לזרימה: `POST /recruiter/applications/<id>/status` → controller → `UpdateApplicationStatusCommand` → עדכון הטבלה + `append_event("ApplicationAccepted")`.

### Event Sourcing (חלקי, חשוב לדעת להסביר!)
- `events/store.py` → `append_event()` כותב לטבלה `domain_events`: סוג אירוע, aggregate, payload ו-`aggregate_version` עולה.
- אירועים: `UserRegistered`, `JobCreated`, `JobClosed`, `CvStored`, `ApplicationSubmitted`, `EvaluationRequested`, `AIEvaluationCompleted`, `ApplicationAccepted`/`Rejected` ועוד (כ-20 סוגים).
- **אבל**: המצב הנוכחי נשמר בטבלאות רגילות, ואין replay שבונה מצב מהאירועים. זה **Event Log**, לא Event Sourcing מלא. כך כתוב גם בקוד וב-SPEC §11.

### תהליך סוכן ה-AI (end-to-end)
1. מועמד מגיש מועמדות → Flask יוצר שורת `ai_evaluations` בסטטוס `pending`. **Flask לא קורא למודל.**
2. `python -m agent.worker` (Process נפרד) סוקר את ה-DB, תופס הערכה (`claim`) ומסמן `processing`.
3. ה-worker מחלק את קו"ח ל-chunks, יוצר embeddings ושומר ב-pgvector.
4. ה-Deep Agent מקבל 3–4 כלים:
   - `retrieve_cv_evidence`: **RAG**, חיפוש סמנטי בקו"ח מול דרישות המשרה.
   - `search_professional_context`: **Tavily**, חיפוש על הטכנולוגיות של המשרה, לא על אנשים.
   - `get_github_portfolio` + `inspect_github_repository`: **כלי MCP**, רק אם המועמד נתן הסכמה.
5. הסוכן מחזיר JSON: `score`, `summary`, `strengths`, `gaps`, `evidence`. התוצאה נשמרת ונכתב `AIEvaluationCompleted`.
6. המגייס רואה את ההערכה ומחליט: accept או reject.

מנגנוני בטיחות: תקציב קריאות לכל הערכה (`run_budget.py`), `recursion_limit=11`, רשימה לבנה של מודלים, reclaim של הערכות תקועות, ו-`AI_USE_FAKES=1` להרצה בלי API.

### הרשאות
חשבון אחד, ו-Candidate/Recruiter הם **מצב סשן** שנבחר בהתחברות. ההרשאה נבדקת בשרת:
401 למשתמש לא מחובר, 403 למצב שגוי, 404 למשאב שאינו שלך, 409 להחלטה כפולה.

---

## 5. בדיקת עמידה בדרישות המרצה

סימון: ✅ עומד | ⚠️ עומד חלקית / תלוי בפרשנות | ❌ לא עומד

### דרישות פונקציונליות

| # | דרישה | מצב | איפה / הערה |
| --- | --- | --- | --- |
| 1 | נושא | ✅ | גיוס עובדים (בדיוק הדוגמה של המרצה) |
| 2 | ניהול משתמשים + אוטנטיקציה | ✅ | `controllers/auth.py`, `auth/passwords.py`, Register/Login |
| 3 | שני סוגי משתמשים לפחות | ⚠️ | Candidate ו-Recruiter קיימים, אבל כ**מצבי סשן** של אותו חשבון ולא כסוגי חשבון. צריך להסביר שזו בחירה מכוונת ושההרשאות נאכפות בשרת |
| 4.1 | חיפוש נתונים | ✅ | חיפוש + פילטרים ב-`CandidateJobsPage`, `RecruiterDashboardPage` |
| 4.2 | הצגת פרטים | ✅ | `CandidateJobDetailPage`, `RecruiterApplicationDetailPage` |
| 4.3 | טבלה | ✅ | `<table>` בדשבורד, ברשימת המועמדים ובמועמדויות שלי |
| 4.4 | דשבורד: סטטוס משרות + מספר נרשמים | ✅ | `GET /recruiter/dashboard`, `applicant_count` |
| 4.5 | הזנת נתונים | ✅ | יצירת משרה, העלאת קו"ח, הגשת מועמדות |
| 5 | סוכן AI ב-Process עצמאי + חיפוש אינטרנט + RAG | ✅ | `agent/worker.py` + Tavily + pgvector |

### דרישות לא-פונקציונליות

| # | דרישה | מצב | איפה / הערה |
| --- | --- | --- | --- |
| 1 | מסמכי MD מסודרים | ✅ | SPEC, ARCHITECTURE, FEATURES, TESTS, TASKS, README |
| 2 | Skill מ-skills.sh | ✅ | `tdd` מ-`mattpocock/skills`, ב-`.agents/skills/tdd/` + `skills-lock.json` |
| 3 | Skill אחד ו-Rule אחד משלנו | ✅ | `.cursor/skills/recruitment-feature-implementation/`, `.cursor/rules/project-development.mdc` |
| 4 | Flask | ✅ | |
| 5 | DB בענן | ✅ | Supabase (somee.com היה רק "לדוגמה") |
| 6 | קו"ח ב-DB וקטורי + חיפוש סמנטי להתאמה | ⚠️ | יש embeddings ב-pgvector ו-RAG של המועמד מול המשרה. **אין** מסך שבו מגייס מחפש סמנטית בין כל המועמדים. אם ישאלו, החיפוש הסמנטי מתבצע בתוך הסוכן |
| 7 | CQRS/MVC | ✅ | `commands/` + `queries/` + `controllers/` |
| 8 | Event Sourcing | ⚠️ | יומן אירועים append-only **בלי replay**. החלק החלש ביותר, ולכן כדאי להכין תשובה (ראו §6) |
| 9 | שירותים חיצוניים דרך MCP (כמו Tavily / Gmail MCP) | ⚠️/❌ | **Tavily נקרא ישירות דרך ה-SDK, לא דרך MCP**. רק GitHub עובר דרך MCP. אין Gmail |
| 10 | שני Tools ב-MCP Studio | ⚠️ | שני Tools קיימים (`get_github_portfolio`, `inspect_github_repository`), אבל נבנו עם FastMCP ולא עם "MCP Studio" |
| 11 | סוכן Deep Agent + RAG + Tavily | ✅ | `create_deep_agent` עם שלושת סוגי הכלים |
| 12 | GitHub Repo | ✅ | |

### הערות נוספות מהמסמך
| הערה | מצב |
| --- | --- |
| UX/UI מקצועי | ✅ כנראה. יש AppShell, badges, פילטרים וטבלאות. כדאי לעבור על המסכים לפני ההגנה |
| להכיר את הקוד, במיוחד את התבניות | ראו §4 |
| הגשה בזוגות/שלשות | ב-git log מופיעים 3 כותבים |

### מה עוד פתוח לפי `TASKS.md`
- Phase 16: מסע משתמש חי מלא (E2E בדפדפן) **לא בוצע**.
- Phase 17: התקנה נקייה + הדגמה.
- מיגרציה `007` (הסכמת GitHub) **אולי לא הוחלה** על Supabase. צריך לוודא, אחרת מסך קו"ח יקרוס.

---

## 6. תשובות מוכנות לנקודות החלשות

- **"זה לא Event Sourcing אמיתי"**: נכון, זה Event Log. כל שינוי מצב משמעותי נרשם כאירוע immutable עם גרסה עולה לכל aggregate, כך שיש audit trail מלא ואפשר להוסיף replay בעתיד. בחרנו לשמור את המצב בטבלאות כדי שהשאילתות (צד ה-Query ב-CQRS) יהיו פשוטות ומהירות.
- **"Tavily לא דרך MCP"**: Tavily נקרא כ-tool של ה-Deep Agent דרך ה-SDK הרשמי. MCP מומש בשביל כלי GitHub: שרת FastMCP + לקוח MCP אמיתי שה-worker קורא לו ב-`tools/call`.
- **"MCP Studio"**: השתמשנו ב-SDK הרשמי של MCP (FastMCP). אפשר לבדוק את השרת עם MCP Inspector: `python -m agent.mcp`.
- **"שני סוגי משתמשים"**: שני תפקידים עם הרשאות שונות שנאכפות בשרת לפי `mode` בסשן. אדם יכול להיות גם מועמד וגם מגייס, כמו בלינקדאין.

---

## 7. בדיקת סביבה (env) והרצה על המחשב הזה

### משתני סביבה ב-`.env` ✅
כל המשתנים **ההכרחיים** מוגדרים עם ערך:

| משתנה | מצב |
| --- | --- |
| `DATABASE_URL` | ✅ מוגדר (Supabase, אזור `ap-northeast-1`) |
| `SECRET_KEY` | ✅ |
| `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_RESUMES_BUCKET` | ✅ |
| `GOOGLE_API_KEY` | ✅ |
| `GEMINI_CHAT_MODEL` = `gemini-3.8-flash` | ✅ מופיע ב-`approved_ai_models.yaml` |
| `GEMINI_CHAT_FALLBACK_MODELS` | ✅ שני המודלים מאושרים ברשימה |
| `GEMINI_EMBEDDING_MODEL`, `GEMINI_EMBEDDING_DIMENSIONS` | ✅ |
| `TAVILY_API_KEY` | ✅ |
| `GROQ_API_KEY` | מוגדר אבל **לא בשימוש בקוד**. לא מזיק |
| שאר המשתנים (timeouts, budgets) | חסרים ב-`.env`, אבל יש להם ברירות מחדל בקוד |

⚠️ **שימו לב**: ה-commit האחרון מדבר על "Frankfurt database migration" ומוסיף את `.env.frankfurt` ל-`.gitignore`,
אבל ה-`DATABASE_URL` הנוכחי מצביע על **Tokyo** (`ap-northeast-1`) ואין קובץ `.env.frankfurt` במחשב.
ודאו עם השותף/ה איזה מסד הוא העדכני, כדי שבהגנה לא יוצג מסד ישן או ריק.

### כלים מותקנים במחשב ❌ (זה מה שחסר!)
| דרוש | מצב במחשב |
| --- | --- |
| Python **3.12** | ❌ יש רק Python 3.9.6 של המערכת (הקוד והתלויות דורשים 3.12) |
| Node.js + npm | ❌ לא מותקן |
| `.venv` | ❌ לא קיים |
| `frontend/node_modules` | ❌ לא קיים |
| Homebrew | ✅ קיים, אז אפשר להתקין דרכו |

### מה להריץ כדי להכין את המחשב (macOS)
```bash
# 1. כלים
brew install python@3.12 node

# 2. Backend
cd ~/Desktop/projects/Resume
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. בדיקה שהכול תקין (לא נוגע במסד האמיתי)
python -m pytest backend/tests -q          # מצופה: 316 passed

# 4. Frontend
cd frontend && npm install && cd ..
```

> ה-README כתוב לפקודות Windows (`.\.venv\Scripts\python.exe`). ב-Mac משתמשים ב-`source .venv/bin/activate` ואז `python`.

### הרצת ההדגמה: 3 טרמינלים
```bash
# טרמינל 1 — Flask (פורט 5000)
source .venv/bin/activate && python -m flask --app backend.wsgi run

# טרמינל 2 — Frontend (Vite, מעביר את /api ל-5000)
cd frontend && npm run dev

# טרמינל 3 — סוכן ה-AI
source .venv/bin/activate && python -m agent.worker
# בלי קריאות API אמיתיות:  AI_USE_FAKES=1 python -m agent.worker
```

### רשימת בדיקות לפני ההגנה
- [ ] להתקין Python 3.12 + Node ולהריץ את pytest
- [ ] לוודא איזה `DATABASE_URL` נכון (Tokyo מול Frankfurt)
- [ ] לוודא שמיגרציה 007 הוחלה על המסד (`flask db current`)
- [ ] להריץ פעם אחת מסע מלא: הרשמה → משרה → קו"ח → הגשה → הערכת AI → החלטת מגייס
- [ ] להכין משתמש מגייס ומשתמש מועמד עם נתונים להדגמה (בלי קו"ח אמיתיים, כי Gemini החינמי עלול להשתמש בנתונים)
