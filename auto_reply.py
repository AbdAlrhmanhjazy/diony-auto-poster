import os
import random
import requests

FB_PAGE_ID = os.environ["FB_PAGE_ID"].strip()
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()
GRAPH_URL = "https://graph.facebook.com/v21.0"

DOWNLOAD_URL = "https://github.com/AbdAlrhmanhjazy/Daftre/releases/latest/download/Diony.apk"
WHATSAPP_URL = "https://wa.me/972598772126"

REPLIES = [
    f"أهلاً بك! تفضل رابط تحميل تطبيق ديوني مباشرة:\n{DOWNLOAD_URL}\n\nوللتواصل مع الإدارة على واتساب:\n{WHATSAPP_URL}",
    f"حياك الله، تقدر تحمّل تطبيق ديوني من الرابط التالي:\n{DOWNLOAD_URL}\n\nولأي استفسار أو مساعدة تواصل معنا واتساب:\n{WHATSAPP_URL}",
]


def main():
    r = requests.get(
        f"{GRAPH_URL}/{FB_PAGE_ID}/published_posts",
        params={"access_token": FB_ACCESS_TOKEN, "limit": 10, "fields": "id"},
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

            reply_text = random.choice(REPLIES)
            requests.post(
                f"{GRAPH_URL}/{c['id']}/comments",
                data={"access_token": FB_ACCESS_TOKEN, "message": reply_text},
                timeout=20,
            )


if __name__ == "__main__":
    main()
