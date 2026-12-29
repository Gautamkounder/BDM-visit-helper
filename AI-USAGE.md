# AI usage
## Tools
| Tool | What I had it do |
|---|---|
| Claude | Read the task email, profile the four CSVs, discuss the design, write most of the Angular and FastAPI code, run tests in its own environment, draft the documents |
| Google Gemini API (inside the app) | Write visit questions in simple English and summarise each visit |

## Where the AI was wrong, and how I caught it
**The owner confirmation could be done by the BDM.** Claude's first version put an "Open owner page" link on the BDM's own screen, so a BDM could confirm a visit without the owner. I noticed the owner page opening on my screen while testing and asked why. The link now shows only on localhost for testing; on a deployed site the owner has to scan the QR. A second phone can still get around this.

## Other mistakes
- A pinned library did not install on my older Python. The install error showed it, and I moved to Python 3.12.
- The design said unkept promises would raise a shop's priority, but the code never did this. It is listed under limits.
- The chosen Gemini model timed out on the live site. The /api/ai-test check showed it, and I switched to gemini-3.5-flash-lite.
