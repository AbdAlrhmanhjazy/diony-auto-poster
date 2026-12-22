import os
import requests

FB_PAGE_ID = os.environ["FB_PAGE_ID"]
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"]
TG_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
TG_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
GRAPH_URL = "https://graph.facebook.com/v21.0"

def main():
    url = f"{GRAPH_URL}/{FB_PAGE_ID}/posts"
    params = {
        "access_token": FB_ACCESS_TOKEN,
        "limit": 10,
        "fields": "id,message,created_time,comments.summary(true),likes.summary(true)",
    }
    r = requests.get(url, params=params, timeout=30)
    posts = r.json().get("data", []) if r.status_code == 200 else []

    total_likes = 0
    total_comments = 0
    best_post = None
    best_score = -1

    for p in posts:
        likes = p.get("likes", {}).get("summary", {}).get("total_count", 0)
        comments = p.get("comments", {}).get("summary", {}).get("total_count", 0)
        total_likes += likes
        total_comments += comments
        if likes + comments > best_score:
            best_score = likes + comments
            best_post = (p.get("message") or "بدون نص")[:60]

    msg = (
        f"📊 التقرير اليومي لصفحة «تطبيق ديوني»\n\n"
        f"📌 آخر {len(posts)} منشورات:\n"
        f"👍 إجمالي الإعجابات: {total_likes}\n"
        f"💬 إجمالي التعليقات: {total_comments}\n\n"
        f"🏆 أقوى منشور تفاعلاً:\n«{best_post}...» ({best_score} تفاعل)"
    )

    requests.post(
        f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
        data={"chat_id": TG_CHAT_ID, "text": msg},
        timeout=20,
    )
    print("✅ تم إرسال التقرير إلى تيليجرام بنجاح!")

if __name__ == "__main__":
    main()
