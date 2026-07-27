# placement-app
# Placement Drive & Application Tracker

A small full-stack prototype for a college placement cell: track which
companies are visiting, which students applied where, and what stage each
application is at (Applied → Shortlisted → Interview → Offered/Rejected) —
all in one place instead of scattered paper lists.

It also includes two AI-flavoured features:

- **Resume ↔ JD matching (RAG)** — ranks students against a company's job
  description using retrieval (TF-IDF + cosine similarity) and explains
  *why* each match scored the way it did.
- **Ask the placement bot** — a small rule-based FAQ bot that understands
  plain English *and* Tamil-English ("Tanglish") mixed phrasing, and
  politely refuses instead of guessing when it doesn't know something.

---

## 1. Project structure

```
placement-app/
├── backend/
│   ├── main.py            FastAPI app — all HTTP endpoints
│   ├── models.py           Data models (Student, Company, Application) + in-memory store
│   ├── rag_engine.py       Resume-to-JD matching (retrieval + explanation)
│   ├── faq_bot.py          Rule-based FAQ bot (Tanglish-aware, refuses politely)
│   └── requirements.txt    Python dependencies
└── frontend/
    └── index.html          Single-page UI — no build step, no npm install
```

There is no database — data lives in memory in the backend process and
resets whenever the server restarts. This is intentional for a fast
prototype; see [Section 8](#8-moving-beyond-the-prototype) for how to add
persistence.

---

## 2. Requirements

- **Python 3.9 or newer** (`python --version` or `python3 --version` to check)
- **pip** (comes with Python)
- A modern browser (Chrome, Edge, Firefox, Safari) — no other frontend
  tooling needed

---

## 3. Setup and running

### macOS / Linux (bash or zsh)

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Windows (PowerShell)

```powershell
cd backend
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

> If activation is blocked with an execution-policy error, run this once
> (no admin rights needed) and try again:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
> ```

### Windows (Command Prompt / cmd.exe)

```cmd
cd backend
python -m venv venv
venv\Scripts\activate.bat
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Once running, you should see:

```
Uvicorn running on http://127.0.0.1:8000
```

Leave this terminal open — it's your live backend. You can verify it
directly by opening **http://localhost:8000/docs**, which is FastAPI's
auto-generated interactive API explorer.

### Start the frontend

No install step needed. Just open the file directly:

```
frontend/index.html
```

Double-click it, or `File → Open` in your browser. It talks to
`http://localhost:8000` (already wired into the JavaScript), so as long as
the backend terminal from above is running, everything will load live data.

---

## 4. Using the app

| Tab | What it does |
|---|---|
| **Dashboard** | Summary stats: companies visiting, applications logged, shortlisted-or-further count, offers made, and overall placement rate |
| **Students** | Add a student with a name, roll number, branch, and a free-text resume/skills summary (used later for matching) |
| **Companies** | Add a company with role, CTC, application deadline, and a job description (used as the matching query) |
| **Match (RAG)** | Pick a company, click "Find best-fit students" — see ranked candidates with a match-score bar and the actual overlapping skill keywords |
| **Ask** | Type a question, or click one of the three example buttons (English / Tanglish / Out of scope) to see the FAQ bot respond |

A few companies and students are pre-seeded so the app is demoable
immediately without any manual data entry.

---

## 5. How the RAG matching works

File: `backend/rag_engine.py`

This is a small, transparent Retrieval-Augmented pipeline:

1. **Retrieve** — every student's resume text is indexed with a TF-IDF
   vectorizer. The company's job description is treated as the *query*,
   and cosine similarity ranks every resume against it.
2. **Augment** — the specific words that appear in *both* the resume and
   the JD are pulled out as grounding evidence (e.g. `fastapi`, `docker`,
   `postgresql`).
3. **Generate** — a one-line explanation is composed from that evidence,
   e.g. *"Ananya Rao matches on fastapi, docker, postgresql (62% overlap
   with the JD)."*

No external model download is required — this runs fully offline, which
is why it starts instantly with no API keys or setup. There's an optional
hook (`call_claude_for_explanation`) that will use the Anthropic API for a
more naturally-worded explanation *if* you set an `ANTHROPIC_API_KEY`
environment variable — otherwise the template-based explanation is used
automatically, so the app works out of the box either way.

---

## 6. How the FAQ bot works

