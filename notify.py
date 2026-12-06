#!/usr/bin/env python3
"""Laeuft auf GitHubs Servern (GitHub Actions), nicht auf deinem PC.

Liest data.json, findet Cooldowns, die abgelaufen sind und noch nicht gemeldet wurden,
und schickt eine Push-Nachricht ueber ntfy.sh. Gemeldetes merkt sich notified.json.
Der ntfy-Kanalname kommt aus dem GitHub-Secret NTFY_TOPIC (steht nicht im Code).
"""
import json
import os
import sys
import time
import urllib.request

MAX_AGE = 3 * 86400  # aeltere, nie gemeldete Cooldowns werden nur still vermerkt


def main():
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    dry = bool(os.environ.get("DRY_RUN"))
    if not topic and not dry:
        sys.exit("NTFY_TOPIC fehlt (GitHub: Settings > Secrets and variables > Actions).")

    with open("data.json", encoding="utf-8") as f:
        data = json.load(f)
    try:
        with open("notified.json", encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, ValueError):
        state = {}

    now = int(time.time())
    lines, changed = [], False
    for c in data.get("chars", []):
        for e in c.get("entries", []):
            ready_at = int(e.get("readyAt") or 0)
            if ready_at <= 0 or ready_at > now:
                continue
            key = "%s-%s:%s" % (c.get("name"), c.get("realm", ""), e.get("label"))
            if state.get(key) == ready_at:
                continue
            state[key] = ready_at
            changed = True
            if now - ready_at <= MAX_AGE:
                lines.append("%s: %s (%s)" % (c.get("name"), e.get("label"), e.get("prof")))

    if lines:
        body = "\n".join(lines)
        if dry:
            print("WUERDE SENDEN:\n" + body)
        else:
            req = urllib.request.Request(
                "https://ntfy.sh/" + topic,
                data=body.encode("utf-8"),
                headers={"Title": "Cooldown bereit", "Tags": "hourglass_flowing_sand"},
            )
            urllib.request.urlopen(req, timeout=30).read()
            print("Gesendet:\n" + body)
    else:
        print("Nichts zu melden.")

    if changed and not dry:  # erst nach erfolgreichem Senden speichern
        with open("notified.json", "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
