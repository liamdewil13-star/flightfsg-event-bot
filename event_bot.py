
import os
import json
import urllib.request
from pathlib import Path

API_URL = "https://my.vatsim.net/api/v2/events/latest/50"
WEBHOOK = os.environ["DISCORD_WEBHOOK_URL"]
STATE_FILE = Path("posted_events.json")


def main():
    request = urllib.request.Request(
        API_URL,
        headers={"Accept": "application/json"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        events = json.loads(response.read()).get("data", [])

    if not isinstance(events, list):
        raise ValueError("Invalid VATSIM response")

    if STATE_FILE.exists():
        posted = set(json.loads(STATE_FILE.read_text()))
    else:
        posted = None

    current_ids = {
        str(e["id"]) for e in events
        if e.get("id") is not None
        and e.get("type") in ("Event", "VASOPS Event")
    }

    if posted is None:
        STATE_FILE.write_text(json.dumps(sorted(current_ids)))
        print("Initial setup complete. No old events posted.")
        return

    for event in events:
        event_id = str(event.get("id", ""))

        if not event_id or event_id in posted:
            continue

        if event.get("type") not in ("Event", "VASOPS Event"):
            continue

        airports = ", ".join(
            a["icao"] for a in event.get("airports", [])
            if a.get("icao")
        ) or "See event page"

        message = (
            f"✈️ **New VATSIM Event!**\n"
            f"**Event:** {event.get('name', 'VATSIM Event')}\n"
            f"**Start:** {event.get('start_time', 'Unknown')}\n"
            f"**Airports:** {airports}\n"
            f"**Info:** {event.get('link', '')}"
        )

        payload = json.dumps({
            "content": message,
            "allowed_mentions": {"parse": []}
        }).encode()

        req = urllib.request.Request(
            WEBHOOK,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urllib.request.urlopen(req, timeout=30):
            pass

        posted.add(event_id)

    STATE_FILE.write_text(json.dumps(sorted(posted)))
    print("VATSIM check completed.")


if __name__ == "__main__":
    main()
