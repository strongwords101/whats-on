"""Send the daily "on today" push notification from site/data.json.

    python notify.py           # send today's picks (sends nothing if there are none)
    python notify.py --test    # send a test notification now
    python notify.py --dry-run # print what would be sent

Needs two environment variables (GitHub secrets in the Action):
    VAPID_PRIVATE_KEY   the private half of the key in site/push.json
    PUSH_SUBSCRIPTIONS  the subscription code(s) the phone shows: one JSON object, or a JSON list of them
"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).parent
TZ = ZoneInfo("Europe/Dublin")
CONTACT = "mailto:tv-picks@users.noreply.github.com"


def todays_picks(data, now=None):
    """Picks in today's TV day (5am to 5am, Irish time), still to start or on now."""
    now = now or datetime.now(TZ)
    day_start = now.replace(hour=5, minute=0, second=0, microsecond=0)
    if now.hour < 5:
        day_start -= timedelta(days=1)
    day_end = day_start + timedelta(days=1)
    out = []
    for p in data["picks"]:
        start = datetime.fromisoformat(p["start"].replace("Z", "+00:00")).astimezone(TZ)
        stop = datetime.fromisoformat(p["stop"].replace("Z", "+00:00")).astimezone(TZ)
        if day_start <= start < day_end and stop > now:
            out.append((start, p))
    return out


def message(picks):
    lines = [f"{s:%H:%M} {'📻 ' if p.get('radio') else ''}{p['channel']}: {p['title']} ({', '.join(x['name'] for x in p['people'])})"
             for s, p in picks]
    title = "On today: 1 for you" if len(picks) == 1 else f"On today: {len(picks)} for you"
    return {"title": title, "body": "\n".join(lines), "tag": "daily"}


def send(payload):
    from pywebpush import webpush, WebPushException

    key = os.environ.get("VAPID_PRIVATE_KEY")
    raw = os.environ.get("PUSH_SUBSCRIPTIONS", "").strip()
    if not key or not raw:
        print("No VAPID_PRIVATE_KEY or PUSH_SUBSCRIPTIONS set: nothing sent.")
        return 0
    subs = json.loads(raw)
    subs = subs if isinstance(subs, list) else [subs]
    failed = 0
    for i, sub in enumerate(subs, 1):
        try:
            webpush(sub, json.dumps(payload), vapid_private_key=key, vapid_claims={"sub": CONTACT}, ttl=6 * 3600)
            print(f"Sent to subscription {i}.")
        except WebPushException as e:
            failed += 1
            code = getattr(e.response, "status_code", "?")
            hint = " (expired: get a fresh code from the phone)" if code in (404, 410) else ""
            print(f"Subscription {i} failed: {code}{hint}")
    return failed


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.test:
        payload = {"title": "What's On", "body": "Test notification: the daily alerts are working.", "tag": "test"}
    else:
        data = json.loads((HERE / "site" / "data.json").read_text(encoding="utf-8"))
        picks = todays_picks(data)
        if not picks:
            print("Nothing on today: no notification.")
            sys.exit(0)
        payload = message(picks)

    print(json.dumps(payload, ensure_ascii=False, indent=1))
    if not args.dry_run:
        sys.exit(1 if send(payload) else 0)
