import subprocess
import time
import random
import csv
import os
import re
import statistics
from datetime import datetime
from PIL import Image, ImageEnhance
from io import BytesIO
import pytesseract


# ============================================================
# DEFENSE ABSOLUTE BOT
# CONTINUOUS FARMING / RETRY MODE
#
#
# Current:
#   Run #001
# ============================================================


# ============================================================
# DEVICE / OCR
# ============================================================

DEVICE = "emulator-5554"

# Locate ADB in the same folder as the bot

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ADB_PATH = os.path.join(SCRIPT_DIR, "adb.exe")

# ============================================================
# EXTERNAL TOOLS
# ============================================================

# Look for adb.exe in the project folder, then one folder up.
# This allows the bot to be launched from v1.0-working
# without requiring adb to be in the Windows PATH.

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

ADB_CANDIDATES = [
    os.path.join(SCRIPT_DIR, "adb.exe"),
    os.path.join(SCRIPT_DIR, "..", "adb.exe"),
]

ADB_PATH = None

for candidate in ADB_CANDIDATES:
    candidate = os.path.abspath(candidate)

    if os.path.exists(candidate):
        ADB_PATH = candidate
        break

if ADB_PATH is None:
    ADB_PATH = "adb"

TESSERACT = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

pytesseract.pytesseract.tesseract_cmd = TESSERACT



# ============================================================
# RUN NUMBER / PERMANENT RUN COUNTER
#
# The counter survives bot restarts.
# If the counter file is missing, the bot reads the highest
# run number already present in the detailed CSV and continues
# from there.
# ============================================================

SCRIPT_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

RUN_COUNTER_FILE = os.path.join(
    SCRIPT_DIR,
    "run_counter.txt"
)


def get_highest_logged_run():

    highest = 0

    if not os.path.exists(LOG_FILE):

        return highest


    try:

        with open(
            LOG_FILE,
            "r",
            newline="",
            encoding="utf-8"
        ) as file:

            reader = csv.reader(
                file
            )

            next(
                reader,
                None
            )


            for row in reader:

                if not row:

                    continue


                match = re.search(
                    r"#?(\d+)",
                    row[0]
                )


                if match:

                    highest = max(
                        highest,
                        int(
                            match.group(1)
                        )
                    )


    except Exception as e:

        print(
            f"WARNING: Could not read existing "
            f"run numbers: {e}"
        )


    return highest


def load_run_number():

    highest_logged = (
        get_highest_logged_run()
    )

    counter_value = 0


    if os.path.exists(
        RUN_COUNTER_FILE
    ):

        try:

            with open(
                RUN_COUNTER_FILE,
                "r",
                encoding="utf-8"
            ) as file:

                counter_value = int(
                    file.read().strip()
                )

        except (
            ValueError,
            OSError
        ):

            counter_value = 0


    # Never allow the counter to go backward.
    current = max(
        highest_logged + 1,
        counter_value
    )


    # Reserve the next run number immediately.
    # This prevents a crash/restart from reusing
    # the same run number.
    try:

        with open(
            RUN_COUNTER_FILE,
            "w",
            encoding="utf-8"
        ) as file:

            file.write(
                str(current + 1)
            )

    except OSError as e:

        print(
            f"WARNING: Could not save run counter: {e}"
        )


    return current


def reserve_next_run_number(
    next_run
):

    try:

        with open(
            RUN_COUNTER_FILE,
            "w",
            encoding="utf-8"
        ) as file:

            file.write(
                str(next_run + 1)
            )

    except OSError as e:

        print(
            f"WARNING: Could not update run counter: {e}"
        )


CURRENT_RUN = None


# ============================================================
# LOG FILE
# ============================================================

LOG_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "tower_bot_log_v2.csv"
)


# Load the next permanent run number only after LOG_FILE
# has been defined so an existing CSV can be inspected.
CURRENT_RUN = load_run_number()


# ============================================================
# RUN SUMMARY CSV
# ============================================================

RUN_SUMMARY_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "tower_bot_runs.csv"
)


# ============================================================
# DEFENSE ABSOLUTE PURCHASE AREA
#
# Randomized tap area.
#
# We intentionally stay to the RIGHT of the upgrade name
# so the bot doesn't accidentally open the description.
# ============================================================

BUY_X_MIN = 710
BUY_X_MAX = 780

BUY_Y_MIN = 1260
BUY_Y_MAX = 1340


# ============================================================
# RETRY BUTTON
#
# 900 x 1600 screen
#
# Game Stats screen:
#
# RETRY button approximately:
# X = 70 - 430
# Y = 1165 - 1275
# ============================================================

RETRY_X = 250
RETRY_Y = 1225


# ============================================================
# DEFENSE TAB
#
# 900 x 1600 screen.
# The shield tab is the second tab along the bottom.
# ============================================================

DEFENSE_TAB_X = 335
DEFENSE_TAB_Y = 1560


# ============================================================
# TIMING
# ============================================================

NORMAL_CHECK_INTERVAL = 5

CLOSE_CHECK_INTERVAL = 2

DEATH_CHECK_INTERVAL = 1

PURCHASE_WAIT = 0.8

VERIFY_ATTEMPTS = 4

VERIFY_RETRY_DELAY = 0.7

RETRY_WAIT = 1.5

NEW_RUN_WAIT = 2.5


# ============================================================
# OCR STABILITY
# ============================================================

READINGS_REQUIRED = 3

CASH_MIN_VALID = 2

COST_MIN_VALID = 2


# ============================================================
# CASH SANITY
#
# Prevent an OCR hallucination such as:
#
# $3.31K
# $34.00K
# $3.70K
#
# from being treated as real.
# ============================================================

MAX_CASH_MULTIPLIER = 4.0

MAX_REASONABLE_CASH = 500000


# ============================================================
# RUN STATISTICS
# ============================================================