File: `backend/faq_bot.py`

This is deliberately a rule-based keyword/intent matcher rather than an
LLM call, which makes its behaviour easy to test and demonstrate:

**Understands mixed Tamil-English ("Tanglish") phrasing.**
The same intent (e.g. asking about a deadline) is triggered by both:
- *"What is the deadline for Veridian Systems?"* (English)
- *"Veridian Systems ku last date eppo?"* (Tanglish — `ku` = "for", `eppo` = "when")

Both route to the same `deadline` intent and return the identical answer.

**Refuses politely instead of guessing.**
If a question doesn't match any known intent's keywords at all — e.g.
*"Can you write my resignation letter?"* — the bot responds:

> *"I'm not confident about that one -- please check with the placement
> office directly so you get the correct answer."*

instead of fabricating an answer.

**Supported intents** (each with English + Tanglish keyword variants):
| Intent | Example question |
|---|---|
| `deadline` | "When is the deadline for Cascade Networks?" |
| `ctc` | "What's the package for Veridian Systems?" |
| `company_count` | "How many companies are visiting?" |

To add a new intent, add an entry to the `INTENTS` dict in `faq_bot.py`
with its keyword list, then add a matching `if matched_intent == "..."`
branch in `answer_query`.

---

## 7. API reference

Base URL: `http://localhost:8000`

| Method | Endpoint | Description |
|---|---|---|
| GET | `/students` | List all students |
| POST | `/students` | Add a student — body: `{name, roll, branch, resume_text}` |
| GET | `/companies` | List all companies |
| POST | `/companies` | Add a company — body: `{name, role, ctc, deadline, jd_text}` |
| GET | `/applications` | List all applications |
| POST | `/applications` | Log an application — body: `{student_id, company_id, status}` |
| PATCH | `/applications/{id}` | Update an application's status — body: `{status}` |
| GET | `/match/{company_id}` | RAG-ranked students for a company's JD |
| GET | `/dashboard` | Summary stats used by the Dashboard tab |
| POST | `/ask` | FAQ bot — body: `{query}` |

Full interactive documentation (try requests directly in the browser) is
available at **http://localhost:8000/docs** whenever the server is running.

### Example requests (curl)

```bash
# Add a student
curl -X POST http://localhost:8000/students \
  -H "Content-Type: application/json" \
  -d '{"name":"Riya Nair","roll":"CS21B050","branch":"CSE","resume_text":"Python, FastAPI, Docker"}'

# Ask the FAQ bot (Tanglish)
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"query":"Veridian Systems ku last date eppo?"}'
```

---

## 8. Moving beyond the prototype

This is intentionally a fast, in-memory prototype. Natural next steps if
you want to take it further:

- **Persistence** — swap the dict-based store in `models.py` for a real
  database (SQLite for simplicity, PostgreSQL for production). The
  Pydantic model shapes are already close to what an ORM model would look
  like, so this is mostly mechanical.
- **Authentication** — add login for placement-cell staff vs. students, so
  students can only see their own applications.
- **File uploads** — accept actual resume PDFs instead of pasted text, and
  extract text from them before feeding into the matcher.
- **Richer FAQ bot** — swap the keyword matcher for embedding-based intent
  classification, or wire in `call_claude_for_explanation` more broadly for
  free-form questions.
- **Notifications** — email/SMS reminders as a company's deadline
  approaches, using the same data already tracked in `models.py`.

---

## 9. Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| Browser shows a network/CORS error on any tab | The backend isn't running — check the terminal from Section 3 for errors |
| `pip install` fails on `scikit-learn` | Confirm Python is 3.9+; on some systems you may need `pip install --upgrade pip` first |
| `uvicorn: command not found` | The virtual environment isn't activated — re-run the `activate` step for your OS |
| Port 8000 already in use | Run `uvicorn main:app --reload --port 8001` instead, then change `const API = "http://localhost:8000"` near the top of the `<script>` in `index.html` to `8001` |
| PowerShell error `&&' is not a valid statement separator` | Use `;` instead of `&&` in PowerShell, or run each command on its own line |
| Ask tab always says "not confident" | Make sure your question mentions the exact company name as it's stored (case-insensitive substring match) |

---

## 10. License / usage

This is a prototype built for demonstration and coursework purposes. Feel
free to extend, fork, or adapt it for your own placement cell's needs.
