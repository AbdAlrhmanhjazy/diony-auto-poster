import os
import random
import requests

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
FB_PAGE_ID = os.environ["FB_PAGE_ID"].strip()
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

GRAPH_URL = "https://graph.facebook.com/v21.0"

ENGAGEMENT_TOPICS = [
    "اسأل أصحاب البقالات: شو أكثر مبلغ دين ضاع عليك بسبب دفتر الورق؟",
    "اسأل أصحاب المحلات: شو الميزة اللي بتتمنى نضيفها في التحديث الجاي لتطبيق ديوني؟",
    "اسأل أصحاب نقط الشحن: بتفضّل تسجل الديون آخر اليوم ولا لحظة بلحظة؟",
    "موقف مضحك أو محرج صار معك وأنت بتطلب من زبون سداد دين قديم",
    "لو تقدر تختصر شغلة وحدة يومية في حسابات محلك، شو رح تكون؟",
]

FALLBACK_POSTS = [
    "سؤال لأصحاب البقالات والمحلات 😅\nكم أكبر مبلغ دين ضاع عليك بسبب دفتر تمزق أو ورقة ضاعت؟\nشاركنا قصتك بالتعليقات 👇\n#تطبيق_ديوني #محلات #بقالة",
    "بدنا رأيكم يا جماعة الخير! 💡\nشو الميزة اللي بتتمنى نضيفها في التحديث الجاي لتطبيق ديوني عشان تسهل شغلك أكثر؟\nاكتب اقتراحك في تعليق 👇\n#تطبيق_ديوني #تجارة",
]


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


def generate_question():
    topic = random.choice(ENGAGEMENT_TOPICS)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
    prompt = (
        f"اكتب منشور فيسبوك قصير جداً (3 إلى 4 أسطر) وتفاعلي لصفحة «تطبيق ديوني» "
        f"بدون أي بيع مباشر أو روابط، يهدف فقط لجمع تعليقات وآراء أصحاب المحلات والبقالات.\n"
        f"الفكرة: {topic}\n"
        f"استخدم لهجة عربية بيضاء قريبة ولطيفة مع إيموجي خفيف وهاشتاج #تطبيق_ديوني في النهاية."
    )
    try:
        r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=25)
        if r.status_code == 200:
            return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        pass
    return random.choice(FALLBACK_POSTS)


def main():
    try:
        text = generate_question()
        r = requests.post(
            f"{GRAPH_URL}/{FB_PAGE_ID}/feed",
            data={"access_token": FB_ACCESS_TOKEN, "message": text},
            timeout=30,
        )
        r.raise_for_status()
        post_id = r.json().get("id")
        send_telegram(
            f"✅ تم نشر بوست التفاعل الأسبوعي على صفحة «تطبيق ديوني»\n"
            f"🆔 ID: {post_id}\n\n{text}"
        )
    except Exception as e:
        send_telegram(f"❌ فشل تشغيل post_engagement.py:\n{e}")
        raise


if __name__ == "__main__":
    main()
