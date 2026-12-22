import os
import requests

PAGE_ID = os.environ["FB_PAGE_ID"]
ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"]
GRAPH_URL = "https://graph.facebook.com/v21.0"

DOWNLOAD_LINK = "https://github.com/AbdAlrhmanhjazy/Daftre/releases/latest/download/Diony.apk"

# الكلمات المفتاحية التي تفعل الرد التلقائي
KEYWORDS = ["ديوني", "تم", "رابط", "تحميل", "ارسل", "ابعت", "التطبيق", "هات", "بدي", "وين", "apk"]

REPLY_MESSAGE = (
    "أهلاً بك يا غالي! 🌹 تفضل رابط التحميل المباشر لتطبيق «ديوني» (أندرويد - يعمل بدون نت):\n"
    f"{DOWNLOAD_LINK}\n\n"
    "لو واجهت أي سؤال بعد التثبيت، ابعتلنا على رسائل الصفحة وبنساعدك فوراً!"
)

def get_recent_posts(limit=5):
    url = f"{GRAPH_URL}/{PAGE_ID}/posts"
    params = {"access_token": ACCESS_TOKEN, "limit": limit, "fields": "id"}
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    return r.json().get("data", [])

def get_comments(post_id):
    url = f"{GRAPH_URL}/{post_id}/comments"
    params = {
        "access_token": ACCESS_TOKEN,
        "fields": "id,message,from,comments{from}",
        "limit": 50,
    }
    r = requests.get(url, params=params, timeout=30)
    if r.status_code != 200:
        return []
    return r.json().get("data", [])

def already_replied_by_page(comment):
    replies = comment.get("comments", {}).get("data", [])
    for rep in replies:
        if rep.get("from", {}).get("id") == PAGE_ID:
            return True
    return False

def reply_to_comment(comment_id):
    url = f"{GRAPH_URL}/{comment_id}/comments"
    data = {"message": REPLY_MESSAGE, "access_token": ACCESS_TOKEN}
    r = requests.post(url, data=data, timeout=30)
    return r.status_code == 200

def main():
    posts = get_recent_posts(limit=5)
    replied_count = 0

    for post in posts:
        post_id = post["id"]
        comments = get_comments(post_id)

        for c in comments:
            # تجاهل تعليقات الصفحة نفسها
            if c.get("from", {}).get("id") == PAGE_ID:
                continue

            # تجاهل التعليقات التي ردّت عليها الصفحة مسبقاً
            if already_replied_by_page(c):
                continue

            text = (c.get("message") or "").strip().lower()
            if any(k in text for k in KEYWORDS):
                if reply_to_comment(c["id"]):
                    print(f"✅ تم الرد على تعليق: {text}")
                    replied_count += 1

    print(f"اكتمل الفحص. عدد الردود الجديدة: {replied_count}")

if __name__ == "__main__":
    main()
