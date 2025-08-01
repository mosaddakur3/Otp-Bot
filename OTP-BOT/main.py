from flask import Flask
from threading import Thread
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from bs4 import BeautifulSoup
import requests, datetime, os, random, time, re

# === Flask Setup ===
app = Flask(__name__)

@app.route('/')
def home():
    return "✅ IVASMS to Telegram Bot is Running!"

def run_flask():
    app.run(host="0.0.0.0", port=8080)

# === Telegram Settings ===
TELEGRAM_BOT_TOKEN = "7258232655:AAGfq9iQk1pRt_w1_wxlZs3Aki46XfA3F8E"

def load_chat_ids():
    if not os.path.exists("chat_ids.txt"):
        print("[WARN] chat_ids.txt not found! Creating default one.")
        with open("chat_ids.txt", "w") as f:
            f.write("7350104063\n6632012491\n987654321\n")
    with open("chat_ids.txt", "r") as f:
        ids = [line.strip() for line in f if line.strip()]
        print(f"[LOAD] Loaded {len(ids)} chat IDs.")
        return ids

ALLOWED_CHAT_IDS = load_chat_ids()

# === IVASMS Login ===
IVASMS_USERNAME = "mosaddakur2025@gmail.com"
IVASMS_PASSWORD = "Moon123.."
LOGIN_URL = "https://www.ivasms.com/login"

# === Paths for Replit ===
CHROMIUM_PATH = "/nix/store/zi4f80l169xlmivz8vja8wlphq74qqk0-chromium-125.0.6422.141/bin/chromium"
CHROMEDRIVER_PATH = "/nix/store/3qnxr5x6gw3k9a9i7d0akz0m6bksbwff-chromedriver-125.0.6422.141/bin/chromedriver"

# === Settings ===
CHECK_INTERVAL = 0.1
SELF_PING_INTERVAL = 300

ALLOWED_APPS = ["IMO", "TWILIO", "TELEGRAM", "BLINK", "UBER", "APPLE", "FACEBOOK", "WHATSAPP", "TIKTOK", "GOOGLE"]
APP_LOGOS = {
    "APPLE": "🍎", "FACEBOOK": "📘", "WHATSAPP": "💬",
    "IMO": "📞", "GOOGLE": "🔍", "TIKTOK": "🎵",
    "UBER": "🚗", "TEMU": "🛍️", "BLINK": "💰",
    "TELEGRAM": "✈️", "BIGO": "🎥", "SNAPCHAT": "👻",
    "TWILIO": "📲", "BINANCE": "💱", "TWITTER": "🐦",
    "TINDER": "🔥", "DISCORD": "🎮", "SAMSUNG": "📱",
    "HUAWEI": "📡", "MICROSOFT": "🪟"
}
UNKNOWN_LOGOS = ["🎲", "❓", "📨", "🔔"]

COUNTRY_MAP = {
    "225": ("🇨🇮", "Côte d'Ivoire"),
    "386": ("🇸🇮", "Slovenia"),
    "593": ("🇪🇨", "Ecuador"),
    "968": ("🇴🇲", "Oman"),
    "519": ("🇵🇪", "Peru"),
    "93": ("🇦🇫", "Afghanistan"),
    "228": ("🇹🇬", "Togo"),
    "591": ("🇧🇴", "Bolivia"),
    "216": ("🇹🇳", "Tunisia"),
    "212": ("🇲🇦", "Morocco"),
    "234": ("🇳🇬", "Nigeria"),
    "221": ("🇸🇳", "Senegal"),
    "31": ("🇳🇱", "Netherlands"),
    "962": ("🇯🇴", "Jordan"),
    "7": ("🇷🇺", "Russia"),
    "236": ("🇨🇫", "Central African Republic"),
    "236": ("🇨🇫", "Central"),
    "243": ("🇨🇩", "Democratic Republic of the Congo"),
    "213": ("🇩🇿", "Algeria"),
    "504": ("🇭🇳", "Honduras"),
    "507": ("🇵🇦", "Panama"),
    "92": ("🇵🇰", "Pakistan"),
    "224": ("🇬🇳", "Guinea"),
    "237": ("🇨🇫", "Central African Republic"),
    "880": ("🇧🇩", "Bangladesh"),
    "261": ("🇲🇬", "Madagascar"),
    "254": ("🇰🇪", "Kenya")
}

def escape_md(text):
    escape_chars = r'\_*[]()~`>#+-=|{}.!'
    return ''.join('\\' + c if c in escape_chars else c for c in text or "")

def generate_random_otp(mask):
    if '-' in mask:
        otp = f"{random.randint(100, 999)}-{random.randint(100, 999)}"
    else:
        length = len(mask.replace('-', ''))
        otp = ''.join([str(random.randint(0, 9)) for _ in range(length)])
    return otp

def detect_app_name(sms_text):
    sms_upper = sms_text.upper()
    for app in APP_LOGOS:
        if app in sms_upper:
            return app
    return "Unknown"

def get_app_logo(app_name):
    return APP_LOGOS.get(app_name, random.choice(UNKNOWN_LOGOS) if app_name == "Unknown" else "")

def get_country_flag_and_name(number):
    for code, (flag, country) in COUNTRY_MAP.items():
        if number.startswith(code):
            return flag, country
    return "🏳️", "Other"

def extract_otp_code(sms_text):
    match = re.search(r'\b(\d{4,8})\b', sms_text)
    return match.group(1) if match else None

def send_to_telegram(message):
    for chat_id in ALLOWED_CHAT_IDS:
        try:
            r = requests.post(
                f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
                data={"chat_id": chat_id, "text": message, "parse_mode": "MarkdownV2"}
            )
            print(f"[TELEGRAM] Sent to {chat_id} ({r.status_code})")
        except Exception as e:
            print(f"[ERROR] Telegram send failed for {chat_id}: {e}")

