# TheTowerBots — Defense Absolute Bot

An OCR-driven automation bot for farming upgrades in **The Tower** using an Android emulator and ADB.

> **Current status:** The current bot is configured to farm **Defense Absolute**. Other upgrade targets are planned for future development.

---

## ⚠️ Before You Start

This project controls an Android game through ADB and OCR.

You should understand that:
- The bot interacts with your emulator automatically.
- Incorrect emulator settings, coordinates, or game UI changes can cause taps in unintended locations.
- The bot includes safety checks, but you should test it while you are available to monitor it.
- Do not assume the bot will work unchanged on a different emulator resolution, UI scale, game version, or emulator layout.

**Always test a new setup with a short run before leaving the bot unattended.**

---

# 1. What You Need

You will need:

1. A Windows PC
2. BlueStacks installed
3. The Android version of **The Tower**
4. Python 3 installed
5. ADB Platform Tools
6. This repository
7. ADB debugging enabled in BlueStacks

The current bot was developed and tested using:

- Windows
- BlueStacks
- Emulator/device: `emulator-5554`
- Screen resolution: `900 × 1600`

Your emulator may have a different ADB device name. That is fine, but you may need to change the bot configuration.

---

# 2. Download the Repository

Clone the repository:

```bash
git clone https://github.com/hx-cntrl/TheTowerBots.git
```

Or download the repository as a ZIP from GitHub and extract it.

Open the project directory.

The working bot is located in:

```text
v1.0-working/
```

The main program is:

```text
v1.0-working/tower_bot.py
```

---

# 3. Install Python

Download Python 3 from the official Python website:

https://www.python.org/downloads/

During installation on Windows:

### IMPORTANT

Make sure you check:

```text
Add python.exe to PATH
```

before clicking **Install Now**.

After installation, open PowerShell or Command Prompt and verify:

```powershell
python --version
```

You should see a Python 3.x version.

If `python` is not recognized, restart your terminal and try again.

---

# 4. Install the Required Python Packages

Open PowerShell or Command Prompt in the project directory.

Install the required packages used by the bot:

```powershell
python -m pip install pillow pytesseract
```

If the bot reports another missing Python module when starting, install the missing dependency with:

```powershell
python -m pip install <package-name>
```

---

# 5. Install Tesseract OCR

The bot uses **Tesseract OCR** to read game information from screenshots.

Install Tesseract OCR for Windows.

After installation, verify that Tesseract is available.

If the bot cannot find Tesseract automatically, open `tower_bot.py` and look for the Tesseract configuration.

You may need to change the path to match your installation.

A common Windows installation path is:

```text
C:\Program Files\Tesseract-OCR\tesseract.exe
```

Do not assume your installation path is identical.

---

# 6. Install Android ADB Platform Tools

Download the official Android SDK Platform Tools:

https://developer.android.com/tools/releases/platform-tools

Extract the Platform Tools somewhere convenient.

For example:

```text
C:\platform-tools\
```

Inside that folder you should have:

```text
adb.exe
```

and supporting files.

You can either:

### Option A — Put ADB in your PATH

Add the Platform Tools directory to your Windows PATH.

Then this should work from any terminal:

```powershell
adb version
```

### Option B — Use the ADB executable from the bot directory

If the project already contains the required local ADB files, the bot may use those files depending on its current configuration.

Do not commit your local ADB binaries to GitHub.

The repository's `.gitignore` intentionally excludes local ADB/runtime files.

---

# 7. Enable ADB Debugging in BlueStacks

Open BlueStacks.

The exact menu names can vary between BlueStacks versions.

Look for the Android/Developer/ADB settings and enable:

```text
ADB Debugging
```

BlueStacks must be running before attempting to connect with ADB.

---

# 8. Find Your Emulator's ADB Device Name

This step is extremely important.

Open PowerShell or Command Prompt and run:

```powershell
adb devices
```

You should see something similar to:

```text
List of devices attached
emulator-5554    device
```

The important part is:

```text
emulator-5554
```

Your device may have a different name.

For example:

```text
emulator-5556
```

or another identifier.

### Make sure the device says:

