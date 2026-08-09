# Resume Screener — Portfolio Polish Ideas

## What's Already Good
- Two-stage LLM pipeline is genuinely clever and worth showcasing
- FastAPI + SQLite + Gemini is a clean, modern stack
- Stats dashboard with animated counters looks nice
- Structured output with Pydantic schemas is solid engineering

---

## High Impact (would noticeably impress a reviewer)

### 1. Batch Upload (Multiple Resumes at Once)
Right now you can only screen one resume at a time. For a *screener*, the core use case is comparing multiple candidates against one JD. Add a multi-file input and rank them in a leaderboard table.

**Backend**: loop already exists (`batch_score_resumes`), just needs a `/batch-upload` endpoint.  
**Frontend**: drag-and-drop multi-file zone + ranked comparison table.

### 2. Export to CSV / PDF Report
After screening, let the recruiter download a ranked CSV of all candidates with scores, skills, and justifications. This makes the tool feel production-ready and is a common real-world requirement.

**~20 lines of Python** using `csv` stdlib or `reportlab`.

### 3. JD Persistence / Session Memory
Every time you submit a resume you have to re-paste the JD. Store the last used JD in `localStorage` and auto-populate it. Small UX win, big quality-of-life improvement.

### 4. Seniority & Work History in the Result Card
The Stage 1 extractor now returns `seniority_level`, `work_history_summary`, and `projects_summary` — but the frontend doesn't show them. Surface these in the result card. Cheap change, makes the pipeline feel more powerful.

---

## Medium Impact (polish and credibility)

### 5. Fix the `alert()` Error Handling
`alert('Error: ' + error.message)` is jarring and unprofessional. Replace with an inline error toast/banner in the UI.

### 6. Drag-and-Drop File Upload
The file inputs are plain `<input type="file">`. A drag-and-drop zone with a file preview is standard in modern apps and stands out visually.

### 7. Score Threshold Visualisation
Add a visual bar or gauge to the score badge — not just a number. Even a simple progress bar coloured green/amber/red communicates the score at a glance.

### 8. `/health` Endpoint
Add a `GET /health` that returns API status and model names in use. Standard in any production API and shows awareness of operational concerns.

### 9. Timestamps on Resumes
The `Resume` DB model has no `created_at` field. Adding one lets you show "screened 5 minutes ago" in the candidate list and sort by recency.

---

## Lower Impact (but shows thoroughness)

### 10. Warning about `thought_signature` / Gemini SDK
The logs show repeated `Warning: there are non-text parts in the response: ['thought_signature']`. This can be suppressed by handling the response via `response.candidates[0].content.parts` instead of `response.text`. Keeps logs clean.

### 11. README Demo GIF
Add a short animated GIF or video of the full flow (upload → analysis → shortlist) directly in the README. GitHub renders these inline and makes the project look active.

### 12. Test Coverage
Add at least a few `pytest` tests for `resume_parser.py` (the regex functions are easily unit testable). Shows engineering discipline.

---

## Suggested Priority Order

| # | Feature | Effort | Impact | Status |
|---|---|---|---|---|
| 1 | Batch upload + ranked leaderboard | Medium | ⭐⭐⭐⭐⭐ | ✅ Completed |
| 2 | Show seniority/work history in result card | Low | ⭐⭐⭐⭐ | ✅ Completed |
| 3 | JD persistence in localStorage | Low | ⭐⭐⭐⭐ | ✅ Completed |
| 4 | Export CSV | Low | ⭐⭐⭐⭐ | ✅ Completed |
| 5 | Replace alert() with toast errors | Low | ⭐⭐⭐ | ✅ Completed |
| 6 | Score progress bar | Low | ⭐⭐⭐ | ✅ Completed |
| 7 | Drag-and-drop upload | Medium | ⭐⭐⭐ | ✅ Completed |
| 8 | Timestamps + /health endpoint | Low | ⭐⭐ | ✅ Completed |
| 9 | Suppress thought_signature warning | Low | ⭐⭐ | In Progress |
| 10 | README demo GIF | Low | ⭐⭐ | Next |
| 11 | pytest unit tests | Medium | ⭐⭐ | In Progress |
