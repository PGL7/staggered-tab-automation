# Multi-Tab Staggered Clicker

A configurable Playwright automation script that:

- Opens a login page
- Lets you complete authentication manually
- Captures the authenticated target URL
- Opens multiple tabs in the same browser context
- Clicks a target button in each tab at staggered, high-precision times
- Optionally pauses on detected success text so you can take over manually

Script file:
- `multi_tab_staggered_clicker.py`

## Features

- Intention-based presets (`generic_form`, `slot_booking`, `checkout_step`)
- Manual mode for full custom configuration
- Staggered click scheduling with fine-grained timing loop
- Optional asset blocking for faster loading
- Shared session/cookies across tabs
- Manual override pauses and end-of-run inspection

## Requirements

- Python 3.9+
- Playwright for Python
- Chromium (installed via Playwright)

## Installation

Run in PowerShell from the folder containing the script:

```powershell
python -m pip install -r requirements.txt
python -m playwright install chromium
```

## Quick Start

1. Open `multi_tab_staggered_clicker.py`.
2. Configure one of the two modes:

- Preset mode:
  - Set `USE_PRESET` to one of:
    - `"generic_form"`
    - `"slot_booking"`
    - `"checkout_step"`
- Manual mode:
  - Set `USE_PRESET = None`
  - Edit `INTENT_LABEL`, `START_URL`, `LOCATOR_TYPE`, `BUTTON_IDENTIFIER`, `SUCCESS_TEXTS`

3. Tune timing values:

- `NUM_TABS`
- `INTERVAL_SECONDS`
- `START_TIME_STR` (24h `HH:MM:SS`)

4. Run the script:

```powershell
python multi_tab_staggered_clicker.py
```

5. In the opened browser:

- Log in manually
- Navigate to the page containing your target button
- Return to terminal and press Enter to start the timed sweep

## Configuration Reference

- `USE_PRESET`: preset selector or `None` for manual mode
- `PRESETS`: editable dictionary of reusable intention profiles
- `INTENT_LABEL`: label used in logs/timetable
- `START_URL`: login/start page URL
- `LOCATOR_TYPE`: one of `"text"`, `"css"`, `"xpath"`
- `BUTTON_IDENTIFIER`:
  - For `text`: button accessible name
  - For `css`: CSS selector
  - For `xpath`: XPath selector
- `SUCCESS_TEXTS`: list of success strings; if empty, success detection is skipped
- `NUM_TABS`: number of concurrent tabs
- `INTERVAL_SECONDS`: click offset between tabs
- `START_TIME_STR`: base click time (`HH:MM:SS`)
- `BLOCK_ASSETS`: block images/fonts/media/stylesheets for speed (may break some apps)
- `HEADLESS_MODE`: `False` to see browser UI, `True` to run hidden

## Notes on Timing

- Each tab is assigned a target timestamp:
  - `base_start + tab_index * INTERVAL_SECONDS`
- The script uses:
  - Coarse wait (`asyncio.sleep`) until shortly before the target
  - Fine wait loop (`1ms` yielding) for tighter click timing

## Troubleshooting

- Button not found:
  - Verify `LOCATOR_TYPE` and `BUTTON_IDENTIFIER`
  - Increase page readiness/wait assumptions if needed
- Blank or broken pages:
  - Set `BLOCK_ASSETS = False`
- No success detection:
  - Update `SUCCESS_TEXTS` to match actual post-click text
  - Or leave empty intentionally to disable this behavior
- Missed time window:
  - Check system clock accuracy
  - Reduce heavy background load
  - Validate `START_TIME_STR` and stagger interval

## Responsible Use

Use this script only on systems and workflows you are authorized to automate, and in ways that comply with the target platform’s policies and terms.