run_start_time = None

highest_wave = None

last_known_wave = None

starting_cash = None

ending_cash = None

starting_coins = None

ending_coins = None

last_known_coins = None

successful_purchases = 0

failed_purchases = 0


# ============================================================
# CREATE LOG
# ============================================================

def initialize_log():

    expected_header = [
        "run_id",
        "timestamp",
        "wave",
        "cash",
        "defense_absolute_cost",
        "amount_needed",
        "action",
        "tap_x",
        "tap_y",
        "result",
        "new_cash",
        "new_defense_absolute_cost",
        "check_interval",
        "coins",
        "coins_earned",
        "coins_per_hour"
    ]


    if not os.path.exists(
        LOG_FILE
    ):

        with open(
            LOG_FILE,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(
                file
            )

            writer.writerow(
                expected_header
            )

        return


    # Older versions of the bot wrote the coin value into
    # the column that was labeled coins_earned because the
    # "coins" header was missing. The data rows themselves
    # already contain the correct number of fields.
    #
    # Repair only the header so existing historical data
    # remains usable.
    try:

        with open(
            LOG_FILE,
            "r",
            newline="",
            encoding="utf-8"
        ) as file:

            rows = list(
                csv.reader(file)
            )


        if not rows:

            rows = [
                expected_header
            ]


        elif (
            "coins" not in rows[0]
            and len(rows[0]) == 15
        ):

            rows[0] = (
                rows[0][:13]
                + ["coins"]
                + rows[0][13:]
            )


        elif rows[0] != expected_header:

            # If the header is older but still structurally
            # compatible, bring it to the current layout.
            if len(rows[0]) < len(expected_header):

                while len(rows[0]) < len(
                    expected_header
                ):

                    rows[0].append("")

                rows[0] = expected_header


        if rows[0] != expected_header:

            return


        with open(
            LOG_FILE,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(
                file
            )

            writer.writerows(
                rows
            )


    except Exception as e:

        print(
            f"WARNING: Could not verify log header: {e}"
        )


def initialize_run_summary():

    header = [
        "run",
        "start_time",
        "end_time",
        "duration",
        "starting_cash",
        "ending_cash",
        "starting_coins",
        "ending_coins",
        "coins_earned",
        "coins_per_hour",
        "final_wave",
        "successful_purchases",
        "failed_purchases",
        "result"
    ]


    if not os.path.exists(
        RUN_SUMMARY_FILE
    ):

        with open(
            RUN_SUMMARY_FILE,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(
                file
            )

            writer.writerow(
                header
            )


def write_run_summary(
    reason
):

    if run_start_time is None:

        return


    end_time = datetime.now()

    elapsed_seconds = (
        end_time - run_start_time
    ).total_seconds()


    coins_earned = None

    coins_per_hour = None


    if (
        starting_coins is not None
        and
        ending_coins is not None
    ):

        coins_earned = max(
            ending_coins - starting_coins,
            0
        )


        if elapsed_seconds > 0:

            coins_per_hour = (
                coins_earned
                /
                elapsed_seconds
                *
                3600
            )


    with open(
        RUN_SUMMARY_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(
            file
        )

        writer.writerow([
            f"#{CURRENT_RUN:03d}",
            run_start_time.strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            end_time.strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            str(
                end_time - run_start_time
            ),
            (
                starting_cash
                if starting_cash is not None
                else ""
            ),
            (
                ending_cash
                if ending_cash is not None
                else ""
            ),
            (
                starting_coins
                if starting_coins is not None
                else ""
            ),
            (
                ending_coins
                if ending_coins is not None
                else ""
            ),
            (
                coins_earned
                if coins_earned is not None
                else ""
            ),
            (
                coins_per_hour
                if coins_per_hour is not None
                else ""
            ),
            (
                highest_wave
                if highest_wave is not None
                else ""
            ),
            successful_purchases,
            failed_purchases,
            reason
        ])


# ============================================================
# LOG EVENT
# ============================================================

def write_log(
    run_id,
    wave=None,
    cash=None,
    cost=None,
    amount_needed=None,
    action="",
    tap_x="",
    tap_y="",
    result="",
    new_cash=None,
    new_cost=None,
    check_interval=""
):

    timestamp = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )


    with open(
        LOG_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(
            file
        )

        writer.writerow([
            f"#{run_id:03d}",
            timestamp,
            wave if wave is not None else "",
            cash if cash is not None else "",
            cost if cost is not None else "",
            amount_needed if amount_needed is not None else "",
            action,
            tap_x,
            tap_y,
            result,
            new_cash if new_cash is not None else "",
            new_cost if new_cost is not None else "",
            check_interval,
            last_known_coins if last_known_coins is not None else "",
            "",
            ""
        ])


# ============================================================
# SCREENSHOT
# ============================================================

def screenshot():

    data = subprocess.check_output([
        ADB_PATH,
        "-s",
        DEVICE,
        "exec-out",
        "screencap",
        "-p"
    ])

    return Image.open(
        BytesIO(data)
    )


# ============================================================
# TAP
# ============================================================

def tap(x, y):

    print(
        f"Tapping ({x}, {y})..."
    )

    subprocess.run([
        ADB_PATH,
        "-s",
        DEVICE,
        "shell",
        "input",
        "tap",
        str(x),
        str(y)
    ], check=True)


# ============================================================
# RANDOM BUY LOCATION
# ============================================================

def random_buy_location():

    x = random.randint(
        BUY_X_MIN,
        BUY_X_MAX
    )

    y = random.randint(
        BUY_Y_MIN,
        BUY_Y_MAX
    )

    return x, y


# ============================================================
# CASH OCR
# ============================================================

def read_cash(img):

    crop = img.crop(
        (0, 0, 300, 100)
    )

    crop = crop.resize(
        (1200, 400)
    )

    crop = crop.convert(
        "L"
    )

    crop = ImageEnhance.Contrast(
        crop
    ).enhance(2)

    text = pytesseract.image_to_string(
        crop,
        config=(
            "--psm 7 "
            "-c tessedit_char_whitelist="
            "0123456789.$KkMmBbTt"
        )
    ).strip()

    print(
        "Raw cash OCR:",
        repr(text)
    )

    cleaned = text

    cleaned = cleaned.replace(
        "S",
        "5"
    )

    cleaned = cleaned.replace(
        "I",
        "1"
    )

    cleaned = cleaned.replace(
        "l",
        "1"
    )

    cleaned = cleaned.replace(
        "O",
        "0"
    )

    cleaned = cleaned.replace(
        "o",
        "0"
    )

    cleaned = cleaned.replace(
        " ",
        ""
    )

    print(
        "Cleaned cash OCR:",
        repr(cleaned)
    )

    match = re.search(
        r"(\d+(?:\.\d+)?)([KMBT])?",
        cleaned,
        re.IGNORECASE
    )

    if not match:
        return None

    value = float(
        match.group(1)
    )

    suffix = match.group(2)

    multipliers = {
        "K": 1_000,
        "M": 1_000_000,
        "B": 1_000_000_000,
        "T": 1_000_000_000_000
    }

    if suffix:
        value *= multipliers[
            suffix.upper()
        ]

    return value


# ============================================================
# COIN OCR
#
# Tight crop from the top-left coin counter.
# The supplied reference crop is 226 x 73 pixels.
# ============================================================

COIN_CROP_BOX = (20, 85, 246, 158)
COIN_TEXT_OFFSET = (45, 0, 226, 73)

def read_coins(img):

    global last_known_coins


    crop = img.crop(
        COIN_CROP_BOX
    )

    crop = crop.crop(
        COIN_TEXT_OFFSET
    )

    crop = crop.resize(
        (1086, 438)
    )

    crop = crop.convert(
        "L"
    )

    crop = ImageEnhance.Contrast(
        crop
    ).enhance(2)


    text = pytesseract.image_to_string(
        crop,
        config=(
            "--psm 7 "
            "-c tessedit_char_whitelist="
            "0123456789.KkMmBbTt"
        )
    ).strip()


    print(
        "Raw coin OCR:",
        repr(text)
    )


    cleaned = (
        text
        .replace("O", "0")
        .replace("o", "0")
        .replace(" ", "")
    )


    print(
        "Cleaned coin OCR:",
        repr(cleaned)
    )


    match = re.search(
        r"(\d+(?:\.\d+)?)([KMBT])",
        cleaned,
        re.IGNORECASE
    )


    if not match:

        print(
            "Coin OCR rejected: "
            "invalid format"
        )

        return None


    value = float(
        match.group(1)
    )


    multipliers = {
        "K": 1_000,
        "M": 1_000_000,
        "B": 1_000_000_000,
        "T": 1_000_000_000_000
    }


    coins = (
        value
        * multipliers[
            match.group(2).upper()
        ]
    )


    # --------------------------------------------------------
    # COIN OCR SANITY CHECK
    #
    # During a run, coins should not suddenly jump to a wildly
    # different value because of a bad OCR result.
    # --------------------------------------------------------

    if last_known_coins is not None:

        if coins < last_known_coins:

            print(
                f"Coin OCR rejected: "
                f"{coins:,.0f} < "
                f"{last_known_coins:,.0f}"
            )

            return None


        if coins > last_known_coins * 2:

            print(
                f"Coin OCR rejected: "
                f"{coins:,.0f} is more than "
                f"2x previous reading "
                f"({last_known_coins:,.0f})"
            )

            return None


    last_known_coins = coins


    print(
        f"Validated coins: {coins:,.0f}"
    )


    return coins

# ============================================================
# DEFENSE ABSOLUTE COST OCR
# ============================================================

def read_defense_absolute_cost(img):

    box = img.crop(
        (450, 1150, 900, 1450)
    )

    price = box.crop(
        (250, 175, 430, 245)
    )

    price = price.resize(
        (1440, 560)
    )

    price = price.convert(
        "L"
    )

    price = ImageEnhance.Contrast(
        price
    ).enhance(2)

    text = pytesseract.image_to_string(
        price,
        config=(
            "--psm 7 "
            "-c tessedit_char_whitelist="
            "0123456789.$Kk"
        )
    ).strip()

    print(
        "Raw Defense Absolute price OCR:",
        repr(text)
    )

    match = re.search(
        r"\$?\s*"
        r"(\d+(?:\.\d+)?)"
        r"\s*[Kk]",
        text
    )

    if match:

        return (
            float(match.group(1))
            * 1000
        )

    match = re.search(
        r"\$?\s*"
        r"([\d,]+(?:\.\d+)?)",
        text
    )

    if match:

        number = match.group(1)

        number = number.replace(
            ",",
            ""
        )

        return float(number)

    return None


# ============================================================
# WAVE OCR
#
# The game calls it WAVE.
# ============================================================

def read_wave(img):

    # ========================================================
    # WAVE NUMBER CROP
    #
    # Screen resolution: 900 x 1600
    #
    # This crop contains the wave number only.
    # It is deliberately wide enough for 3-4 digit waves.
    # ========================================================

    crop = img.crop(
        (582, 865, 675, 900)
    )

    crop = crop.resize(
        (930, 350)
    )

    crop = crop.convert(
        "L"
    )

    crop = ImageEnhance.Contrast(
        crop
    ).enhance(2)

    text = pytesseract.image_to_string(
        crop,
        config=(
            "--psm 7 "
            "-c tessedit_char_whitelist="
            "0123456789"
        )
    ).strip()

    print(
        "Raw wave OCR:",
        repr(text)
    )

    match = re.search(
        r"\d+",
        text
    )

    if not match:

        print(
            "Wave OCR: no valid number found"
        )

        return None

    number = int(
        match.group(0)
    )

    print(
        "Cleaned wave OCR:",
        number
    )

    if 1 <= number <= 100000:

        return number

    return None


# ============================================================
# UPDATE WAVE
# ============================================================

def update_wave(wave):

    global highest_wave
    global last_known_wave

    if wave is None:

        return

    last_known_wave = wave

    if (
        highest_wave is None
        or
        wave > highest_wave
    ):

        highest_wave = wave

        print(
            f">>> NEW HIGH WAVE: "
            f"{highest_wave} <<<"
        )


# ============================================================
# GAME OVER DETECTION
#
# IMPORTANT:
#
# Cash is still visible on the Game Stats screen.
# Therefore cash cannot be used as the deciding factor.
#
# Instead we score OCR evidence:
#
# GAME STATS = 3 points
# RETRY      = 3 points
# HOME       = 1 point
#
# Score >= 3 means Game Stats is likely active.
# ============================================================

def detect_game_over(img):

    # --------------------------------------------------------
    # FULL SCREEN OCR
    # --------------------------------------------------------

    screen = img.resize(
        (1800, 3200)
    )

    screen = screen.convert(
        "L"
    )

    screen = ImageEnhance.Contrast(
        screen
    ).enhance(2.2)

    text = pytesseract.image_to_string(
        screen,
        config="--psm 11"
    )

    text_lower = text.lower()


    score = 0


    # --------------------------------------------------------
    # GAME STATS
    # --------------------------------------------------------

    if "game stats" in text_lower:

        score += 3

        print(
            "End-screen OCR: GAME STATS found"
        )


    # --------------------------------------------------------
    # RETRY
    # --------------------------------------------------------

    if "retry" in text_lower:

        score += 3

        print(
            "End-screen OCR: RETRY found"
        )


    # --------------------------------------------------------
    # HOME
    # --------------------------------------------------------

    if re.search(
        r"\bhome\b",
        text_lower
    ):

        score += 1

        print(
            "End-screen OCR: HOME found"
        )


    # --------------------------------------------------------
    # WAVE ON GAME STATS
    # --------------------------------------------------------

    if re.search(
        r"highest\s+wave",
        text_lower
    ):

        score += 2

        print(
            "End-screen OCR: HIGHEST WAVE found"
        )


    # --------------------------------------------------------
    # RESULT
    #
    # HIGHEST WAVE is strong evidence by itself because it is
    # specific to the Game Stats screen. In practice the OCR
    # may miss GAME STATS and RETRY while still reliably seeing
    # HIGHEST WAVE.
    #
    # Therefore:
    #
    #   score >= 2 = Game Stats detected
    #
    # This prevents the bot from treating the Game Stats screen
    # as normal gameplay and sending another purchase tap.
    # HOME alone remains insufficient because it only scores 1.
    # --------------------------------------------------------

    print(
        f"End-screen confidence score: "
        f"{score}"
    )


    if score >= 2:

        print()
        print(
            ">>> GAME STATS SCREEN DETECTED <<<"
        )

        return True


    return False


# ============================================================
# DEDICATED END-SCREEN CHECK
#
# We take several screenshots because the transition from
# gameplay -> Game Stats can happen between normal reads.
# ============================================================

def check_for_game_over():

    print()

    print(
        "Checking for Game Stats screen..."
    )


    for attempt in range(
        1,
        3
    ):

        print(
            f"Death-screen check "
            f"{attempt}/2"
        )


        try:

            img = screenshot()

        except Exception as e:

            print(
                f"Screenshot error: {e}"
            )

            time.sleep(
                DEATH_CHECK_INTERVAL
            )

            continue

        if detect_game_over(img):

            final_wave = read_wave(img)

            if final_wave is not None:

                update_wave(
                    final_wave
                )

            return (
                None,
                None,
                final_wave
                if final_wave is not None
                else last_known_wave,
                True
            )

# ============================================================
# READ GAME
# ============================================================

def read_game():

    img = screenshot()


    if detect_game_over(img):

        # Try to read the final wave directly from
        # the Game Stats screen before falling back
        # to the last live wave we observed.
        final_wave = read_wave(img)

        if final_wave is not None:

            update_wave(
                final_wave
            )

        return (
            None,
            None,
            final_wave
            if final_wave is not None
            else last_known_wave,
            None,
            True
        )


    cash = read_cash(
        img
    )

    cost = read_defense_absolute_cost(
        img
    )

    wave = read_wave(
        img
    )

    coins = read_coins(
        img
    )


    return (
        cash,
        cost,
        wave,
        coins,
        False
    )

# ============================================================
# VALID CASH
# ============================================================

def cash_values_are_reasonable(
    values
):

    if not values:

        return False


    for value in values:

        if value <= 0:

            return False

        if value > MAX_REASONABLE_CASH:

            return False


    # --------------------------------------------------------
    # Reject extreme single-reading hallucinations.
    # --------------------------------------------------------

    if len(values) >= 2:

        median_value = statistics.median(
            values
        )

        for value in values:

            if (
                value
                >
                median_value
                *
                MAX_CASH_MULTIPLIER
            ):

                print(
                    f"Rejecting suspicious "
                    f"cash reading: "
                    f"${value:,.0f}"
                )

                return False


    return True


# ============================================================
# STABLE READING
#
# CASH:
#   2 of 3 valid readings required.
#
# COST:
#   2 of 3 valid readings required.
#
# We use the MEDIAN of valid readings.
# ============================================================

def get_stable_reading():

    cash_readings = []

    cost_readings = []

    wave_readings = []

    coin_readings = []


    print()

    print(
        "Taking 3 readings..."
    )


    for i in range(
        READINGS_REQUIRED
    ):

        try:

            (
                cash,
                cost,
                wave,
                coins,
                game_over
            ) = read_game()


        except subprocess.CalledProcessError as e:

            print(
                f"ADB screenshot error: {e}"
            )

            cash = None
            cost = None
            wave = None
            coins = None
            game_over = False


        # ----------------------------------------------------
        # GAME OVER
        # ----------------------------------------------------

        if game_over:

            return (
                None,
                None,
                last_known_wave,
                coins,
                True
            )


        # ----------------------------------------------------
        # WAVE
        # ----------------------------------------------------

        if wave is not None:

            wave_readings.append(
                wave
            )

            update_wave(
                wave
            )


        # ----------------------------------------------------
        # CASH
        # ----------------------------------------------------

        if cash is not None:

            cash_readings.append(
                cash
            )


        # ----------------------------------------------------
        # COST
        # ----------------------------------------------------

        if cost is not None:

            cost_readings.append(
                cost
            )


        if coins is not None:

            coin_readings.append(
                coins
            )


        print(
            f"  Reading {i + 1}: "
            f"cash={cash}, "
            f"cost={cost}, "
            f"wave={wave}, "
            f"coins={coins}"
        )


        # ----------------------------------------------------
        # Don't unnecessarily delay the last reading.
        # ----------------------------------------------------

        if i < READINGS_REQUIRED - 1:

            time.sleep(
                0.35
            )


    # ========================================================
    # CASH VALIDATION
    # ========================================================

    print()

    print(
        f"Valid cash readings: "
        f"{len(cash_readings)}/3"
    )


    print(
        f"Valid cost readings: "
        f"{len(cost_readings)}/3"
    )


    # --------------------------------------------------------
    # Need at least 2 cash readings.
    # --------------------------------------------------------

    if len(cash_readings) < CASH_MIN_VALID:

        print(
            "Not enough valid cash readings."
        )

        # ----------------------------------------------------
        # Before giving up, check whether this is actually
        # the Game Stats screen.
        # ----------------------------------------------------

        if check_for_game_over():

            return (
                None,
                None,
                last_known_wave,
                None,
                True
            )


        return (
            None,
            None,
            last_known_wave,
            None,
            False
        )


    # --------------------------------------------------------
    # Need at least 2 cost readings.
    # --------------------------------------------------------

    if len(cost_readings) < COST_MIN_VALID:

        print(
            "Not enough valid Defense Absolute "
            "cost readings."
        )


        if check_for_game_over():

            return (
                None,
                None,
                last_known_wave,
                None,
                True
            )


        return (
            None,
            None,
            last_known_wave,
            None,
            False
        )


    # ========================================================
    # CASH SANITY
    # ========================================================

    if not cash_values_are_reasonable(
        cash_readings
    ):

        print(
            "Cash readings failed sanity check."
        )


        if check_for_game_over():

            return (
                None,
                None,
                last_known_wave,
                None,
                True
            )


        return (
            None,
            None,
            last_known_wave,
            None,
            False
        )


    # ========================================================
    # COST SANITY
    # ========================================================

    cost_median = statistics.median(
        cost_readings
    )


    cost_spread = (
        max(cost_readings)
        -
        min(cost_readings)
    )


    if cost_spread > 100:

        print(
            f"Defense Absolute cost "
            f"readings inconsistent: "
            f"{cost_readings}"
        )


        if check_for_game_over():

            return (
                None,
                None,
                last_known_wave,
                None,
                True
            )


        return (
            None,
            None,
            last_known_wave,
            None,
            False
        )


    # ========================================================
    # FINAL VALUES
    # ========================================================

    stable_cash = statistics.median(
        cash_readings
    )


    stable_cost = statistics.median(
        cost_readings
    )

    stable_coins = (
        statistics.median(coin_readings)
        if coin_readings
        else None
    )


    print()

    print(
        f"Stable cash: "
        f"${stable_cash:,.0f}"
    )

    print(
        f"Stable Def Abs cost: "
        f"${stable_cost:,.0f}"
    )

    if stable_coins is not None:

        print(
            f"Stable coins: "
            f"{stable_coins:,.0f}"
        )


    return (
        stable_cash,
        stable_cost,
        last_known_wave,
        stable_coins,
        False
    )


# ============================================================
# VERIFY PURCHASE
#
# IMPORTANT:
#
# If verification fails, we DO NOT immediately tap again.
#
# First we determine whether:
#
# A) purchase happened but OCR is slow
# B) game ended
# C) purchase really failed
# ============================================================

def verify_purchase(
    old_cost
):

    print()

    print(
        "Verifying purchase..."
    )


    time.sleep(
        PURCHASE_WAIT
    )


    last_cash = None

    last_cost = None


    for attempt in range(
        1,
        VERIFY_ATTEMPTS + 1
    ):

        print()

        print(
            f"Verification attempt "
            f"{attempt}/"
            f"{VERIFY_ATTEMPTS}"
        )


        try:

            img = screenshot()

        except Exception as e:

            print(
                f"Screenshot error: {e}"
            )

            time.sleep(
                VERIFY_RETRY_DELAY
            )

            continue


        # ----------------------------------------------------
        # FIRST CHECK FOR GAME OVER
        # ----------------------------------------------------

        if detect_game_over(img):

            print()

            print(
                ">>> GAME ENDED DURING "
                "PURCHASE VERIFICATION <<<"
            )

            return (
                False,
                None,
                None,
                True
            )


        # ----------------------------------------------------
        # READ NEW COST
        # ----------------------------------------------------

        new_cost = read_defense_absolute_cost(
            img
        )

        wave = read_wave(
            img
        )

        update_wave(
            wave
        )


        # ----------------------------------------------------
        # READ CASH
        #
        # Cash is useful for logging, but NOT used to decide
        # whether the purchase happened.
        # ----------------------------------------------------

        new_cash = read_cash(
            img
        )

        if new_cash is not None:

            last_cash = new_cash


        last_cost = new_cost


        print(
            f"Verification cash: "
            f"{new_cash}"
        )

        print(
            f"Verification cost: "
            f"{new_cost}"
        )


        # ====================================================
        # PURCHASE CONFIRMED
        # ====================================================

        if (
            new_cost is not None
            and
            new_cost > old_cost
        ):

            print()

            print(
                ">>> PURCHASE CONFIRMED <<<"
            )

            print(
                f"Cost increased: "
                f"${old_cost:,.0f} → "
                f"${new_cost:,.0f}"
            )


            return (
                True,
                last_cash,
                new_cost,
                False
            )


        # ====================================================
        # NO PRICE CHANGE
        # ====================================================

        print(
            "Purchase not confirmed yet."
        )


        # ----------------------------------------------------
        # Before waiting again, check if screen changed into
        # Game Stats.
        # ----------------------------------------------------

        if attempt >= 2:

            if check_for_game_over():

                return (
                    False,
                    last_cash,
                    last_cost,
                    True
                )


        if attempt < VERIFY_ATTEMPTS:

            time.sleep(
                VERIFY_RETRY_DELAY
            )


    # ========================================================
    # FINAL SAFETY CHECK
    # ========================================================

    print()

    print(
        ">>> PURCHASE NOT CONFIRMED <<<"
    )


    if check_for_game_over():

        return (
            False,
            last_cash,
            last_cost,
            True
        )


    print(
        "No Game Stats screen detected."
    )

    print(
        "No additional purchase tap will be made."
    )


    return (
        False,
        last_cash,
        last_cost,
        False
    )


# ============================================================
# RETRY RUN
# ============================================================

def select_defense_tab():

    print()

    print(
        ">>> SELECTING DEFENSE TAB <<<"
    )

    tap(
        DEFENSE_TAB_X,
        DEFENSE_TAB_Y
    )

    time.sleep(
        0.75
    )


def retry_run():

    global CURRENT_RUN


    print()

    print(
        "=========================================="
    )

    print(
        "             RUN ENDED"
    )

    print(
        "=========================================="
    )

    print(
        f"Run #{CURRENT_RUN:03d}"
    )

    print(
        f"Highest Wave: "
        f"{highest_wave}"
    )

    print()


    write_log(
        run_id=CURRENT_RUN,
        wave=highest_wave,
        action="RUN_END",
        result="GAME_STATS_DETECTED"
    )


    time.sleep(
        RETRY_WAIT
    )


    # ========================================================
    # RETRY TAP
    # ========================================================

    print(
        ">>> TAPPING RETRY <<<"
    )

    tap(
        RETRY_X,
        RETRY_Y
    )

    print(
        "Retry command sent."
    )


    # ========================================================
    # VERIFY NEW RUN
    #
    # IMPORTANT:
    # Do NOT require wave OCR to confirm the restart.
    # The wave can be temporarily unreadable during the
    # transition into a new run.
    #
    # Instead we require:
    #   1. Game Stats is gone.
    #   2. Cash is readable.
    #   3. Cash is observed on two consecutive checks.
    #
    # Wave OCR remains useful evidence, but it is NOT the
    # gatekeeper for restarting the bot.
    # ========================================================

    time.sleep(
        NEW_RUN_WAIT
    )

    valid_cash_readings = 0
    previous_cash = None


    for attempt in range(
        1,
        8
    ):

        print(
            f"Checking new run "
            f"({attempt}/7)..."
        )

        try:

            img = screenshot()


            # ------------------------------------------------
            # If still Game Stats, the retry did not register.
            # ------------------------------------------------

            if detect_game_over(img):

                print(
                    "Still on Game Stats screen."
                )

                valid_cash_readings = 0
                previous_cash = None

                time.sleep(
                    1
                )

                continue


            cash = read_cash(
                img
            )

            wave = read_wave(
                img
            )


            print(
                f"Restart check: "
                f"cash={cash}, "
                f"wave={wave}"
            )


            if cash is not None:

                valid_cash_readings += 1

                if previous_cash is not None:

                    if cash != previous_cash:

                        print(
                            "Cash changed between "
                            "restart checks."
                        )

                previous_cash = cash

            else:

                valid_cash_readings = 0
                previous_cash = None


            # ------------------------------------------------
            # Two valid gameplay cash readings are enough to
            # prove that the new run is active. Wave OCR is
            # deliberately not required here.
            # ------------------------------------------------

            if valid_cash_readings >= 2:

                print()

                print(
                    ">>> NEW RUN DETECTED <<<"
                )

                print(
                    "Gameplay confirmed by "
                    "repeated cash readings."
                )


                # --------------------------------------------
                # The game can return to the default Attack
                # tab after Retry. Select Defense before the
                # normal farming loop resumes.
                # --------------------------------------------

                select_defense_tab()

                return True


        except Exception as e:

            print(
                f"Verification error: {e}"
            )

            valid_cash_readings = 0
            previous_cash = None


        time.sleep(
            1
        )


    print()

    print(
        ">>> COULD NOT CONFIRM NEW RUN <<<"
    )

    print(
        "Run number will NOT increment."
    )

    return False


# ============================================================
# RESET RUN STATS
# ============================================================

def reset_run_stats():

    global run_start_time
    global highest_wave
    global last_known_wave
    global starting_cash
    global ending_cash
    global starting_coins
    global ending_coins
    global last_known_coins
    global successful_purchases
    global failed_purchases


    run_start_time = datetime.now()

    highest_wave = None

    last_known_wave = None

    starting_cash = None

    ending_cash = None

    starting_coins = None

    ending_coins = None

    last_known_coins = None

    successful_purchases = 0

    failed_purchases = 0


# ============================================================
# LOG RUN START
# ============================================================

def log_run_start():

    print()

    print(
        "=========================================="
    )

    print(
        f"          STARTING RUN #{CURRENT_RUN:03d}"
    )

    print(
        "=========================================="
    )

    print()


    write_log(
        run_id=CURRENT_RUN,
        action="RUN_START",
        result="RUN_STARTED"
    )


# ============================================================
# RUN SUMMARY
# ============================================================

def print_run_summary(
    reason
):

    if run_start_time is None:

        return


    elapsed = (
        datetime.now()
        -
        run_start_time
    )


    # Write exactly one clean summary row for this run.
    write_run_summary(
        reason
    )


    print()

    print(
        "=========================================="
    )

    print(
        f"          RUN #{CURRENT_RUN:03d}"
    )

    print(
        "             COMPLETE"
    )

    print(
        "=========================================="
    )

    print()

    print(
        f"Highest Wave: "
        f"{highest_wave}"
    )

    print(
        f"Successful Purchases: "
        f"{successful_purchases}"
    )

    print(
        f"Failed/Unverified: "
        f"{failed_purchases}"
    )

    print()

    print(
        f"Starting Cash: "
        f"{starting_cash}"
    )

    print(
        f"Ending Cash: "
        f"{ending_cash}"
    )

    print()

    print(
        f"Starting Coins: "
        f"{starting_coins}"
    )

    print(
        f"Ending Coins: "
        f"{ending_coins}"
    )

    coins_earned = None
    coins_per_hour = None

    if (
        starting_coins is not None
        and ending_coins is not None
    ):

        coins_earned = max(
            ending_coins - starting_coins,
            0
        )

        elapsed_seconds = elapsed.total_seconds()

        if elapsed_seconds > 0:

            coins_per_hour = (
                coins_earned
                / elapsed_seconds
                * 3600
            )

    print()

    print(
        f"Coins Earned: "
        f"{coins_earned}"
    )

    print(
        f"Coins / Hour: "
        f"{coins_per_hour:,.0f}"
        if coins_per_hour is not None
        else "Coins / Hour: None"
    )

    print()

    print(
        f"Run Time: "
        f"{elapsed}"
    )

    print()

    print(
        f"Reason: "
        f"{reason}"
    )

    print()

    print(
        "=========================================="
    )


# ============================================================
# INITIALIZE
# ============================================================

initialize_log()

initialize_run_summary()

reset_run_stats()


print(
    "=========================================="
)

print(
    "       DEFENSE ABSOLUTE BOT"
)

print(
    "       CONTINUOUS FARMING MODE"
)

print(
    "=========================================="
)

print()

print(
    f"Starting at Run #{CURRENT_RUN:03d}"
)

print(
    "Retry mode: ENABLED"
)

print(
    "Automatic restart: ENABLED"
)

print(
    "Wave tracking: ENABLED"
)

print(
    "Coin OCR: ENABLED"
)

print(
    "2/3 cash OCR: ENABLED"
)

print(
    "2/3 cost OCR: ENABLED"
)

print(
    "Death-screen safety: ENABLED"
)

print(
    "Randomized purchase taps: ENABLED"
)

print()

print(
    "Device:",
    DEVICE
)

print()

print(
    "Log file:"
)

print(
    LOG_FILE
)

print()

print(
    "Press Ctrl+C to stop the bot."
)

print()


# ============================================================
# START RUN #003
# ============================================================

log_run_start()


# ============================================================
# MAIN LOOP
# ============================================================

try:

    while True:

        print()

        print(
            "------------------------------------------"
        )

        print(
            f"Run #{CURRENT_RUN:03d} | "
            f"Wave: {last_known_wave} | "
            f"Purchases: {successful_purchases} | "
            f"Failed: {failed_purchases}"
        )


        # ====================================================
        # READ GAME
        # ====================================================

        (
            cash,
            cost,
            wave,
            coins,
            game_over
        ) = get_stable_reading()


        # ====================================================
        # GAME OVER
        # ====================================================

        if game_over:

            if coins is not None:

                last_known_coins = coins
                ending_coins = coins

            print_run_summary(
                "GAME_STATS_DETECTED"
            )


            success = retry_run()


            if not success:

                print()

                print(
                    "Automatic retry could not "
                    "be confirmed."
                )

                print(
                    "Stopping bot for safety."
                )


                write_log(
                    run_id=CURRENT_RUN,
                    wave=highest_wave,
                    action="BOT_STOP",
                    result="RETRY_NOT_CONFIRMED"
                )


                break


            # ------------------------------------------------
            # ONLY NOW increment run number.
            # ------------------------------------------------

            CURRENT_RUN += 1

            reserve_next_run_number(
                CURRENT_RUN
            )

            reset_run_stats()

            log_run_start()


            print()

            print(
                f">>> NOW RUNNING "
                f"RUN #{CURRENT_RUN:03d} <<<"
            )


            continue


        # ====================================================
        # BAD READING
        # ====================================================

        if (
            cash is None
            or
            cost is None
        ):

            print()

            print(
                "No reliable reading."
            )

            print(
                "NO ACTION TAKEN."
            )


            write_log(
                run_id=CURRENT_RUN,
                wave=last_known_wave,
                action="NO_ACTION",
                result="OCR_INVALID"
            )


            # ------------------------------------------------
            # Important:
            #
            # We don't just blindly wait forever.
            # Check the death screen on the next cycle.
            # ------------------------------------------------

            print()

            print(
                "Waiting "
                f"{NORMAL_CHECK_INTERVAL} "
                "seconds..."
            )


            time.sleep(
                NORMAL_CHECK_INTERVAL
            )


            continue


        # ====================================================
        # STARTING CASH
        # ====================================================

        if starting_cash is None:

            starting_cash = cash

            print()

            print(
                f">>> Starting cash recorded: "
                f"${starting_cash:,.0f}"
            )


        ending_cash = cash

        if coins is not None:

            last_known_coins = coins

            if starting_coins is None:

                starting_coins = coins

                print()

                print(
                    f">>> Starting coins recorded: "
                    f"{starting_coins:,.0f}"
                )

            ending_coins = coins


        # ====================================================
        # AMOUNT NEEDED
        # ====================================================

        amount_needed = max(
            cost - cash,
            0
        )


        print()

        print(
            f"Wave: "
            f"{last_known_wave}"
        )

        print(
            f"Cash: "
            f"${cash:,.0f}"
        )

        print(
            f"Def Abs cost: "
            f"${cost:,.0f}"
        )

        print(
            f"Amount needed: "
            f"${amount_needed:,.0f}"
        )


        # ====================================================
        # CAN BUY
        # ====================================================

        if cash >= cost:

            print()

            print(
                ">>> CASH IS SUFFICIENT <<<"
            )

            print(
                ">>> BUYING DEFENSE ABSOLUTE <<<"
            )


            x, y = random_buy_location()


            print()

            print(
                f"Selected purchase point: "
                f"({x}, {y})"
            )


            write_log(
                run_id=CURRENT_RUN,
                wave=last_known_wave,
                cash=cash,
                cost=cost,
                amount_needed=0,
                action="BUY",
                tap_x=x,
                tap_y=y,
                result="TAP_SENT"
            )


            tap(
                x,
                y
            )


            # =================================================
            # VERIFY
            # =================================================

            (
                success,
                new_cash,
                new_cost,
                game_over_during_verify
            ) = verify_purchase(
                cost
            )


            # =================================================
            # GAME ENDED DURING VERIFY
            # =================================================

            if game_over_during_verify:

                print()

                print(
                    ">>> GAME OVER DETECTED "
                    "DURING VERIFICATION <<<"
                )


                failed_purchases += 1


                write_log(
                    run_id=CURRENT_RUN,
                    wave=highest_wave,
                    cash=cash,
                    cost=cost,
                    amount_needed=0,
                    action="BUY",
                    tap_x=x,
                    tap_y=y,
                    result="GAME_ENDED_DURING_VERIFY",
                    new_cash=new_cash,
                    new_cost=new_cost
                )


                print_run_summary(
                    "GAME_STATS_DETECTED_DURING_VERIFY"
                )


                success_retry = retry_run()


                if not success_retry:

                    print(
                        "Retry could not be confirmed."
                    )

                    break


                CURRENT_RUN += 1

                reset_run_stats()

                log_run_start()


                continue


            # =================================================
            # PURCHASE SUCCESS
            # =================================================

            if success:

                successful_purchases += 1


                if new_cash is not None:

                    ending_cash = new_cash


                write_log(
                    run_id=CURRENT_RUN,
                    wave=last_known_wave,
                    cash=cash,
                    cost=cost,
                    amount_needed=0,
                    action="BUY",
                    tap_x=x,
                    tap_y=y,
                    result="SUCCESS",
                    new_cash=new_cash,
                    new_cost=new_cost
                )


                print()

                print(
                    "Purchase confirmed."
                )


                # After a successful purchase, check sooner.
                next_interval = 2


            # =================================================
            # PURCHASE NOT CONFIRMED
            # =================================================

            else:

                failed_purchases += 1


                write_log(
                    run_id=CURRENT_RUN,
                    wave=last_known_wave,
                    cash=cash,
                    cost=cost,
                    amount_needed=0,
                    action="BUY",
                    tap_x=x,
                    tap_y=y,
                    result="FAILED_OR_UNVERIFIED",
                    new_cash=new_cash,
                    new_cost=new_cost
                )


                print()

                print(
                    "Purchase was NOT confirmed."
                )

                print(
                    "No second purchase tap."
                )

                print(
                    "This prevents repeated taps "
                    "on an unknown screen."
                )


                next_interval = 3


        # ====================================================
        # NOT ENOUGH CASH
        # ====================================================

        else:

            print()

            print(
                ">>> NOT ENOUGH CASH <<<"
            )

            print(
                f"Need "
                f"${amount_needed:,.0f} more."
            )


            if amount_needed <= 1000:

                next_interval = (
                    CLOSE_CHECK_INTERVAL
                )

                print(
                    ">>> CLOSE TO PURCHASE <<<"
                )

            else:

                next_interval = (
                    NORMAL_CHECK_INTERVAL
                )


            write_log(
                run_id=CURRENT_RUN,
                wave=last_known_wave,
                cash=cash,
                cost=cost,
                amount_needed=amount_needed,
                action="WAIT",
                result="INSUFFICIENT_CASH",
                check_interval=next_interval
            )


        # ====================================================
        # WAIT
        # ====================================================

        print()

        print(
            f"Waiting "
            f"{next_interval} seconds..."
        )

        time.sleep(
            next_interval
        )


# ============================================================
# CTRL+C
# ============================================================

except KeyboardInterrupt:

    print()

    print(
        "=========================================="
    )

    print(
        "BOT STOPPED BY USER"
    )

    print(
        "=========================================="
    )

    print()

    print(
        f"Current Run: "
        f"#{CURRENT_RUN:03d}"
    )

    print(
        f"Highest Wave: "
        f"{highest_wave}"
    )

    print(
        f"Successful Purchases: "
        f"{successful_purchases}"
    )

    print()


    write_log(
        run_id=CURRENT_RUN,
        wave=highest_wave,
        action="BOT_STOP",
        result="USER_STOPPED"
    )


# ============================================================
# FINAL
# ============================================================

finally:

    print()

    print(
        "Bot process ended."
    )

    print(
        f"Logging to: {LOG_FILE}"
    )

    print()