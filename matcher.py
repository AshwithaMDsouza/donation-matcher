import math
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from db import q, run, notify, execute_count

CATEGORIES = ["Food", "Clothes", "Blankets", "Books", "Stationery", "Other"]

# city -> (lat, lon). Add your own cities here.
CITIES = {
    "Puttur": (12.7667, 75.2000), "Mangaluru": (12.9141, 74.8560),
    "Udupi": (13.3409, 74.7421), "Bengaluru": (12.9716, 77.5946),
    "Mysuru": (12.2958, 76.6394), "Hubballi": (15.3647, 75.1240),
    "Mumbai": (19.0760, 72.8777), "Delhi": (28.6139, 77.2090),
}

# Weights of the matching score (sum = 1.0). Tune these.
W = {"text": 0.40, "qty": 0.20, "dist": 0.25, "urgency": 0.15}
MIN_SCORE = 0.45


def km(a, b):
    (la1, lo1), (la2, lo2) = CITIES[a], CITIES[b]
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = p2 - p1, math.radians(lo2 - lo1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))



def score_pairs(donations, requests):
    """Return [(score, donation_id, request_id, qty)] sorted best-first."""

    if not donations or not requests:
        return []

    texts = [
        f"{x['category']} {x['item']}".lower()
        for x in donations + requests
    ]

    vec = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(3, 5)
    ).fit(texts)

    D = vec.transform(texts[:len(donations)])
    R = vec.transform(texts[len(donations):])

    sim = cosine_similarity(R, D)
    out = []

    for i, r in enumerate(requests):
        for j, d in enumerate(donations):

            if d["category"] != r["category"] or d["user_id"] == r["user_id"]:
                continue

            # Skip records with no available quantity
            if d["remaining"] <= 0 or r["remaining"] <= 0:
                continue

            qty = min(d["remaining"], r["remaining"])

            s = (
                W["text"] * sim[i][j]
                + W["qty"] * qty / r["remaining"]
                + W["dist"] / (1 + km(d["city"], r["city"]) / 50)
                + W["urgency"] * r["urgency"] / 3
            )

            out.append((s, d["id"], r["id"], qty))

    return sorted(out, reverse=True)



def run_matching():
    """Create new 'suggested' matches. Returns how many were created."""
    donations = [dict(x) for x in q("SELECT * FROM donations WHERE remaining>0 AND status='available'")]
    requests = [dict(x) for x in q("SELECT * FROM requests WHERE remaining>0 AND status='open'")]
    dmap = {d["id"]: d for d in donations}
    rmap = {r["id"]: r for r in requests}
    left_d = {d["id"]: d["remaining"] for d in donations}
    left_r = {r["id"]: r["remaining"] for r in requests}

    # quantity already promised in pending suggestions
    for m in q("SELECT donation_id, request_id, qty FROM matches WHERE status='suggested'"):
        if m["donation_id"] in left_d:
            left_d[m["donation_id"]] = max(0, left_d[m["donation_id"]] - m["qty"])
        if m["request_id"] in left_r:
            left_r[m["request_id"]] = max(0, left_r[m["request_id"]] - m["qty"])

    seen = {(x["donation_id"], x["request_id"]) for x in
            q("SELECT donation_id, request_id FROM matches WHERE status IN ('suggested','confirmed','rejected')")}

    created = 0
    for s, did, rid, _ in score_pairs(donations, requests):
        if s < MIN_SCORE or (did, rid) in seen:
            continue
        qty = min(left_d[did], left_r[rid])
        if qty <= 0:
            continue
        left_d[did] -= qty
        left_r[rid] -= qty
        run("INSERT INTO matches(donation_id,request_id,qty,score) VALUES(?,?,?,?)",
            (did, rid, qty, round(s, 3)))
        d, r = dmap[did], rmap[rid]
        notify(d["user_id"], f"Possible match: {qty} x {d['item']} could go to a request for '{r['item']}' in {r['city']}. Awaiting confirmation.")
        notify(r["user_id"], f"Possible match: {qty} x {d['item']} available from a donor in {d['city']}. Awaiting confirmation.")
        created += 1
    return created


def expire_stale():
    """Expire pending suggestions whose donation/request is already used up."""
    return execute_count("""
        UPDATE matches SET status='expired'
        WHERE status='suggested' AND (
            donation_id IN (SELECT id FROM donations WHERE remaining=0)
            OR request_id IN (SELECT id FROM requests WHERE remaining=0))""")


def confirm(match_id):
    m = q("SELECT * FROM matches WHERE id=? AND status='suggested'", (match_id,), one=True)
    if not m:
        return False, "Match not found or already processed."
    d = q("SELECT * FROM donations WHERE id=?", (m["donation_id"],), one=True)
    r = q("SELECT * FROM requests WHERE id=?", (m["request_id"],), one=True)
    qty = min(m["qty"], d["remaining"], r["remaining"])
    if qty <= 0:
        run("UPDATE matches SET status='expired' WHERE id=?", (match_id,))
        return False, "That quantity is no longer available."

    run("UPDATE donations SET status=CASE WHEN remaining-?=0 THEN 'allocated' ELSE status END, remaining=remaining-? WHERE id=?",
        (qty, qty, d["id"]))
    run("UPDATE requests SET status=CASE WHEN remaining-?=0 THEN 'fulfilled' ELSE status END, remaining=remaining-? WHERE id=?",
        (qty, qty, r["id"]))
    run("UPDATE matches SET status='confirmed', qty=? WHERE id=?", (qty, match_id))
    expire_stale()

    du = q("SELECT * FROM users WHERE id=?", (d["user_id"],), one=True)
    ru = q("SELECT * FROM users WHERE id=?", (r["user_id"],), one=True)
    notify(d["user_id"], f"CONFIRMED: give {qty} x {d['item']} to {ru['name']} ({ru['email']}, {r['city']}).")
    notify(r["user_id"], f"CONFIRMED: you will receive {qty} x {d['item']} from {du['name']} ({du['email']}, {d['city']}).")
    return True, "Match confirmed. Both parties have been notified."


def reject(match_id):
    n = execute_count("UPDATE matches SET status='rejected' WHERE id=? AND status='suggested'", (match_id,))
    return (True, "Match rejected.") if n else (False, "Match not found or already processed.")
