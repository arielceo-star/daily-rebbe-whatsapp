import requests
import os
import sys
import datetime


REBBE_LETTER = """בעת רצון יזכירו אותך על הציון הקדוש של כ"ק מו"ח אדמו"ר זצוקללה"ה נבג"מ זי"ע, לבשר בשורות טובות באמור למעלה.

ובהכירי אותך ואת משפחתך בכלל, מיותר להדגיש, שאני מתפלא על קטנות הביטחון בהשם יתברך, אשר הוא משגיח בהשגחה פרטית על כל אחד עד לפרט הקטן ביותר, ובפרט במקרה שלך, שראית את חסדי השם יתברך מספר פעמים, מה שחייב הרי להביא באופן הגיוני להתחזקות בביטחון בהשם יתברך, ולפחות דאגה, ולקבוע עתים לתורה, ולקיים מצוות בשמחה וטוב לבב, ושלא לשים לב לכך שהיצר הרע מנסה לשכנע אחרת, ולא לחינם הרי נקרא היצר הרע – "זקן וכסיל".

אני מקווה שעד הזמן שתקבל את מכתבי זה, יהיה כבר שיפור, ותוכל לבשר בשורות טובות בכל זה.
ותרשום תזכורת מהרבי לא ליפול לעולם לעצת היצר"""


ZUGIYUT_TITLES = [
    "💍 *מסר יומי לזוגיות — מאגרות הקודש של הרבי*",
    "🏡 *לבית שלנו — מילים מהרבי*",
    "💞 *שלום בית — מאגרות הקודש*",
    "🕯️ *אור לבית — מכתבי הרבי על זוגיות*",
    "🌿 *הרבי על הקשר ביניכם*",
]

ZUGIYUT_INTROS = {
    "man": "✍️ הרבי כותב לבעל:",
    "woman": "✍️ הרבי כותב לאישה:",
    "couple": "✍️ הרבי כותב לזוג:",
}

ZUGIYUT_CLOSERS = {
    "task": "✅ *משימה להיום:*",
    "question": "🤔 *שאלה להתבוננות:*",
    "talk": "🗣️ *לדבר על זה ביחד:*",
}


def build_zugiyut_message():
    """Daily zugiyut message: a rotation of letters of the Rebbe about
    shalom bayit / marriage, addressed to both men and women. The quote is
    verbatim from Igrot Kodesh (chabadlibrary.org); each entry also carries
    a short plain-Hebrew explanation and a closing (task / question / talk),
    written once and fixed in igrot_zugiyut.json - nothing is generated at
    send time. Title rotates separately so the same letter looks fresh."""
    import json
    is_motzaei_shabbat = (
        datetime.datetime.now(datetime.timezone.utc).weekday() == 5)
    prefix = "שבוע טוב ומבורך! ✨\n\n" if is_motzaei_shabbat else ""
    bank_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "igrot_zugiyut.json")
    with open(bank_path, encoding="utf-8") as f:
        bank = json.load(f)
    day_of_year = datetime.date.today().timetuple().tm_yday
    entry = bank[day_of_year % len(bank)]
    title = ZUGIYUT_TITLES[day_of_year % len(ZUGIYUT_TITLES)]
    intro = ZUGIYUT_INTROS.get(entry.get("to"), "✍️ הרבי כותב:")
    closer = ZUGIYUT_CLOSERS[entry.get("kind", "task")]
    return (f"{prefix}{title}\n\n"
            f"{intro}\n\"{entry['quote']}\"\n"
            f"_(אגרות קודש {entry['volume']}, אגרת {entry['letter']})_\n\n"
            f"💡 *בפשטות:* {entry['explain']}\n\n"
            f"{closer} {entry['task']}")


def get_phones():
    raw = os.environ.get("WHATSAPP_PHONES") or os.environ["WHATSAPP_PHONE"]
    phones = []
    for p in raw.split(","):
        p = p.strip()
        if not p:
            continue
        if "@" not in p:
            p = p + "@c.us"
        phones.append(p)
    return phones


def send_whatsapp(message):
    instance = os.environ["GREEN_API_INSTANCE"]
    token = os.environ["GREEN_API_TOKEN"]
    url_base = os.environ["GREEN_API_URL"]
    url = f"{url_base}/waInstance{instance}/sendMessage/{token}"
    for phone in get_phones():
        resp = requests.post(url, json={"chatId": phone, "message": message})
        resp.raise_for_status()
        print(f"Sent to {phone}! ID: {resp.json().get('idMessage')}")


if __name__ == "__main__":
    message_type = os.environ.get("MESSAGE_TYPE", "letter")
    if message_type == "auto":
        # 15.11.2026: the daily zugiyut message moved to the secretary
        # (crm-coach, src/worker/daily.ts): at 12:00 she sends it to Ariel
        # for approval and then posts it to his two WhatsApp groups. The
        # 08:00 cron-job.org dispatch still arrives here - do nothing.
        print("Zugiyut moved to crm-coach secretary - skipping")
        sys.exit(0)
    if message_type == "zugiyut":
        msg = build_zugiyut_message()
    else:
        msg = REBBE_LETTER
    print(f"Type: {message_type}")
    print(f"Message:\n{msg}\n".encode('utf-8', errors='replace').decode('utf-8'))
    send_whatsapp(msg)
