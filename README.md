# BDM Visit Helper
A field-visit tool for an iPhone distributor's 12 BDMs. It tells a BDM which shop to visit and why, guides the conversation, records what was agreed, and shows the admin what happened.

**Live demo:** https://bdm-visit-helper.onrender.com

## Run it
Docker: `docker compose up --build`, then open http://localhost:8000

Without Docker (Python 3.12, Node 22):
```
cd web && npm install && npm run build && cd ..
pip install -r requirements.txt
uvicorn app:app --port 8000
```
Admin login: `admin123` locally. Set `ADMIN_PASSWORD` on any public host.

AI is optional. Copy `.env.example` to `.env` and set `GEMINI_API_KEY` (Docker reads it; without Docker add `--env-file .env`). Without a working key the app uses standard questions and a template summary.

## System flow
1. BDM picks their name and sees 6 shops in their town, each with a reason.
2. Opens a shop: owner, type, status, credit days, monthly units, last remark and promise.
3. Starts the visit: time and location are recorded.
4. Answers up to 5 questions (AI or standard), says if the last promise was kept, picks the blocker (including Other).
5. Records promise and date, next order, amount due and paid (Cash, or UPI with reference), and an overall summary.
6. If far from the shop, gives a reason. The visit is not blocked.
7. Ends the visit: a meeting summary and a QR appear.
8. Owner scans, checks order, promise and payment, then confirms or disputes (10 minutes, one use).
9. Admin sees completion and each BDM's visits, downloads Excel, saves a BDM report as PDF, and assigns existing shops by upload.

## How priority works (fixed rules, not AI)
"Usual" is the February to June average units.

| Situation | Score |
|---|---|
| Gone quiet: nothing in June or July | usual + 5 |
| Slipping: July below 70% of usual | units lost + 3 |
| Growing: July above 130% of usual | 3 |
| Steady | 1 |
| Never billed | 0 |

Plus days since last visit / 10 (maximum 6), plus 2 if within 1 km of a shop already picked. Admin tasks are picked first. Chosen shops are then ordered by shortest straight-line route.

## Data
The supplied CSVs are cleaned when loaded (`clean.py`): town spellings, date formats, blank type/status, blank or all-capital names. Originals are not edited. `python clean.py` writes cleaned copies and prints counts. New visits and tasks are stored in SQLite.

## Assumptions
- "Today" for ranking is 1 August 2026, because the data ends in July.
- A BDM covers the shops in their territory town.
- No checklist was supplied, so questions were written for this build.
- No dues file was supplied: opening due is the July bill for shops with credit days. It is editable and labelled as assumed.
- Daily target is 6 shops per BDM.

## Limits
- BDM screens have no login.
- GPS can be faked, and a BDM could scan the QR with a second phone. These are evidence, not proof.
- "Promise kept" is self-reported and does not affect the score.
- UPI payments are recorded, not processed.
- Assigned shops are not checked against the BDM's town. New shops cannot be uploaded.
- SQLite on a free host can be erased on restart.

## Left out on purpose
Recording conversations (consent and trust), road routing, offline mode, blocking visits on GPS (honest BDMs could be stuck: 108 shops have no coordinates).

## Next
BDM login, send the owner link to a registered number, check promises against billing, shop upload, Tamil, a hosted database.

## Hosting
Deployed on Render's free plan. It sleeps when idle, so the first load can take about a minute. Saved visits reset when it sleeps or restarts.

## Planned owner verification (not built yet)
- A password for each owner to confirm a visit.
- The confirmation link sent to the owner's registered phone number.
- A fixed QR sticker at each counter for shops that share a wall.

## Editing
- No screen to edit or delete tasks. A new upload replaces that BDM's task list.
- Completed visits are locked.
- Planned: task editing, and visit corrections with change history.

