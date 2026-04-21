#!/usr/bin/env python3
"""
Switchyards East Austin — Room Availability Finder
Queries the Skedda booking API to find available rooms in a given time window.

Usage:
    ./find-rooms.py --date 2026-04-22 --start 14:00 --end 16:00
    ./find-rooms.py --date 2026-04-22 --start 14:00 --end 16:00 --all

No authentication required. Fetches fresh CSRF tokens on each run.
"""

import argparse
import sys
import re
from datetime import datetime, date, time, timedelta
import http.cookiejar
import urllib.request
import urllib.parse
import json

# --- Config ---
BASE_URL = "https://switchyardsaustin.skedda.com"
BOOKING_PAGE_PATH = "/booking?viewmapid=5cda5338fbf94e69a55e4980f88bb0c7&viewtype=4&viewdate={date}"

# Known space IDs at Switchyards East Austin (1408 E 13th St, Austin TX)
# Names are populated from the Skedda UI — update if they change
# Format: "skedda_id": "Room Name"
SPACE_NAMES = {
    # East Austin (1408 E 13th St)
    "1556314": "East Austin Phone Booth 01",
    "1556315": "East Austin Club Room 01",
    "1556316": "East Austin Phone Booth 02",
    "1556317": "East Austin Phone Booth 03",
    "1556318": "East Austin Phone Booth 04",
    "1556319": "East Austin Club Room 02",
    # Hyde Park
    "1473094": "Hyde Park Club Room 01",
    "1473095": "Hyde Park Phone Booth 1",
    "1473096": "Hyde Park Phone Booth 2",
    "1473097": "Hyde Park Phone Booth 3",
    "1473098": "Hyde Park Phone Booth 4",
}

USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"


def get_session(target_date: str):
    """Fetch the booking page to get a valid cookie + CSRF token pair."""
    url = BASE_URL + BOOKING_PAGE_PATH.format(date=target_date)
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    opener.addheaders = [("User-Agent", USER_AGENT)]

    with opener.open(url) as resp:
        html = resp.read().decode("utf-8")

    # Extract the anti-forgery form token
    match = re.search(
        r'__RequestVerificationToken[^>]+value="([^"]+)"', html
    )
    if not match:
        print("ERROR: Could not find CSRF token in page", file=sys.stderr)
        sys.exit(1)

    token = match.group(1)
    return opener, token


def get_bookings(opener, token: str, date_str: str) -> list:
    """Fetch all bookings for the given date."""
    url = (
        BASE_URL
        + f"/bookingslists?start={date_str}T00:00:00&end={date_str}T23:59:59"
    )
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/json")
    req.add_header("X-Requested-With", "XMLHttpRequest")
    req.add_header("X-Skedda-RequestVerificationToken", token)
    req.add_header("User-Agent", USER_AGENT)
    req.add_header("Referer", BASE_URL + "/booking")

    with opener.open(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    return data.get("bookings", [])


def parse_time(t_str: str) -> time:
    """Parse HH:MM time string."""
    for fmt in ("%H:%M", "%I:%M%p", "%I:%M %p"):
        try:
            return datetime.strptime(t_str.strip(), fmt).time()
        except ValueError:
            continue
    raise ValueError(f"Unrecognized time format: {t_str!r}")


def find_available(bookings: list, date_str: str, window_start: time, window_end: time) -> tuple:
    """
    Returns (available_ids, busy_ids) for the given window.
    A space is available if it has NO booking that overlaps the window.
    """
    # Build booked intervals per space
    busy: dict[str, list[tuple]] = {sid: [] for sid in SPACE_NAMES}

    for b in bookings:
        # Parse booking times (naive local times from Skedda)
        b_start = datetime.fromisoformat(b["start"]).time()
        b_end = datetime.fromisoformat(b["end"]).time()
        for sid in b.get("spaces", []):
            if sid in busy:
                busy[sid].append((b_start, b_end))

    available = []
    unavailable = []

    for sid in SPACE_NAMES:
        conflicts = [
            (bs, be) for bs, be in busy[sid]
            if bs < window_end and be > window_start  # overlap check
        ]
        if conflicts:
            unavailable.append((sid, conflicts))
        else:
            available.append(sid)

    return available, unavailable


def fmt_room(sid: str) -> str:
    return SPACE_NAMES.get(sid, f"[{sid}]")


def main():
    parser = argparse.ArgumentParser(
        description="Find available rooms at Switchyards East Austin"
    )
    parser.add_argument(
        "--date",
        default=date.today().isoformat(),
        help="Date to check (YYYY-MM-DD). Default: today",
    )
    parser.add_argument(
        "--start",
        required=True,
        help="Window start time (HH:MM, 24h)",
    )
    parser.add_argument(
        "--end",
        required=True,
        help="Window end time (HH:MM, 24h)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Also show unavailable rooms with their conflict times",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON",
    )
    args = parser.parse_args()

    window_start = parse_time(args.start)
    window_end = parse_time(args.end)

    if window_start >= window_end:
        print("ERROR: --start must be before --end", file=sys.stderr)
        sys.exit(1)

    print(
        f"Checking availability for {args.date}  {args.start}–{args.end} ...",
        file=sys.stderr,
    )

    opener, token = get_session(args.date)
    bookings = get_bookings(opener, token, args.date)
    available, unavailable = find_available(bookings, args.date, window_start, window_end)

    if args.json:
        print(json.dumps({
            "date": args.date,
            "window": {"start": args.start, "end": args.end},
            "available": [{"id": sid, "name": SPACE_NAMES.get(sid, sid)} for sid in available],
            "unavailable": [
                {
                    "id": sid,
                    "name": SPACE_NAMES.get(sid, sid),
                    "conflicts": [
                        {"start": bs.strftime("%H:%M"), "end": be.strftime("%H:%M")}
                        for bs, be in conflicts
                    ],
                }
                for sid, conflicts in unavailable
            ],
        }, indent=2))
        return

    print(f"\n✅ Available rooms ({len(available)}/{len(SPACE_NAMES)}):")
    if available:
        for sid in available:
            print(f"   {fmt_room(sid)}")
    else:
        print("   (none)")

    if args.all and unavailable:
        print(f"\n❌ Unavailable rooms ({len(unavailable)}):")
        for sid, conflicts in unavailable:
            conflict_str = ", ".join(
                f"{bs.strftime('%H:%M')}–{be.strftime('%H:%M')}" for bs, be in conflicts
            )
            print(f"   {fmt_room(sid)}  → booked {conflict_str}")


if __name__ == "__main__":
    main()
