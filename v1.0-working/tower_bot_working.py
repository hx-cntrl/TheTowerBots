import subprocess
import time
import random
import csv
import os
from datetime import datetime
from PIL import Image, ImageEnhance
from io import BytesIO
import pytesseract
import re


# ==========================================
# DEVICE
# ==========================================

DEVICE = "emulator-5554"

TESSERACT = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
pytesseract.pytesseract.tesseract_cmd = TESSERACT


# ==========================================
# DEFENSE ABSOLUTE BUTTON SAFE AREA
# ==========================================

BUY_X_MIN = 710
BUY_X_MAX = 780

BUY_Y_MIN = 1260
BUY_Y_MAX = 1340


# ==========================================
# TIMING
# ==========================================

NORMAL_CHECK_INTERVAL = 5

CLOSE_CHECK_INTERVAL = 2

CLOSE_THRESHOLD = 1000

PURCHASE_WAIT = 1.0

VERIFY_ATTEMPTS = 5

VERIFY_RETRY_DELAY = 0.75


# ==========================================
# LOG FILE
# ==========================================

LOG_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "tower_bot_log.csv"
)


# ==========================================
# RUN TRACKING
# ==========================================

highest_round = None

last_known_round = None

starting_cash = None

ending_cash = None

total_coins_seen = None

run_start_time = datetime.now()


# ==========================================
# CREATE LOG FILE
# ==========================================

def initialize_log():

    if not os.path.exists(LOG_FILE):

        with open(
            LOG_FILE,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "timestamp",
                "round",
                "cash",
                "defense_absolute_cost",
                "amount_needed",
                "action",
                "tap_x",
                "tap_y",
                "result",
                "new_cash",
                "new_defense_absolute_cost",
                "check_interval"
            ])


# ==========================================
# WRITE LOG
# ==========================================

def write_log(
    round_number=None,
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

        writer = csv.writer(file)

        writer.writerow([
            timestamp,
            round_number if round_number is not None else "",
            cash if cash is not None else "",
            cost if cost is not None else "",
            amount_needed if amount_needed is not None else "",
            action,
            tap_x,
            tap_y,
            result,
            new_cash if new_cash is not None else "",
            new_cost if new_cost is not None else "",
            check_interval
        ])


# ==========================================
# ADB SCREENSHOT
# ==========================================

def screenshot():

    data = subprocess.check_output([
        "adb",
        "-s",
        DEVICE,
        "exec-out",
        "screencap",
        "-p"
    ])

    return Image.open(
        BytesIO(data)
    )


# ==========================================
# ADB TAP
# ==========================================

def tap(x, y):

    print(
        f"Tapping ({x}, {y})..."
    )

    subprocess.run([
        "adb",
        "-s",
        DEVICE,
        "shell",
        "input",
        "tap",
        str(x),
        str(y)
    ], check=True)


# ==========================================
# RANDOMIZE PURCHASE LOCATION
# ==========================================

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


# ==========================================
# OCR - CASH
# ==========================================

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
            "0123456789.$Kk"
        )
    ).strip()

    print(
        "Raw cash OCR:",
        repr(text)
    )

    cleaned = text.replace(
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
        r"(\d+(?:\.\d+)?)K",
        cleaned,
        re.IGNORECASE
    )

    if not match:

        return None

    return (
        float(match.group(1))
        * 1000
    )


# ==========================================
# OCR - DEFENSE ABSOLUTE COST
# ==========================================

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

    # $3.41K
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

    # $853 / $1,250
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


# ==========================================
# OCR - ROUND / WAVE
# ==========================================