```text
device
```

not:

```text
offline
```

or:

```text
unauthorized
```

If it says `unauthorized`, check the emulator for an authorization prompt.

---

# 9. Make Sure the Bot Uses the Correct Emulator

Open:

```text
v1.0-working/tower_bot.py
```

in a text editor such as Notepad.

Find the ADB/device configuration.

The bot currently expects:

```text
emulator-5554
```

If `adb devices` shows a different device name, change the bot's configured device identifier to match your emulator.

For example, if ADB reports:

```text
emulator-5556    device
```

the bot needs to use:

```text
emulator-5556
```

### IMPORTANT

Do not blindly replace every occurrence of a number in the Python file.

Only change the variable/setting that defines the ADB device.

---

# 10. Verify the Emulator Screen Resolution

The current bot was developed around a:

```text
900 × 1600
```

screen.

This matters because the bot uses screen coordinates for:

- OCR regions
- tab selection
- purchase taps
- Retry
- other UI interactions

If your emulator uses a different resolution or display scaling, the coordinates may no longer line up with the intended UI.

Before modifying coordinates, confirm the actual screenshot dimensions.

The bot's debugging screenshot is:

```text
bot_screenshot.png
```

when generated by the current version.

Use the original 900 × 1600 screenshot when determining coordinates.

Do not estimate coordinates from a resized screenshot displayed on screen.

---

# 11. Set Up The Tower

Before starting the bot:

1. Start BlueStacks.
2. Open The Tower.
3. Load into the appropriate game state.
4. Make sure the bot's intended upgrade is visible.
5. Confirm the Defense tab is accessible.
6. Confirm the emulator is displaying the expected 900 × 1600 layout.
7. Make sure ADB reports the emulator as `device`.

The current bot is designed around farming:

```text
Defense Absolute
```

---

# 12. Start the Bot

Open PowerShell or Command Prompt.

Navigate to the project directory.

For example:

```powershell
cd "C:\path\to\TheTowerBots\v1.0-working"
```

Then run:

```powershell
python tower_bot.py
```

You should see the bot begin printing status information.

The bot will take screenshots, perform OCR, and make decisions based on the detected game state.

---

# 13. First Test Run

Do **not** immediately leave the bot running unattended.

Watch the first run.

Confirm that the bot:

- Connects to the correct emulator.
- Reads cash.
- Reads coins.
- Reads the wave.
- Reads Defense Absolute cost.
- Selects the Defense tab when required.
- Purchases Defense Absolute when appropriate.
- Detects Game Stats/Game Over.
- Taps Retry when appropriate.
- Confirms that a new run has actually started.
- Selects the Defense tab again after restarting.
- Continues running.

If anything looks wrong, stop the bot before allowing it to continue making automated taps.

---

# 14. Logs

The bot produces two primary CSV logs.

## Detailed Log

```text
tower_bot_log_v2.csv
```

This contains detailed readings/events during bot operation.

## Run Summary

```text
tower_bot_runs.csv
```

This contains run-level information.

These files are useful for determining whether OCR and automation are behaving correctly.

---

# 15. Permanent Run Counter

The bot maintains its run number using:

```text
run_counter.txt
```

This file is intentionally local and ignored by Git.

It allows run numbering to continue across bot restarts rather than resetting every time the program is launched.

**Do not delete this file if you want the run counter to continue.**

If you intentionally want to reset the counter, make a backup first and understand that doing so changes the run numbering.

---

# 16. Troubleshooting ADB

If the bot cannot connect to the emulator:

First run:

```powershell
adb devices
```

If no device appears:

1. Make sure BlueStacks is running.
2. Make sure ADB debugging is enabled.
3. Restart ADB:

```powershell
adb kill-server
adb start-server
adb devices
```

4. Confirm the emulator appears as:

```text
device
```

5. Confirm the device name matches the bot configuration.

---

# 17. Troubleshooting Python

If:

```powershell
python --version
```

does not work:

- Reinstall Python.
- Make sure "Add Python to PATH" was enabled.
- Restart PowerShell.

If a module is missing, the error will generally say:

