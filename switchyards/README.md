# switchyards-tools

CLI tools for Switchyards East Austin (1408 E 13th St, Austin TX).

## find-rooms.py

Finds available meeting rooms/phone booths in a given time window. No login required — uses the public Skedda booking API with session-based CSRF tokens.

### Usage

```bash
# Find what's free tomorrow 2–4pm
python3 find-rooms.py --date 2026-04-22 --start 14:00 --end 16:00

# Show unavailable rooms too
python3 find-rooms.py --date 2026-04-22 --start 14:00 --end 16:00 --all

# JSON output (pipe-friendly)
python3 find-rooms.py --date 2026-04-22 --start 10:00 --end 12:00 --json

# Today, custom window
python3 find-rooms.py --start 09:00 --end 10:00 --all
```

### How it works

1. Fetches the Skedda booking page to get a fresh CSRF cookie + token pair
2. Calls `/bookingslists?start=...&end=...` to get all bookings for the day
3. Computes availability per space by checking for time overlaps with the requested window

### Space name mapping

The 11 space IDs are hardcoded in `SPACE_NAMES` at the top of the script. The names default to the numeric ID until you fill them in. To get the actual names, log in to `switchyardsaustin.skedda.com` as a member and check which rooms correspond to which IDs.

### Dependencies

None — stdlib only (Python 3.7+).
