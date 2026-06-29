# OraSpark Exam Simulator — Web App

Flask web application with two interfaces:
- **Admin** — password-protected, upload PDF and configure exams
- **Student** — opens a unique exam link, takes the exam, sees the result

## How to run

```bash
# from the project root
cd web
python app.py
```

Server starts at <http://127.0.0.1:5000>

Admin login: <http://127.0.0.1:5000/admin/login>
Default password: `oraspark2026` (override with env var `ORASPARK_ADMIN_PASSWORD`)

## Admin workflow

1. Log in at `/admin/login`
2. Click **Create new exam**, fill in:
   - Exam name (e.g. "CSM Practice Exam")
   - PDF file (questions in the supported format)
   - Time limit, pass mark, number of questions
   - Optional: list of allowed candidate names (one per line) — empty = open access
3. Each exam gets a unique shareable URL (e.g. `http://yourhost/exam/AbCdEf...`)
4. Share that URL with your candidates
5. Watch the **Attempts** table on the exam detail page to see live results

## Student workflow

1. Open the exam link the instructor sent
2. Enter your full name (must match the allowed list if one was set)
3. Click **Start Exam** — the timer begins
4. Answer questions, navigate with Previous/Next, click **Submit Exam** when done
5. See your score, pass/fail verdict, and a full review with correct vs your answers

## Files

- `app.py` — Flask routes, SQLite DB, session handling
- `parser.py` — PDF question parser (reused from the desktop version)
- `templates/` — Jinja2 HTML templates
- `static/style.css` — OraSpark-branded styling
- `uploads/` — uploaded PDFs (auto-created)
- `exams.db` — SQLite database (auto-created on first run)

## Environment variables

| Variable | Default | Description |
|---|---|---|
| `ORASPARK_ADMIN_PASSWORD` | `oraspark2026` | Admin password |
| `ORASPARK_SECRET` | random per startup | Flask session secret (set in production) |

## Logo

The app looks for `oraspark_logo.png` in `web/static/` first, then in the parent project folder. Save the logo at either location and it will appear in the header automatically.

## Access control summary

- Each exam has a random URL token — only people with the link can see it
- Optional whitelist of allowed candidate names per exam
- Admin area is behind password login
- One attempt per session (refreshing after submit shows the result page)
