import os
import random
import requests

FB_PAGE_ID = os.environ["FB_PAGE_ID"].strip()
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()
GRAPH_URL = "https://graph.facebook.com/v21.0"

REPLIES_DOWNLOAD = [
    "أهلاً بك! تواصل معنا على الرسائل بنبعتلك رابط تحميل تطبيق ديوني مباشرة مع شرح سريع للتثبيت.",
    "حياك الله، اكتب لنا على الخاص وراح يوصلك رابط النسخة الأخيرة من التطبيق فوراً.",
]

REPLIES_RECOVERY = [
    "لا تقلق نهائياً، لو الجوال اتفرمت أو خرب بتتواصل مع الإدارة وبتسترجع كل بياناتك بسهولة.",
    "حساباتك بأمان مع تطبيق ديوني، في حال فرمتة أو تلف الجوال تواصل مع الإدارة لاسترجاع كل بياناتك.",
]

REPLIES_OFFLINE = [
    "نعم، التطبيق يعمل أوفلاين بدون إنترنت وخفيف جداً على الجوالات الضعيفة والمتوسطة.",
    "صحيح، كل بيانات الزباين محفوظة على جوالك وتقدر تشتغل عليه بدون نت في أي وقت.",
]

REPLIES_GENERAL = [
    "أهلاً بك في صفحة تطبيق ديوني! لو عندك أي استفسار أو حاب تحصل على التطبيق راسلنا على الخاص.",
    "شكراً لتعليقك! تواصل معنا على الرسائل لو بدك نسخة التطبيق أو تفاصيل أكثر.",
]


def pick_reply(comment_text):
    t = comment_text.lower()
    if any(k in t for k in ("رابط", "تحميل", "كيف احمل", "نسخة", "وين التطبيق")):
        return random.choice(REPLIES_DOWNLOAD)
    if any(k in t for k in ("فرمت", "خرب", "ضاع", "استرجاع", "نسخ")):
        return random.choice(REPLIES_RECOVERY)
    if any(k in t for k in ("نت", "انترنت", "أوفلاين", "اوفلاين", "سعر", "بكم")):
        return random.choice(REPLIES_OFFLINE)
    return random.choice(REPLIES_GENERAL)


def main():
    r = requests.get(
        f"{GRAPH_URL}/{FB_PAGE_ID}/published_posts",
        params={"access_token": FB_ACCESS_TOKEN, "limit": 5, "fields": "id"},
        timeout=30,
    )
    if r.status_code != 200:
        print("تعذّر جلب المنشورات:", r.text)
        return

    for post in r.json().get("data", []):
        pid = post["id"]
        cr = requests.get(
            f"{GRAPH_URL}/{pid}/comments",
            params={"access_token": FB_ACCESS_TOKEN, "fields": "id,message,from,comments"},
            timeout=20,
        )
        if cr.status_code != 200:
            continue
        for c in cr.json().get("data", []):
            # تخطي تعليقات الصفحة نفسها أو التعليقات التي تم الرد عليها مسبقاً
            if c.get("from", {}).get("id") == FB_PAGE_ID:
                continue
            if c.get("comments", {}).get("data"):
                continue
            reply_text = pick_reply(c.get("message", ""))
            requests.post(
                f"{GRAPH_URL}/{c['id']}/comments",
                data={"access_token": FB_ACCESS_TOKEN, "message": reply_text},
                timeout=20,
            )


if __name__ == "__main__":
    main()
