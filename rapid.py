# ===================================================
# RAPID AI BACKEND (Flask + OpenAI + SearchAPI.io)
# Jarvis-style brain for the web UI
# ===================================================

from flask import Flask, request, jsonify
from flask_cors import CORS
from openai import OpenAI
import requests, datetime, re, os

# ====== 🔑 API KEYS (REPLACE THESE) ======
OPENAI_API_KEY = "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"
SEARCHAPI_KEY  = "P78VCLF49WaUvmDsLVkeTKoo"

# ====== Setup ======
client = OpenAI(api_key=OPENAI_API_KEY)
app = Flask(__name__)
CORS(app)

# ====== Helpers ======
def as_time():
    return datetime.datetime.now().strftime("%I:%M %p")

def as_date():
    return datetime.date.today().strftime("%B %d, %Y")

def is_searchy(q: str) -> bool:
    return bool(re.search(r"\b(search|google|find|news|who|what|when|where|why|how)\b", q, re.I))

# ====== Google Search via SearchAPI.io ======
def search_google(query: str, k: int = 4) -> str:
    try:
        url = "https://www.searchapi.io/api/v1/search"
        headers = {"Authorization": f"Bearer {SEARCHAPI_KEY}"}
        params  = {"q": query, "engine": "google"}
        r = requests.get(url, headers=headers, params=params, timeout=15)
        data = r.json()

        if not data or "organic_results" not in data or not data["organic_results"]:
            return "No search results found."

        lines = []
        for i, it in enumerate(data["organic_results"][:k], 1):
            title = it.get("title","").strip()
            link  = it.get("link","").strip()
            snippet = it.get("snippet","").strip()
            lines.append(f"{i}. {title}\n   {link}\n   {snippet}")
        return "Top results:\n" + "\n\n".join(lines)
    except Exception as e:
        return f"Search error: {e}"

# ====== OpenAI Brain ======
SYS = (
    "You are Rapid, a bilingual (Hindi+English) voice assistant by Adarsh Tripathi. "
    "Be brief for speech, friendly, and actionable. If user asks for steps or lists, use short bullets."
)
def think(prompt: str, history=None) -> str:
    msgs = [{"role":"system","content":SYS}]
    if history:
        msgs += history[-8:]  # small context
    msgs.append({"role":"user","content":prompt})

    try:
        res = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=msgs,
            temperature=0.6
        )
        return res.choices[0].message.content.strip()
    except Exception as e:
        return f"AI error: {e}"

# ====== Simple intent router ======
def route(query: str, history=None) -> str:
    q = query.strip()

    # utilities
    if re.search(r"\btime\b", q, re.I): return f"Time is {as_time()}."
    if re.search(r"\bdate|today\b", q, re.I): return f"Today is {as_date()}."

    # search
    if is_searchy(q):
        return search_google(q)

    # normal AI
    return think(q, history)

# ====== Session memory (simple, per-process) ======
CHAT_MEMORY = []  # [{role, content}, ...]

@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json(force=True)
    query = data.get("query","").strip()
    if not query:
        return jsonify({"response":"Please say something."})

    # update memory
    CHAT_MEMORY.append({"role":"user","content":query})
    reply = route(query, CHAT_MEMORY)
    CHAT_MEMORY.append({"role":"assistant","content":reply})

    return jsonify({"response": reply})

@app.route("/health")
def health():
    return jsonify({"ok": True})

if __name__ == "__main__":
    # Don’t expose publicly with these keys; local dev only.
    app.run(port=5000, debug=True)