```text
ModuleNotFoundError
```

Install the required package with:

```powershell
python -m pip install <package-name>
```

---

# 18. Troubleshooting OCR

If OCR readings are incorrect:

**Do not immediately change random coordinates.**

First capture the bot's screenshot and inspect the original:

```text
900 × 1600
```

image.

OCR regions should be as small and specific as practical.

The current verified coordinate documentation is maintained separately in:

```text
OCR_COORDINATES.md
```

Do not replace verified coordinates with guesses.

---

# 19. Making Changes to the Bot

The main source file is:

```text
v1.0-working/tower_bot.py
```

Before modifying it:

1. Make sure you are working from the current GitHub checkpoint.
2. Make a new Git branch for substantial changes.
3. Make the smallest logical change possible.
4. Preserve existing functionality.
5. Syntax-check the Python file.
6. Test the change.
7. Review the logs.
8. Commit the working version.
9. Push the branch to GitHub.

Never assume an older copy of `tower_bot.py` is current.

---

# 20. Syntax Checking

Before running a modified bot, syntax-check it:

```powershell
python -m py_compile tower_bot.py
```

If there is no output, the syntax check passed.

If Python reports an error, fix the error before running the bot.

---

# 21. Git Branches

The repository uses branches for development.

Current checkpoints include:

```text
master
coin-tracking
csv-logging
```

Do not directly modify established checkpoints.

For substantial new work, create a new branch.

For example:

```powershell
git checkout -b feature-name
```

After testing:

```powershell
git add .
git commit -m "Describe the change"
git push -u origin feature-name
```

---

# 22. Current Architecture

The bot currently specializes in Defense Absolute farming.

The long-term goal is to make the farming target configurable.

Eventually, a user should be able to select an upgrade before starting the bot, such as:

```text
Defense Absolute
Health
Attack Speed
```

The selected target could determine:

- Which game tab is opened.
- Which OCR region is used.
- Which cost is monitored.
- Which purchase location is used.
- Which verification behavior is required.

This functionality is planned but is **not currently implemented**.

---

# 23. Current Known Limitations

OCR can occasionally misread values.

Known examples include:

- Confusing `1`, `7`, and `T` in coin readings.
- Reading only part of a multi-digit wave number.
- Temporary OCR failures during screen transitions.

The current bot uses stable readings and safety logic, but occasional OCR errors can still occur.

Future OCR validation/outlier rejection is planned.

---

# 24. Safety Philosophy

The bot should prefer stopping over making an uncertain automated action.

In particular:

- If Game Stats/Game Over is detected, do not continue purchasing.
- If a restart cannot be confirmed, stop rather than blindly tapping.
- Randomized purchase taps must remain inside the verified purchase region.
- Do not expand OCR regions without testing what other text the OCR can see.

If the game UI changes significantly, assume the bot needs to be revalidated before unattended use.

---

# 25. Project Documentation

Additional documentation:

```text
TODO.md
OCR_COORDINATES.md
ARCHITECTURE.md
```

These documents describe the development roadmap, verified screen geometry, and current bot design.

---

# 26. Contributing / Development Philosophy

The project prioritizes:

1. Reliability
2. Preservation of working functionality
3. Small, testable changes
4. Verified OCR coordinates
5. Safe failure behavior
6. Useful logging
7. Reproducible Git checkpoints

Before adding a feature, determine whether it belongs on the project TODO list.

Do not replace working code simply because a different implementation looks cleaner unless there is a demonstrated benefit.

---

# 27. Quick Start

For experienced users:

```powershell
adb devices
cd "C:\path\to\TheTowerBots\v1.0-working"
python -m py_compile tower_bot.py
python tower_bot.py
```

Confirm:

```text
ADB device = correct emulator
The Tower = running
Screen = expected resolution
Target = Defense Absolute
```

Then monitor the first run before leaving the bot unattended.

---

## Disclaimer

This is an unofficial automation project and is not affiliated with or endorsed by the developers or publishers of The Tower or BlueStacks.

Game behavior, UI layouts, emulator behavior, and OCR results may change over time. Use the project at your own discretion.
