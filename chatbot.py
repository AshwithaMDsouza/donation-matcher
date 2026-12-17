import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
import db
from matcher import CATEGORIES, run_matching

# ---------- intent classifier (trained at startup on small example set) ----------
TRAIN = {
    "greet": ["hi", "hello", "hey there", "good morning", "good evening"],
    "donate": ["i want to donate", "i have clothes to give", "donate food", "i have spare blankets",
               "i want to give books", "i would like to donate rice", "we have extra notebooks"],
    "need": ["we need blankets", "our ngo requires food", "request books for children",
             "we are looking for clothes", "need stationery", "we require rice urgently"],
    "status": ["show my donations", "what is the status of my request", "my matches",
               "check status", "what happened to my donation"],
    "available": ["what donations are available", "show available items", "how many donations are there",
                  "list donations", "what is available"],
    "how": ["how does this work", "how to donate", "what is the process", "how does matching work",
            "help", "what can you do", "explain the platform"],
    "bye": ["bye", "thanks", "thank you", "goodbye", "see you"],
}
_X = [s for v in TRAIN.values() for s in v]
_y = [k for k, v in TRAIN.items() for _ in v]
MODEL = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000)).fit(_X, _y)

CAT_WORDS = {
    "Food": ["food", "rice", "meal", "meals", "vegetable", "vegetables", "grocery", "groceries", "wheat", "dal", "bread"],
    "Clothes": ["cloth", "clothes", "shirt", "shirts", "jacket", "jackets", "saree", "sarees", "pants", "sweater", "sweaters", "uniform", "uniforms"],
    "Blankets": ["blanket", "blankets", "bedsheet", "bedsheets", "quilt", "quilts"],
    "Books": ["book", "books", "textbook", "textbooks", "novel", "novels"],
    "Stationery": ["pen", "pens", "notebook", "notebooks", "pencil", "pencils", "stationery", "bag", "bags"],
}
ORDER = {"donate": ["category", "item", "quantity"], "need": ["category", "item", "quantity", "urgency"]}
PROMPTS = {
    "category": "What category is it? (Food, Clothes, Blankets, Books, Stationery, Other)",
    "item": "Which item exactly? (e.g. rice, winter jackets)",
    "quantity": "How many units (or kg)?",
    "urgency": "How urgent is it? (low / medium / high)",
}
SESS = {}  # session_id -> {"intent", "slots", "ask"}


def predict(text):
    low = text.lower()
    if "?" not in low and not re.search(r"\b(how|what|which|why)\b", low):
        if re.search(r"\b(need|require|requires|looking for|request)\b", low):
            return "need"
        if re.search(r"\b(donate|giving|give|spare|extra)\b", low):
            return "donate"
    p = MODEL.predict_proba([low])[0]
    return MODEL.classes_[p.argmax()] if p.max() >= 0.25 else "unknown"


def find_category(text):
    for tok in re.findall(r"[a-z]+", text.lower()):
        for cat, words in CAT_WORDS.items():
            if tok in words:
                return cat, tok
    return None, None


def fill(s, text):
    sl, ask = s["slots"], s.get("ask")
    cat, word = find_category(text)
    nums = re.findall(r"(?<![-\d])\d+", text)

if nums and "quantity" not in sl and ask != "urgency":
    quantity = int(nums[0])

    if quantity > 0:
        sl["quantity"] = quantity
    if cat and "category" not in sl:
        sl["category"] = cat
        if word and "item" not in sl:
            sl["item"] = word
    elif ask == "category" and "category" not in sl:
        named = next((c for c in CATEGORIES if c.lower() == text.strip().lower()), "Other")
        sl["category"] = named
        if named == "Other" and "item" not in sl:
            sl["item"] = text.strip()[:60]
    if nums and "quantity" not in sl and ask != "urgency":
        sl["quantity"] = int(nums[0])
    if ask == "item" and "item" not in sl and not text.strip().isdigit():
        sl["item"] = text.strip()[:60]
    if ask == "urgency" and "urgency" not in sl:
        low = text.lower()
        sl["urgency"] = 3 if any(w in low for w in ("high", "urgent", "critical", "3")) \
            else 1 if any(w in low for w in ("low", "1")) else 2


def next_step(s, user):
    """Return (reply, finished)."""
    for k in ORDER[s["intent"]]:
        if k not in s["slots"]:
            s["ask"] = k
            return PROMPTS[k], False
    sl = s["slots"]
    if s["intent"] == "donate":
        db.add_donation(user["id"], sl["category"], sl["item"], sl["quantity"])
        what = f"donation of {sl['quantity']} x {sl['item']}"
    else:
        db.add_request(user["id"], sl["category"], sl["item"], sl["quantity"], sl["urgency"])
        what = f"request for {sl['quantity']} x {sl['item']}"
    n = run_matching()
    return (f"Saved your {what}. The matching engine found {n} new suggestion(s) "
            f"- check the Matches tab to confirm."), True


def reply(sid, user, text):
    text = (text or "").strip()
    if not text:
        return "Please type a message."
    if text.lower() in ("cancel", "reset"):
        SESS.pop(sid, None)
        return "Okay, cancelled. How else can I help?"

    s = SESS.get(sid)
    if s and s.get("intent") in ORDER:          # continue guided flow
        fill(s, text)
        msg, done = next_step(s, user)
        if done:
            SESS.pop(sid, None)
        return msg

    intent = predict(text)
    if intent in ORDER:
        if not user:
            return "Please register or log in first (Account tab)."
        role = "donor" if intent == "donate" else "recipient"
        if user["role"] != role:
            return f"Only {role} accounts can do that."
        s = SESS[sid] = {"intent": intent, "slots": {}, "ask": None}
        fill(s, text)
        msg, done = next_step(s, user)
        if done:
            SESS.pop(sid, None)
        return msg

    if intent == "greet":
        return "Hello! I can help you donate items, post a requirement, or check status. Try: 'I want to donate 20 blankets'."
    if intent == "bye":
        return "You're welcome! Thank you for helping your community."
    if intent == "how":
        return ("Donors list items, recipient organisations list needs. The system scores every donor/recipient pair "
                "using item similarity, quantity, distance and urgency, then suggests matches. You or the admin confirm, "
                "and both sides get notified automatically.")
    if intent == "available":
        d = db.q("SELECT category, COUNT(*) n, SUM(remaining) u FROM donations WHERE remaining>0 GROUP BY category")
        r = db.q("SELECT category, COUNT(*) n, SUM(remaining) u FROM requests WHERE remaining>0 GROUP BY category")
        fmt = lambda rows: ", ".join(f"{x['category']}: {x['n']} ({x['u']} units)" for x in rows) or "none"
        return f"Available donations - {fmt(d)}.\nOpen requests - {fmt(r)}."
    if intent == "status":
        if not user:
            return "Please log in first so I can look up your records."
        if user["role"] == "donor":
            rows = db.q("SELECT item, remaining, quantity, status FROM donations WHERE user_id=?", (user["id"],))
            return "\n".join(f"{x['item']}: {x['remaining']}/{x['quantity']} left ({x['status']})" for x in rows) or "You have no donations yet."
        rows = db.q("SELECT item, remaining, quantity, status FROM requests WHERE user_id=?", (user["id"],))
        return "\n".join(f"{x['item']}: {x['remaining']}/{x['quantity']} still needed ({x['status']})" for x in rows) or "You have no requests yet."
    return "Sorry, I didn't get that. Try 'I want to donate 20 blankets', 'we need rice', or 'what is available?'."
