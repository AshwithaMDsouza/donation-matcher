import os
from flask import Flask, jsonify, request
import db
import matcher
import chatbot
import rpa

app = Flask(__name__, static_folder="static", static_url_path="")
db.init()

RPA_KEY = os.getenv("RPA_API_KEY", "change-me")


def err(msg, code=400):
    return jsonify(error=msg), code


def get_user(uid):
    try:
        r = db.q("SELECT * FROM users WHERE id=?", (int(uid),), one=True)
    except (TypeError, ValueError):
        return None
    return dict(r) if r else None


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.get("/api/meta")
def meta():
    return jsonify(cities=list(matcher.CITIES), categories=matcher.CATEGORIES)


# ---------------- accounts ----------------
@app.post("/api/register")
def register():
    d = request.json or {}
    if (d.get("role") not in ("donor", "recipient", "admin") or not d.get("name")
            or not d.get("email") or d.get("city") not in matcher.CITIES):
        return err("Invalid details.")
    email = d["email"].strip().lower()
    if db.q("SELECT 1 FROM users WHERE email=?", (email,), one=True):
        return err("Email already registered. Please log in.", 409)
    uid = db.run("INSERT INTO users(name,role,email,city) VALUES(?,?,?,?)",
                 (d["name"].strip(), d["role"], email, d["city"]))
    return jsonify(get_user(uid))


@app.post("/api/login")
def login():
    email = ((request.json or {}).get("email") or "").strip().lower()
    r = db.q("SELECT * FROM users WHERE email=?", (email,), one=True)
    return jsonify(dict(r)) if r else err("No account with that email.", 404)


# ---------------- donations / requests ----------------
def post_item(kind):
    d = request.json or {}
    u = get_user(d.get("user_id"))
    need_role = "donor" if kind == "donation" else "recipient"
    if not u or u["role"] != need_role:
        return err(f"Only {need_role} accounts can do this.", 403)
    try:
        qty = int(d["quantity"])
        cat = d["category"]
        item = d["item"].strip()
        assert qty > 0 and cat in matcher.CATEGORIES and item
    except Exception:
        return err("Invalid item details.")
    if kind == "donation":
        db.add_donation(u["id"], cat, item, qty)
    else:
        db.add_request(u["id"], cat, item, qty, min(max(int(d.get("urgency", 2)), 1), 3))
    return jsonify(ok=True, new_matches=matcher.run_matching())


app.add_url_rule("/api/donations", "post_donation", lambda: post_item("donation"), methods=["POST"])
app.add_url_rule("/api/requests", "post_request", lambda: post_item("request"), methods=["POST"])


@app.get("/api/donations")
def list_donations():
    rows = db.q("SELECT d.*, u.name AS donor FROM donations d JOIN users u ON u.id=d.user_id ORDER BY d.id DESC")
    return jsonify([dict(r) for r in rows])


@app.get("/api/requests")
def list_requests():
    rows = db.q("SELECT r.*, u.name AS recipient FROM requests r JOIN users u ON u.id=r.user_id ORDER BY r.id DESC")
    return jsonify([dict(r) for r in rows])


# ---------------- matches ----------------
@app.get("/api/matches")
def list_matches():
    u = get_user(request.args.get("user_id"))
    if not u:
        return err("Login required.", 401)
    sql = """SELECT m.id, m.qty, m.score, m.status,
                    d.item AS donation_item, d.city AS donor_city, du.name AS donor,
                    r.item AS request_item, r.urgency, r.city AS recipient_city, ru.name AS recipient
             FROM matches m
             JOIN donations d ON d.id=m.donation_id JOIN requests r ON r.id=m.request_id
             JOIN users du ON du.id=d.user_id JOIN users ru ON ru.id=r.user_id"""
    where, args = "", ()
    if u["role"] == "donor":
        where, args = " WHERE d.user_id=?", (u["id"],)
    elif u["role"] == "recipient":
        where, args = " WHERE r.user_id=?", (u["id"],)
    return jsonify([dict(r) for r in db.q(sql + where + " ORDER BY m.score DESC", args)])


