import os, json, urllib.request
try:
    from dotenv import load_dotenv; load_dotenv(override=True)
except ImportError: pass
KEY=os.getenv("GEMINI_API_KEY","").strip().strip("\"'"); MODEL=os.getenv("GEMINI_MODEL","").strip() or "gemini-3.5-flash-lite"
LAST_ERROR=""
def ask(prompt):
    """Returns parsed JSON from Gemini, or None so the caller uses the fixed fallback."""
    global LAST_ERROR
    if not KEY: LAST_ERROR="GEMINI_API_KEY is empty"; return None
    body={"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"responseMimeType":"application/json"}}
    req=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        json.dumps(body).encode(),{"Content-Type":"application/json","x-goog-api-key":KEY})
    try:
        r=json.load(urllib.request.urlopen(req,timeout=25))
        out=json.loads(r["candidates"][0]["content"]["parts"][0]["text"]); LAST_ERROR=""; return out
    except Exception as ex:
        LAST_ERROR=f"{ex} {ex.read().decode()[:400] if hasattr(ex,'read') else ''}"
        print("Gemini failed:",LAST_ERROR,flush=True); return None
