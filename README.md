# remind - add reminders to macOS Reminders from the terminal

> [!NOTE]
> Also: Optimised for agentic usage with Claude Code, Codex, Open Code and more!

Creates a reminder in Reminders.app, so it syncs to your iPhone, iPad and Watch through iCloud. Talks to Reminders via AppleScript; no Python dependencies.

- Dates in many forms: `2026-12-15`, `15.12.2026`, `15.12`, `today`, `tomorrow`, `friday`, `+3d`, `+2w`, `+45m`, `+2h`
- With a time the reminder gets an alert; without one it's an all-day reminder
- Lists, notes and priority
- `--dry-run` shows what would be created, without touching Reminders
- Works with any system language (dates are built field by field, not parsed from locale strings)

## Requirements

- macOS (uses Reminders.app)
- Python 3.9+
- uv (`brew install uv` or [see official docs](https://docs.astral.sh/uv/getting-started/installation/))

On first run macOS asks whether your terminal may control Reminders. If you denied it, allow it under System Settings → Privacy & Security → Automation → Reminders.

## Installation

```bash
uv pip install --system git+https://github.com/drogaprogramisty/remind
```

## Usage

```bash
remind "Call dentist" -d tomorrow -t 9:00          # Due tomorrow 9:00 with alert
remind "Pay invoice" -d 2026-12-15 -l Work -p high # All-day, list Work, high priority
remind "Meeting prep" -d "2026-12-15 14:30"        # Combined date+time
remind "Take out laundry" -d +45m                  # 45 minutes from now
remind "Stretch" -t 18:00                          # Today if still ahead, else tomorrow
remind "Buy milk" -l Shopping -n "2%, 1L"          # No date, with notes
remind --lists                                     # Show lists (marks default)
remind "..." -d friday --dry-run                   # Preview without creating
remind -h                                          # All options
```

## Options

| Flag | Default | Description |
|------|---------|-------------|
| `-d DATE` | none | `YYYY-MM-DD`, `DD.MM.YYYY`, `DD.MM`, `today`, `tomorrow`, `monday`..`sunday` (next occurrence, never today), `+3d`, `+2w`, `+30m`, `+2h`, or `"YYYY-MM-DD HH:MM"` |
| `-t TIME` | none | `HH:MM`, `9am`, `9:30pm`; sets an alert |
| `-l LIST` | the app's default list | Target list (must exist, names are case-sensitive) |
| `-n NOTES` | none | Notes attached to the reminder |
| `-p PRIORITY` | `none` | `none`, `low`, `medium`, `high` |
| `--lists` | | Print available lists and exit |
| `--dry-run` | | Print what would be created, create nothing |
| `-q` | off | Quiet mode, only errors are printed |

## CLAUDE.md / AGENTS.md

Example plug-and-play .md paragraph so your favorite agent can use this tool:

```markdown
## remind - macOS Reminders

Add reminders to Reminders.app (syncs via iCloud).

remind "Call dentist" -d tomorrow -t 9:00          # Due tomorrow 9:00 with alert
remind "Pay invoice" -d 2026-12-15 -l Work -p high # All-day, list Work, high priority
remind "Meeting prep" -d "2026-12-15 14:30"        # Combined date+time
remind "Laundry" -d +45m                           # 45 minutes from now
remind "Buy milk" -n "2%, 1L"                      # No date, with notes
remind --lists                                     # Show lists (marks default)
remind "..." -d friday --dry-run                   # Preview without creating
remind -h                                          # for help / all options
```
