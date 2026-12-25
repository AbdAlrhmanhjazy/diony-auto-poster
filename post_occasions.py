import datetime
import os
import traceback
from urllib.parse import quote
import requests

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
FB_PAGE_ID = os.environ["FB_PAGE_ID"].strip()
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

GRAPH_URL = "https://graph.facebook.com/v21.0"

# مناسبات سنوية ثابتة (شهر-يوم)
FIXED_OCCASIONS = {
    "01-01": ("بداية سنة ميلادية جديدة", "تهنئة لأصحاب المحلات والبقالات بسنة جديدة مليئة بالرزق والبركة وتنظيم الحسابات"),
    "05-01": ("عيد العمال", "تحية تقدير لكل صاحب محل وبائع وتاجر بيسعى على رزقه كل يوم"),
}


def send_telegram(text):
    if not TG_TOKEN or not TG_CHAT_ID:
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
            data={"chat_id": TG_CHAT_ID, "text": text},
            timeout=15,
        )
    except Exception:
        pass


def get_today_occasion():
    today = datetime.datetime.utcnow() + datetime.timedelta(hours=2)  # توقيت فلسطين
    mm_dd = today.strftime("%m-%d")

    if mm_dd in FIXED_OCCASIONS:
        return FIXED_OCCASIONS[mm_dd]

    # أول يوم في كل شهر ميلادي (موسم تصفية الحسابات والديون)
    if today.day == 1:
        return (
            "بداية شهر جديد",
            "تذكير لطيف لأصحاب المحلات بجرد حسابات الشهر الماضي وترتيب دفتر الديون في تطبيق ديوني",
        )

    # كل يوم جمعة صباحاً
    if today.weekday() == 4:
        return (
            "جمعة مباركة",
            "دعوة بالبركة والرزق الحلال لكل أصحاب المحلات والبقالات والتجار",
        )

    return None


def generate_text(title, hint):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
    prompt = (
        f"اكتب منشور تهنئة قصير جداً (3 إلى 4 أسطر) لصفحة «تطبيق ديوني» بمناسبة: {title}.\n"
        f"الفكرة: {hint}.\n"
        f"بلهجة عربية دافئة وقريبة من أصحاب المحلات بدون روابط بيع مزعجة، مع إيموجي مناسب وهاشتاج #تطبيق_ديوني."
    )
    try:
        r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=25)
        if r.status_code == 200:
            return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        pass
    return f"{title} 🌹\n{hint}.\n#تطبيق_ديوني"


def generate_image(title, out_path="occasion_img.jpg"):
    prompt = f"Warm photorealistic greeting visual for Middle Eastern small shopkeepers, theme: {title}, clean modern composition, emerald green accents, soft sunlight, no text"
    encoded = quote(prompt)
    url = f"https://image.pollinations.ai/prompt/{encoded}?width=1024&height=1024&nologo=true"
    try:
        r = requests.get(url, timeout=90)
        if r.status_code == 200 and len(r.content) > 10000:
            with open(out_path, "wb") as f:
                f.write(r.content)
            return out_path
    except Exception:
        pass
    return None


def main():
    try:
        occasion = get_today_occasion()
        if not occasion:
            print("لا توجد مناسبة اليوم. تم التخطي.")
            return

        title, hint = occasion
        caption = generate_text(title, hint)
        img_path = generate_image(title)

        if img_path:
            with open(img_path, "rb") as f:
                r = requests.post(
                    f"{GRAPH_URL}/{FB_PAGE_ID}/photos",
                    data={"access_token": FB_ACCESS_TOKEN, "caption": caption},
                    files={"source": f},
                    timeout=60,
                )
        else:
            r = requests.post(
                f"{GRAPH_URL}/{FB_PAGE_ID}/feed",
                data={"access_token": FB_ACCESS_TOKEN, "message": caption},
                timeout=30,
            )

        r.raise_for_status()
        post_id = r.json().get("post_id") or r.json().get("id")
        send_telegram(f"🎉 تم نشر منشور مناسبة ({title}) على صفحة «تطبيق ديوني»\n🆔 ID: {post_id}")
    except Exception as e:
        send_telegram(f"❌ فشل post_occasions.py:\n{e}")
        traceback.print_exc()
        raise


if __name__ == "__main__":
    main()
