import os, json, urllib.request
from dotenv import load_dotenv
load_dotenv(override=True)
KEY=os.getenv("GEMINI_API_KEY",""); MODEL=os.getenv("GEMINI_MODEL","gemini-3.8-flash")
def ask(prompt):
    """Returns parsed JSON from Gemini, or None so the caller uses the fixed fallback."""
    if not KEY: return None
    body={"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"responseMimeType":"application/json"}}
    req=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        json.dumps(body).encode(),{"Content-Type":"application/json","x-goog-api-key":KEY})
    try:
        r=json.load(urllib.request.urlopen(req,timeout=12))
        return json.loads(r["candidates"][0]["content"]["parts"][0]["text"])
    except Exception as ex:
        print("Gemini failed:", ex, ex.read().decode() if hasattr(ex, "read") else ""); return None