def wait_for_new_sms(driver, known_sms_ids, timeout=3):
    try:
        WebDriverWait(driver, timeout).until(lambda d: any(
            (row := r.text.strip()) not in known_sms_ids
            for r in d.find_elements(By.CSS_SELECTOR, "tr.border-bottom")
        ))
        sms_list = []
        soup = BeautifulSoup(driver.page_source, "html.parser")
        rows = soup.select("tr.border-bottom")
        for row in rows:
            number_el = row.select_one("p.CopyText")
            td_elements = row.find_all("td")
            if not number_el or not td_elements:
                continue
            number = number_el.text.strip()
            sms_text = td_elements[-1].get_text(separator="\n", strip=True)
            sms_id = number + sms_text
            if sms_id not in known_sms_ids:
                sms_list.append((number, sms_text, sms_id))
        return sms_list
    except TimeoutException:
        return []

def load_message_data():
    if not os.path.exists("message_data.txt"):
        return 1, datetime.datetime.now()
    try:
        with open("message_data.txt", "r") as f:
            lines = f.read().splitlines()
            count = int(lines[0]) if lines else 1
            last_time = datetime.datetime.fromisoformat(lines[1]) if len(lines) > 1 else datetime.datetime.now()
            return count, last_time
    except:
        return 1, datetime.datetime.now()

def save_message_data(count, last_time):
    with open("message_data.txt", "w") as f:
        f.write(f"{count}\n{last_time.isoformat()}")

def login_and_start_bot():
    options = Options()
    options.binary_location = CHROMIUM_PATH
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    service = Service(CHROMEDRIVER_PATH)
    driver = webdriver.Chrome(service=service, options=options)

    try:
        driver.get(LOGIN_URL)
        wait = WebDriverWait(driver, 20)

        # Wait for email input field and fill it
        email_element = wait.until(EC.presence_of_element_located((By.NAME, "email")))
        email_element.send_keys(IVASMS_USERNAME)

        # Wait for password input field and fill it
        password_element = driver.find_element(By.NAME, "password")
        password_element.send_keys(IVASMS_PASSWORD)

        # Wait for the submit button to be clickable, then click it
        submit_button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit']")))

        # Ensure the button is not obstructed by other elements (e.g., loading spinners, popups)
        driver.execute_script("arguments[0].scrollIntoView();", submit_button)

        # If an overlay or modal might be blocking, try closing it
        try:
            overlay = driver.find_element(By.CSS_SELECTOR, ".overlay_class_or_modal_selector")
            if overlay.is_displayed():
                close_button = overlay.find_element(By.CSS_SELECTOR, ".close_button_selector")
                close_button.click()
                time.sleep(1)  # Allow time for the modal to close
        except:
            pass

        # Now attempt the click with ActionChains to avoid 'ElementClickInterceptedException'
        action = ActionChains(driver)
        action.move_to_element(submit_button).click().perform()

        # Wait for page to load after clicking the login button
        wait.until(EC.url_contains("/portal"))

        driver.get("https://www.ivasms.com/portal/live/my_sms")
        driver.execute_script("window.open('');")
        driver.switch_to.window(driver.window_handles[1])
        driver.get("https://www.ivasms.com/portal/live/test_smss")

        sent_sms_ids = set()
        message_count, last_message_time = load_message_data()

        while True:
            now = datetime.datetime.now()
            elapsed = now - last_message_time
            if elapsed.total_seconds() > 86400:
                message_count = 1

            new_sms_all = []

            driver.switch_to.window(driver.window_handles[0])
            new_sms_all += wait_for_new_sms(driver, sent_sms_ids, timeout=3)

            driver.switch_to.window(driver.window_handles[1])
            new_sms_all += wait_for_new_sms(driver, sent_sms_ids, timeout=3)

            if not new_sms_all:
                time.sleep(CHECK_INTERVAL)
                continue

            for number, sms_text, sms_id in new_sms_all:
                if sms_id in sent_sms_ids:
                    continue
                sent_sms_ids.add(sms_id)

                app = detect_app_name(sms_text)
                if app not in ALLOWED_APPS:
                    continue

                flag, country = get_country_flag_and_name(number)
                if country == "Other":
                    continue

                sms_processed = sms_text
                otp_code = None

                mask_match = re.search(r'X{3,}(-X{3,})?', sms_text)
                if mask_match:
                    mask = mask_match.group()
                    otp_code = generate_random_otp(mask)
                    sms_processed = sms_text.replace(mask, otp_code)

                explicit_otp = extract_otp_code(sms_text)
                if explicit_otp and not otp_code:
                    otp_code = explicit_otp

                now_str = now.strftime("%Y-%m-%d %H:%M:%S")
                number_line = f"*📱 {escape_md(country)} {flag}* `{escape_md(number)}`"
                app_line = f"{get_app_logo(app)} *{escape_md(app)}*"
                sms_block = f"```\n{escape_md(sms_processed)}\n```"
                otp_line = f"\n*OTP:* `{escape_md(otp_code)}`\n" if otp_code else ""
                footer = f"🕒 `{now_str}`          *Message {str(message_count).rjust(2, '0')}*"
                copyright_line = " " * 25 + "© PREMIUM PANEL"

                full_msg = f"{number_line}\n\n{app_line}\n\n{sms_block}{otp_line}\n{footer}\n{copyright_line}"
                send_to_telegram(full_msg)

            # Update message data after processing
            message_count += 1
            last_message_time = now
            save_message_data(message_count, last_message_time)

    except Exception as e:
        print(f"[ERROR] Bot stopped due to an error: {e}")
        driver.quit()

if __name__ == "__main__":
    Thread(target=run_flask).start()
    login_and_start_bot()
