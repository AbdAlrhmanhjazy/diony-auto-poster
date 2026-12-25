import os
import requests

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
FB_PAGE_ID = os.environ["FB_PAGE_ID"].strip()
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

WEBSITE_URL = "https://abdalrhmanhjazy.github.io/Daftre/"
DOWNLOAD_URL = "https://github.com/AbdAlrhmanhjazy/Daftre/releases/latest/download/Diony.apk"
GRAPH_URL = "https://graph.facebook.com/v21.0"


def send_telegram(text):
    if not TG_TOKEN or not TG_CHAT_ID:
        print(text)
        return
    requests.post(
        f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
        data={"chat_id": TG_CHAT_ID, "text": text},
        timeout=15,
    )


def check_facebook():
    try:
        r = requests.get(
            f"{GRAPH_URL}/{FB_PAGE_ID}",
            params={"fields": "name,followers_count", "access_token": FB_ACCESS_TOKEN},
            timeout=20,
        )
        if r.status_code == 200:
            data = r.json()
            return f"✅ فيسبوك شغّال ({data.get('name', 'الصفحة')}) — المتابعين: {data.get('followers_count', 'غير متاح')}"
        return f"❌ مشكلة في توكن فيسبوك ({r.status_code}): {r.text[:150]}"
    except Exception as e:
        return f"❌ خطأ في فحص فيسبوك: {e}"


def check_gemini():
    try:
        r = requests.get(
            f"https://generativelanguage.googleapis.com/v1beta/models?key={GEMINI_API_KEY}",
            timeout=20,
        )
        if r.status_code == 200:
            return "✅ مفتاح Gemini شغّال تمام"
        return f"❌ مشكلة في مفتاح Gemini ({r.status_code})"
    except Exception as e:
        return f"❌ خطأ في فحص Gemini: {e}"


def check_url(url, name):
    try:
        r = requests.head(url, allow_redirects=True, timeout=20)
        if r.status_code < 400:
            return f"✅ {name} شغّال"
        return f"❌ {name} يعطي خطأ ({r.status_code})"
    except Exception as e:
        return f"❌ تعذّر الوصول إلى {name}: {e}"


def main():
    report = [
        "📊 التقرير الأسبوعي لصحة منظومة «تطبيق ديوني»:",
        "",
        check_facebook(),
        check_gemini(),
        check_url(WEBSITE_URL, "الموقع التعريفي"),
        check_url(DOWNLOAD_URL, "رابط تحميل التطبيق APK"),
    ]
    send_telegram("\n".join(report))


if __name__ == "__main__":
    main()
