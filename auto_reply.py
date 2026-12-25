import os
import requests

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
FB_PAGE_ID = os.environ["FB_PAGE_ID"].strip()
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

GRAPH_URL = "https://graph.facebook.com/v21.0"
WEBSITE_URL = "https://abdalrhmanhjazy.github.io/Daftre/"
DOWNLOAD_URL = "https://github.com/AbdAlrhmanhjazy/Daftre/releases/latest/download/Diony.apk"
WHATSAPP_URL = "https://wa.me/972598772126"

DEFAULT_REPLY = (
    "أهلاً بك يا غالي 🌹\n"
    f"تقدر تشوف شرح تطبيق ديوني وتحمّله مباشرة من هنا:\n{WEBSITE_URL}\n"
    f"أو رابط التحميل المباشر:\n{DOWNLOAD_URL}\n"
    f"وللتواصل أو التفعيل على واتساب:\n{WHATSAPP_URL}"
)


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


def make_smart_reply(comment_text):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
    prompt = (
        f"أنت موظف دعم فني لطيف لتطبيق أندرويد اسمه «تطبيق ديوني» (تطبيق لإدارة ديون المحلات بدون إنترنت، تفعيل لمرة واحدة مدى الحياة). "
        f"هذا تعليق زبون على فيسبوك: \"{comment_text}\"\n"
        f"اكتب رداً قصيراً جداً (سطرين بالكثير) باللهجة العربية البيضاء الودودة، وأضف في النهاية هذا الرابط فقط: {WEBSITE_URL} "
        f"ورقم الواتساب: {WHATSAPP_URL}"
    )
    try:
        r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=20)
        if r.status_code == 200:
            return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        pass
    return DEFAULT_REPLY


def main():
    replied_count = 0
    try:
        # جلب آخر 5 منشورات من الصفحة
        posts_r = requests.get(
            f"{GRAPH_URL}/{FB_PAGE_ID}/posts",
            params={"access_token": FB_ACCESS_TOKEN, "limit": 5, "fields": "id"},
            timeout=20,
        )
        posts_r.raise_for_status()
        posts = posts_r.json().get("data", [])

        for post in posts:
            post_id = post["id"]
            # جلب التعليقات مع الردود الموجودة عليها
            comments_r = requests.get(
                f"{GRAPH_URL}/{post_id}/comments",
                params={
                    "access_token": FB_ACCESS_TOKEN,
                    "fields": "id,message,from,comments{from}",
                    "limit": 20,
                },
                timeout=20,
            )
            if comments_r.status_code != 200:
                continue

            for c in comments_r.json().get("data", []):
                comment_id = c["id"]
                author_id = c.get("from", {}).get("id", "")
                msg = (c.get("message") or "").strip()

                # تجاهل تعليقات الصفحة نفسها أو التعليقات الفارغة
                if author_id == FB_PAGE_ID or not msg:
                    continue

                # التأكد أن الصفحة لم ترد على هذا التعليق مسبقاً
                existing_replies = c.get("comments", {}).get("data", [])
                already_replied = any(
                    rep.get("from", {}).get("id") == FB_PAGE_ID for rep in existing_replies
                )
                if already_replied:
                    continue

                reply_text = make_smart_reply(msg)
                rr = requests.post(
                    f"{GRAPH_URL}/{comment_id}/comments",
                    data={"access_token": FB_ACCESS_TOKEN, "message": reply_text},
                    timeout=20,
                )
                if rr.status_code == 200:
                    replied_count += 1
                    send_telegram(f"💬 تم الرد تلقائياً على تعليق:\n«{msg}»\n\nالرد:\n{reply_text}")

        print(f"انتهى الفحص. عدد الردود الجديدة: {replied_count}")
    except Exception as e:
        send_telegram(f"❌ خطأ في auto_reply.py: {e}")
        raise


if __name__ == "__main__":
    main()
