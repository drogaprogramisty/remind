#!/usr/bin/env python3
"""Remind CLI tool - add reminders to macOS Reminders.app via AppleScript."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from datetime import date, datetime, time, timedelta
from importlib.metadata import PackageNotFoundError, version as _pkg_version

try:
    __version__ = _pkg_version("remind-cli")
except PackageNotFoundError:
    __version__ = "1.0.0"

# Reminders.app priority values: 1 = high, 5 = medium, 9 = low, 0 = none
PRIORITY_MAP = {"none": 0, "low": 9, "medium": 5, "high": 1}

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

# AppleScript receives all values as argv strings, so user text never needs escaping.
# Dates are built field by field to stay independent of the system locale.
APPLESCRIPT = """
on makeDate(y, m, d, hh, mm)
    set dt to current date
    set day of dt to 1
    set year of dt to y as integer
    set month of dt to m as integer
    set day of dt to d as integer
    set hours of dt to hh as integer
    set minutes of dt to mm as integer
    set seconds of dt to 0
    return dt
end makeDate

on run argv
    set {title, listName, notes, prio, hasDate, hasTime, y, m, d, hh, mm} to argv
    tell application "Reminders"
        if listName is "" then
            set targetList to default list
        else
            set targetList to list listName
        end if
        set props to {name:title, priority:(prio as integer)}
        if notes is not "" then set props to props & {body:notes}
        set r to make new reminder at end of targetList with properties props
        if hasDate is "1" then
            set dt to my makeDate(y, m, d, hh, mm)
            if hasTime is "1" then
                set due date of r to dt
                set remind me date of r to dt
            else
                set allday due date of r to dt
            end if
        end if
        return name of targetList
    end tell
end run
"""

LISTS_APPLESCRIPT = """
tell application "Reminders"
    set out to ""
    set defName to name of default list
    repeat with l in lists
        set n to name of l
        if n is defName then
            set out to out & n & " (default)" & linefeed
        else
            set out to out & n & linefeed
        end if
    end repeat
    return out