def read_round(img):

    # First try the upper portion of the game
    # where the wave/round information normally
    # appears.

    crop = img.crop(
        (0, 0, 900, 450)
    )

    crop = crop.resize(
        (1800, 900)
    )

    crop = crop.convert(
        "L"
    )

    crop = ImageEnhance.Contrast(
        crop
    ).enhance(2)

    text = pytesseract.image_to_string(
        crop,
        config="--psm 11"
    )

    # Look for:
    #
    # Wave 22
    # Round 22
    # Wave: 22
    # Round: 22

    patterns = [
        r"(?:wave|round)\s*[:#]?\s*(\d+)",
        r"(\d+)\s*(?:wave|round)"
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:

            number = int(
                match.group(1)
            )

            # Sanity check.
            #
            # A normal run should not suddenly
            # OCR a round of millions.

            if 1 <= number <= 100000:

                return number

    return None


# ==========================================
# GAME OVER DETECTION
# ==========================================

def detect_game_over(img):

    # We deliberately use a broad OCR scan here.
    # This is only used to identify obvious
    # end-of-run screens.

    crop = img.resize(
        (1800, 3200)
    )

    crop = crop.convert(
        "L"
    )

    crop = ImageEnhance.Contrast(
        crop
    ).enhance(1.8)

    text = pytesseract.image_to_string(
        crop,
        config="--psm 11"
    )

    text_lower = text.lower()


    # ======================================
    # KNOWN END-OF-RUN WORDS
    # ======================================

    game_over_words = [
        "game over",
        "defeat",
        "defeated",
        "run ended",
        "tower destroyed",
        "you died",
        "death"
    ]


    for word in game_over_words:

        if word in text_lower:

            print(
                f"Game-over indicator "
                f"detected: {word}"
            )

            return True


    return False


# ==========================================
# READ GAME
# ==========================================

def read_game():

    img = screenshot()

    cash = read_cash(
        img
    )

    cost = read_defense_absolute_cost(
        img
    )

    round_number = read_round(
        img
    )

    game_over = detect_game_over(
        img
    )

    return (
        cash,
        cost,
        round_number,
        game_over
    )


# ==========================================
# UPDATE ROUND TRACKING
# ==========================================

def update_round(round_number):

    global highest_round
    global last_known_round

    if round_number is None:

        return

    last_known_round = round_number

    if (
        highest_round is None
        or
        round_number > highest_round
    ):

        highest_round = round_number

        print(
            f">>> NEW HIGH ROUND: "
            f"{highest_round} <<<"
        )


# ==========================================
# STABLE GAME READING
# ==========================================

def get_stable_reading():

    readings = []

    print(
        "Taking 3 readings..."
    )


    for i in range(3):

        (
            cash,
            cost,
            round_number,
            game_over
        ) = read_game()


        # ==================================
        # GAME OVER
        # ==================================

        if game_over:

            print()

            print(
                ">>> GAME OVER DETECTED <<<"
            )

            return (
                None,
                None,
                round_number,
                True
            )


        # ==================================
        # ROUND TRACKING
        # ==================================

        update_round(
            round_number
        )


        print(
            f"  Reading {i + 1}: "
            f"cash={cash}, "
            f"cost={cost}, "
            f"round={round_number}"
        )


        if (
            cash is not None
            and
            cost is not None
        ):

            readings.append(
                (
                    cash,
                    cost
                )
            )


        time.sleep(
            0.4
        )


    # ======================================
    # NEED THREE VALID READINGS
    # ======================================

    if len(readings) < 3:

        print(
            "Not enough valid readings."
        )

        return (
            None,
            None,
            last_known_round,
            False
        )


    cash_values = [
        x[0]
        for x in readings
    ]

    cost_values = [
        x[1]
        for x in readings
    ]


    cash_min = min(
        cash_values
    )

    cash_max = max(
        cash_values
    )

    cost_min = min(
        cost_values
    )

    cost_max = max(
        cost_values
    )


    # ======================================
    # CASH SANITY CHECK
    # ======================================

    if cash_min <= 0:

        print(
            "Invalid cash reading."
        )

        return (
            None,
            None,
            last_known_round,
            False
        )


    if cash_max > max(
        cash_min * 10,
        100000
    ):

        print(
            f"Cash readings suspicious: "
            f"${cash_min:,.0f} → "
            f"${cash_max:,.0f}"
        )

        print(
            "OCR rejected."
        )

        return (
            None,
            None,
            last_known_round,
            False
        )


    # ======================================
    # COST MUST BE STABLE
    # ======================================

    if cost_max - cost_min > 1:

        print(
            f"Upgrade cost readings "
            f"inconsistent: "
            f"${cost_min:,.0f} → "
            f"${cost_max:,.0f}"
        )

        print(
            "OCR rejected."
        )

        return (
            None,
            None,
            last_known_round,
            False
        )


    return (
        readings[-1][0],
        readings[-1][1],
        last_known_round,
        False
    )


# ==========================================
# VERIFY PURCHASE
# ==========================================

def verify_purchase(old_cost):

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


        img = screenshot()


        new_cost = read_defense_absolute_cost(
            img
        )


        round_number = read_round(
            img
        )


        update_round(
            round_number
        )


        last_cost = new_cost


        print(
            f"Verification cost: "
            f"{new_cost}"
        )


        # ==================================
        # PRICE INCREASE = SUCCESS
        # ==================================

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


            try:

                verify_img = screenshot()

                last_cash = read_cash(
                    verify_img
                )

            except Exception:

                last_cash = None


            return (
                True,
                last_cash,
                new_cost
            )


        if new_cost is None:

            print(
                "Could not read upgrade price."
            )

        else:

            print(
                f"Price has not increased "
                f"yet: "
                f"${new_cost:,.0f}"
            )


        if attempt < VERIFY_ATTEMPTS:

            print(
                f"Waiting "
                f"{VERIFY_RETRY_DELAY} "
                f"seconds..."
            )

            time.sleep(
                VERIFY_RETRY_DELAY
            )


    print()

    print(
        ">>> PURCHASE NOT CONFIRMED <<<"
    )

    print(
        f"Upgrade price never increased "
        f"from ${old_cost:,.0f}."
    )


    try:

        final_img = screenshot()

        last_cash = read_cash(
            final_img
        )

    except Exception:

        last_cash = None


    return (
        False,
        last_cash,
        last_cost
    )


# ==========================================
# RUN SUMMARY
# ==========================================

def print_run_summary(
    purchases,
    failed_purchases,
    reason
):

    elapsed = (
        datetime.now()
        - run_start_time
    )

    print()

    print(
        "=========================================="
    )

    print(
        "             RUN COMPLETE"
    )

    print(
        "=========================================="
    )

    print()

    print(
        f"Highest Round: "
        f"{highest_round}"
    )

    print(
        f"Last Known Round: "
        f"{last_known_round}"
    )

    print()

    print(
        f"Successful Purchases: "
        f"{purchases}"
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
        f"Run Time: "
        f"{elapsed}"
    )

    print()

    print(
        f"End Reason: "
        f"{reason}"
    )

    print()

    print(
        "CSV Log:"
    )

    print(
        LOG_FILE
    )

    print()

    print(
        "=========================================="
    )


# ==========================================
# START
# ==========================================

initialize_log()


print(
    "=========================================="
)

print(
    "       DEFENSE ABSOLUTE BOT"
)

print(
    "       RUN AWARENESS MODE"
)

print(
    "=========================================="
)

print()

print(
    "Device:",
    DEVICE
)

print(
    "Buy X range:",
    BUY_X_MIN,
    "-",
    BUY_X_MAX
)

print(
    "Buy Y range:",
    BUY_Y_MIN,
    "-",
    BUY_Y_MAX
)

print()

print(
    "Round tracking: ENABLED"
)

print(
    "Game-over detection: ENABLED"
)

print(
    "Smart purchase verification: ENABLED"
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


purchases = 0

failed_purchases = 0

run_reason = "USER_STOPPED"


# ==========================================
# MAIN LOOP
# ==========================================

try:

    while True:

        print(
            "------------------------------------------"
        )

        print(
            f"Cycle starting | "
            f"Purchases: {purchases} | "
            f"Failed: {failed_purchases} | "
            f"Round: {last_known_round}"
        )


        # ==================================
        # READ GAME
        # ==================================

        (
            cash,
            cost,
            round_number,
            game_over
        ) = get_stable_reading()


        # ==================================
        # GAME OVER
        # ==================================

        if game_over:

            run_reason = (
                "GAME_OVER_DETECTED"
            )

            print()

            print(
                ">>> RUN ENDED <<<"
            )

            write_log(
                round_number=round_number,
                action="RUN_END",
                result=run_reason
            )

            break


        # ==================================
        # UPDATE ROUND
        # ==================================

        update_round(
            round_number
        )


        # ==================================
        # BAD READING
        # ==================================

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
                round_number=last_known_round,
                action="NO_ACTION",
                result="OCR_INVALID"
            )


            next_interval = (
                NORMAL_CHECK_INTERVAL
            )


            print()

            print(
                f"Waiting "
                f"{next_interval} seconds..."
            )

            time.sleep(
                next_interval
            )

            continue


        # ==================================
        # STARTING CASH
        # ==================================

        if starting_cash is None:

            starting_cash = cash

            print()

            print(
                f">>> Starting cash "
                f"recorded: "
                f"${starting_cash:,.0f}"
            )


        # ==================================
        # CALCULATE AMOUNT NEEDED
        # ==================================

        amount_needed = max(
            cost - cash,
            0
        )


        print()

        print(
            f"Round: "
            f"{last_known_round}"
        )

        print(
            f"Cash: "
            f"${cash:,.0f}"
        )

        print(
            f"Def Abs cost: "
            f"${cost:,.0f}"
        )


        # ==================================
        # AFFORDABLE
        # ==================================

        if cash >= cost:

            print()

            print(
                ">>> CASH IS SUFFICIENT <<<"
            )

            print(
                ">>> BUYING DEFENSE ABSOLUTE <<<"
            )


            # ==================================
            # RANDOM TAP
            # ==================================

            x, y = random_buy_location()


            print()

            print(
                f"Selected button point: "
                f"({x}, {y})"
            )


            write_log(
                round_number=last_known_round,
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


            # ==================================
            # VERIFY
            # ==================================

            (
                success,
                new_cash,
                new_cost
            ) = verify_purchase(
                cost
            )


            # ==================================
            # SUCCESS
            # ==================================

            if success:

                purchases += 1

                if new_cash is not None:

                    ending_cash = new_cash


                write_log(
                    round_number=last_known_round,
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


                next_interval = 2


            # ==================================
            # FAILURE
            # ==================================

            else:

                failed_purchases += 1


                write_log(
                    round_number=last_known_round,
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
                    "Purchase failed or "
                    "could not be verified."
                )

                print(
                    "The bot will NOT tap again "
                    "automatically."
                )


                next_interval = 5


        # ==================================
        # NOT ENOUGH CASH
        # ==================================

        else:

            print()

            print(
                ">>> NOT ENOUGH CASH <<<"
            )

            print(
                f"Need "
                f"${amount_needed:,.0f} more."
            )


            # ==================================
            # ADAPTIVE CHECKING
            # ==================================

            if amount_needed <= CLOSE_THRESHOLD:

                next_interval = (
                    CLOSE_CHECK_INTERVAL
                )

                print(
                    ">>> CLOSE TO PURCHASE <<<"
                )

                print(
                    f"Checking again in "
                    f"{next_interval} seconds."
                )

            else:

                next_interval = (
                    NORMAL_CHECK_INTERVAL
                )

                print(
                    f"Checking again in "
                    f"{next_interval} seconds."
                )


            write_log(
                round_number=last_known_round,
                cash=cash,
                cost=cost,
                amount_needed=amount_needed,
                action="WAIT",
                result="INSUFFICIENT_CASH",
                check_interval=next_interval
            )


        # ==================================
        # WAIT
        # ==================================

        print()

        print(
            f"Waiting "
            f"{next_interval} seconds..."
        )

        time.sleep(
            next_interval
        )


# ==========================================
# CTRL+C
# ==========================================

except KeyboardInterrupt:

    run_reason = "USER_STOPPED"

    print()

    print(
        "Bot stopped by user."
    )


# ==========================================
# FINALIZE
# ==========================================

finally:

    print_run_summary(
        purchases,
        failed_purchases,
        run_reason
    )