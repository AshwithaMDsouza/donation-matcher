import csv
import os
import smtplib
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path
from apscheduler.schedulers.background import BackgroundScheduler
import db
import matcher

REPORTS = Path(__file__).parent / "reports"
REPORTS.mkdir(exist_ok=True)


def send_notifications():
    """Email pending notifications if SMTP_* env vars are set, otherwise log to console."""

    rows = db.q(
        "SELECT n.id, n.message, u.email "
        "FROM notifications n "
        "JOIN users u ON u.id=n.user_id "
        "WHERE n.sent=0"
    )

    host = os.getenv("SMTP_HOST")
    processed_count = 0

    for r in rows:
        if host:
            try:
                m = EmailMessage()
                m["Subject"] = "Donation platform update"
                m["From"] = os.getenv("SMTP_USER")
                m["To"] = r["email"]
                m.set_content(r["message"])

                with smtplib.SMTP(
                    host, int(os.getenv("SMTP_PORT", "587"))
                ) as s:
                    s.starttls()
                    s.login(
                        os.getenv("SMTP_USER"),
                        os.getenv("SMTP_PASS")
                    )
                    s.send_message(m)

            except Exception as e:
                print("Email failed:", e)
                continue

        else:
            print(f"[notify -> {r['email']}] {r['message']}")

        db.run(
            "UPDATE notifications SET sent=1 WHERE id=?",
            (r["id"],)
        )

        processed_count += 1

    return processed_count



def notify_unmatched():
    """'Match found? No' branch of the flowchart."""
    rows = db.q("""SELECT r.id, r.user_id, r.item FROM requests r
                   WHERE r.status='open' AND NOT EXISTS (
                       SELECT 1 FROM matches m WHERE m.request_id=r.id AND m.status IN ('suggested','confirmed'))""")
    n = 0
    for r in rows:
        msg = f"No match yet for your request '{r['item']}' (#{r['id']}). We'll keep searching; you can also post a broader request."
        if not db.q("SELECT 1 FROM notifications WHERE user_id=? AND message=?", (r["user_id"], msg), one=True):
            db.notify(r["user_id"], msg)
            n += 1
    return n


def summary():
    one = lambda sql: db.q(sql, one=True)[0] or 0
    return {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "available_donation_units": one("SELECT SUM(remaining) FROM donations WHERE remaining>0"),
        "open_request_units": one("SELECT SUM(remaining) FROM requests WHERE remaining>0"),
        "pending_suggestions": one("SELECT COUNT(*) FROM matches WHERE status='suggested'"),
        "confirmed_allocations": one("SELECT COUNT(*) FROM matches WHERE status='confirmed'"),
        "units_allocated": one("SELECT SUM(qty) FROM matches WHERE status='confirmed'"),
    }


def generate_report():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    rows = db.q("""SELECT m.id, du.name, d.item, ru.name, r.item, m.qty, m.score, m.created
                   FROM matches m
                   JOIN donations d ON d.id=m.donation_id JOIN requests r ON r.id=m.request_id
                   JOIN users du ON du.id=d.user_id JOIN users ru ON ru.id=r.user_id
                   WHERE m.status='confirmed'""")
    csv_path = REPORTS / f"allocations_{ts}.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["match_id", "donor", "donated_item", "recipient", "requested_item", "qty", "score", "created"])
        for r in rows:
            w.writerow(list(r))
    s = summary()
    txt_path = REPORTS / f"summary_{ts}.txt"
    txt_path.write_text("\n".join(f"{k}: {v}" for k, v in s.items()), encoding="utf-8")
    return {"summary": s, "files": [str(csv_path), str(txt_path)]}


def run_cycle():
    """One full automation pass."""
    return {
        "expired_suggestions": matcher.expire_stale(),
        "new_matches": matcher.run_matching(),
        "unmatched_notified": notify_unmatched(),
        "notifications_sent": send_notifications(),
        "report": generate_report(),
    }


def start(minutes=5):
    sched = BackgroundScheduler()
    sched.add_job(run_cycle, "interval", minutes=minutes, id="rpa_cycle")
    sched.start()
    return sched
