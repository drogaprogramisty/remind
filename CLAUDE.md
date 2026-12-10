# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Single-file CLI tool that adds reminders to macOS Reminders.app. No Python dependencies; talks to Reminders via `osascript`.

## Commands

```bash
# Install / reinstall after changes
uv tool install --reinstall .

# Run without installing
python3 remind.py "Text" -d tomorrow -t 9:00 --dry-run

# Lint/format with ruff
ruff check remind.py
ruff format remind.py
```

Always use `python3` (not `python`).

## Architecture

**Single file:** All code lives in `remind.py`.

**Key flow:**
1. `main()` → parses args, resolves the due date/time, calls AppleScript
2. `parse_when()` → combines `--date`/`--time` (handles combined strings, `+30m`/`+2h`, time-only)
3. `parse_date()` / `parse_time()` → keywords, relative days, weekdays, ISO and `DD.MM.YYYY`
4. `run_applescript()` → pipes the script to `osascript -` with values as argv

**AppleScript notes:**
- All user values are passed as `argv`, never interpolated into the script, so no escaping is needed.
- Dates are built field by field (`makeDate`) to stay independent of the system locale.
- With a time: sets `due date` and `remind me date` (alert). Without: sets `allday due date`.
- Priority mapping: high=1, medium=5, low=9, none=0.
- Error -1728 = list not found; -1743 = Automation permission denied.