end tell
"""


def parse_time(value: str) -> time:
    """Parse '9', '9:30', '09:30', '9am', '9:30pm', '21:00'."""
    m = re.fullmatch(r"(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm)?", value.strip().lower())
    if not m:
        raise ValueError(f"Invalid time: {value!r} (use HH:MM, e.g. 9:30 or 21:00)")
    hour, minute, ampm = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if ampm:
        if not 1 <= hour <= 12:
            raise ValueError(f"Invalid time: {value!r}")
        hour = hour % 12 + (12 if ampm == "pm" else 0)
    if hour > 23 or minute > 59:
        raise ValueError(f"Invalid time: {value!r}")
    return time(hour, minute)


def parse_date(value: str, today: date) -> date:
    """Parse 'YYYY-MM-DD', 'DD.MM.YYYY', 'today', 'tomorrow', '+3d', '+2w', weekday names."""
    v = value.strip().lower()
    if v == "today":
        return today
    if v == "tomorrow":
        return today + timedelta(days=1)
    m = re.fullmatch(r"\+(\d+)([dw])", v)
    if m:
        n = int(m.group(1)) * (7 if m.group(2) == "w" else 1)
        return today + timedelta(days=n)
    if v[:3] in WEEKDAYS and v.isalpha():
        # Next occurrence, never today
        delta = (WEEKDAYS.index(v[:3]) - today.weekday() - 1) % 7 + 1
        return today + timedelta(days=delta)
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d.%m"):
        try:
            parsed = datetime.strptime(v, fmt).date()
        except ValueError:
            continue
        if fmt == "%d.%m":
            parsed = parsed.replace(year=today.year)
            if parsed < today:
                parsed = parsed.replace(year=today.year + 1)
        return parsed
    raise ValueError(
        f"Invalid date: {value!r} (use YYYY-MM-DD, DD.MM.YYYY, today, tomorrow, +3d, +2w, or a weekday)"
    )


def parse_when(date_str: str | None, time_str: str | None, now: datetime) -> tuple[date | None, time | None]:
    """Resolve --date/--time into a (date, time) pair. Accepts 'YYYY-MM-DD HH:MM' in --date."""
    if date_str:
        # Allow a combined "date time" string, e.g. "2026-12-12 09:00" or "tomorrow 9am"
        parts = date_str.strip().split(maxsplit=1)
        if len(parts) == 2 and time_str is None:
            date_str, time_str = parts
        elif "T" in date_str and time_str is None:
            date_str, time_str = date_str.split("T", 1)
    m = re.fullmatch(r"\+(\d+)([hm])", (date_str or "").strip().lower())
    if m:
        # Relative offset from now: +30m, +2h
        n = int(m.group(1))
        target = now + (timedelta(hours=n) if m.group(2) == "h" else timedelta(minutes=n))
        return target.date(), time(target.hour, target.minute)

    d = parse_date(date_str, now.date()) if date_str else None
    t = parse_time(time_str) if time_str else None
    if t and not d:
        # Time only: today if still ahead, otherwise tomorrow
        d = now.date() if t > now.time() else now.date() + timedelta(days=1)
    return d, t


def run_applescript(script: str, args: list[str]) -> str:
    result = subprocess.run(
        ["osascript", "-", *args],
        input=script,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "osascript failed")
    return result.stdout.strip()


def main():
    parser = argparse.ArgumentParser(
        description="Add a reminder to macOS Reminders",
        epilog=(
            "examples:\n"
            '  remind "Call dentist" -d tomorrow -t 9:00\n'
            '  remind "Pay invoice" -d 2026-12-15 -l Work -p high\n'
            '  remind "Take out laundry" -d +45m\n'
            '  remind "Buy milk" -l Shopping -n "2%, 1L"\n'
            "  remind --lists"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("title", nargs="?", help="Reminder text")
    parser.add_argument(
        "-d",
        "--date",
        help="Due date: YYYY-MM-DD, DD.MM.YYYY, today, tomorrow, +3d, +2w, monday..sunday, "
        "+30m/+2h (relative to now), or combined 'YYYY-MM-DD HH:MM'",
    )
    parser.add_argument(
        "-t",
        "--time",
        help="Due time: HH:MM, 9am, 9:30pm (sets an alert; without it the reminder is all-day)",
    )
    parser.add_argument("-l", "--list", default="", help="Reminders list (default: the app's default list)")
    parser.add_argument("-n", "--notes", default="", help="Notes attached to the reminder")
    parser.add_argument(
        "-p",
        "--priority",
        choices=list(PRIORITY_MAP),
        default="none",
        help="Priority (default: none)",
    )
    parser.add_argument("--lists", action="store_true", help="Show available lists and exit")
    parser.add_argument("--dry-run", action="store_true", help="Print what would be created without creating it")
    parser.add_argument("-q", "--quiet", action="store_true", help="Suppress all output except errors")

    args = parser.parse_args()

    if sys.platform != "darwin":
        print("Error: remind only works on macOS", file=sys.stderr)
        sys.exit(1)

    if args.lists:
        try:
            print(run_applescript(LISTS_APPLESCRIPT, []))
        except RuntimeError as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
        return

    if not args.title or not args.title.strip():
        parser.error("reminder text is required")

    now = datetime.now()
    try:
        due_date, due_time = parse_when(args.date, args.time, now)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    if due_date and due_time and datetime.combine(due_date, due_time) < now and not args.quiet:
        print("Warning: due date is in the past", file=sys.stderr)

    when = ""
    if due_date:
        when = due_date.isoformat() + (f" {due_time:%H:%M}" if due_time else " (all day)")

    if args.dry_run:
        print(f"Would add: {args.title!r} list={args.list or '(default)'} due={when or 'none'} "
              f"priority={args.priority}" + (f" notes={args.notes!r}" if args.notes else ""))
        return

    d, t = due_date or now.date(), due_time or time(0, 0)
    osa_args = [
        args.title,
        args.list,
        args.notes,
        str(PRIORITY_MAP[args.priority]),
        "1" if due_date else "0",
        "1" if due_time else "0",
        str(d.year), str(d.month), str(d.day), str(t.hour), str(t.minute),
    ]
    try:
        list_name = run_applescript(APPLESCRIPT, osa_args)
    except RuntimeError as e:
        msg = str(e)
        if "-1728" in msg and args.list:
            msg = f"List not found: {args.list!r} (run `remind --lists`)"
        elif "-1743" in msg:
            msg = "Not authorized to control Reminders. Allow it in System Settings → Privacy & Security → Automation."
        print(f"Error: {msg}", file=sys.stderr)
        sys.exit(1)

    if not args.quiet:
        print(f"Added: {args.title} → {list_name}" + (f" @ {when}" if when else ""))


if __name__ == "__main__":
    main()