@app.post("/api/matches/<int:mid>/<action>")
def match_action(mid, action):
    u = get_user((request.json or {}).get("user_id"))
    m = db.q("""SELECT d.user_id AS du, r.user_id AS ru FROM matches m
                JOIN donations d ON d.id=m.donation_id JOIN requests r ON r.id=m.request_id
                WHERE m.id=?""", (mid,), one=True)
    if action not in ("confirm", "reject") or not u or not m \
            or not (u["role"] == "admin" or u["id"] in (m["du"], m["ru"])):
        return err("Not allowed.", 403)
    ok, msg = matcher.confirm(mid) if action == "confirm" else matcher.reject(mid)
    return jsonify(ok=ok, message=msg)


@app.get("/api/notifications")
def notifications():
    u = get_user(request.args.get("user_id"))
    if not u:
        return err("Login required.", 401)
    rows = db.q("SELECT message, created FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 50", (u["id"],))
    return jsonify([dict(r) for r in rows])


# ---------------- chatbot (LLM if key is set, otherwise rule-based) ----------------
@app.post("/api/chat")
def chat():
    d = request.json or {}
    user = get_user(d.get("user_id"))
    sid, text = d.get("session", "anon"), d.get("message", "")
    if os.getenv("ANTHROPIC_API_KEY"):
        try:
            import llm_chatbot
            return jsonify(reply=llm_chatbot.reply(sid, user, text), engine="llm")
        except Exception as e:
            print("LLM chatbot failed, using fallback:", e)
    return jsonify(reply=chatbot.reply(sid, user, text), engine="rules")


# ---------------- admin (used by the web UI) ----------------
@app.post("/api/admin/<task>")
def admin(task):
    u = get_user((request.json or {}).get("user_id"))
    if not u or u["role"] != "admin":
        return err("Admin only.", 403)
    if task == "match":
        return jsonify(new_matches=matcher.run_matching())
    if task == "cycle":
        return jsonify(rpa.run_cycle())
    if task == "report":
        return jsonify(rpa.generate_report())
    return err("Unknown task.", 404)


# ---------------- endpoints for UiPath bots (secured with X-API-Key) ----------------
def rpa_ok():
    return request.headers.get("X-API-Key") == RPA_KEY


@app.post("/api/rpa/run-matching")
def rpa_run_matching():
    if not rpa_ok():
        return err("Unauthorized.", 401)
    expired = matcher.expire_stale()
    new = matcher.run_matching()
    unmatched = rpa.notify_unmatched()
    return jsonify(expired=expired, new_matches=new, unmatched_notified=unmatched)


@app.get("/api/rpa/pending-notifications")
def rpa_pending():
    if not rpa_ok():
        return err("Unauthorized.", 401)
    rows = db.q("""SELECT n.id, n.message, u.name, u.email FROM notifications n
                   JOIN users u ON u.id=n.user_id WHERE n.sent=0""")
    return jsonify([dict(r) for r in rows])


@app.post("/api/rpa/notifications/<int:nid>/sent")
def rpa_mark_sent(nid):
    if not rpa_ok():
        return err("Unauthorized.", 401)
    db.run("UPDATE notifications SET sent=1 WHERE id=?", (nid,))
    return jsonify(ok=True)


@app.get("/api/rpa/report-data")
def rpa_report_data():
    if not rpa_ok():
        return err("Unauthorized.", 401)
    rows = db.q("""SELECT m.id AS match_id, du.name AS donor, d.item AS donated_item,
                          ru.name AS recipient, r.item AS requested_item, m.qty, m.score, m.created
                   FROM matches m
                   JOIN donations d ON d.id=m.donation_id JOIN requests r ON r.id=m.request_id
                   JOIN users du ON du.id=d.user_id JOIN users ru ON ru.id=r.user_id
                   WHERE m.status='confirmed'""")
    return jsonify(summary=rpa.summary(), allocations=[dict(r) for r in rows])

@app.get("/api/stats")
def stats():
    one = lambda sql: db.q(sql, one=True)[0] or 0
    return jsonify(
        donation_units=one("SELECT SUM(remaining) FROM donations WHERE remaining>0"),
        request_units=one("SELECT SUM(remaining) FROM requests WHERE remaining>0"),
        allocations=one("SELECT COUNT(*) FROM matches WHERE status='confirmed'"),
        organisations=one("SELECT COUNT(*) FROM users WHERE role='recipient'"))

if __name__ == "__main__":
    if os.getenv("USE_UIPATH") != "1":
        rpa.start(minutes=5)              # Python fallback automation
    app.run(debug=False, use_reloader=False)   # http://127.0.0.1:5000   