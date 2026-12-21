import os
import random
import time
import requests
from google import genai

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
FB_PAGE_ID = os.environ["FB_PAGE_ID"]
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"]
IG_USER_ID = os.environ.get("IG_USER_ID", "").strip()
GITHUB_REPO = os.environ.get("GITHUB_REPOSITORY", "")
GITHUB_REF = os.environ.get("GITHUB_REF_NAME", "main")

GRAPH_VERSION = "v21.0"


def generate_video_caption():
    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = """
اكتب وصفاً قصيراً ومشوقاً لفيديو ريلز (Reels) لتطبيق "ديوني" لإدارة ديون المحلات والزبائن بدون إنترنت.
الشروط:
- سطر أول جذاب يشجع المشاهد يكمّل الفيديو.
- إشارة سريعة لمميزات: بدون نت، كشف حساب PDF، تذكير واتساب وSMS، فصل ديون الزبائن عن التجار.
- اختم بـ: اكتب "تفاصيل" بالتعليقات أو تواصل واتساب فوراً: https://wa.me/972598772126
- أضف 5 هاشتاجات مناسبة للريلز والتجارة.
- لا تكتب أي مقدمات.
"""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return response.text.strip()


def pick_media(folder, extensions):
    if not os.path.isdir(folder):
        raise FileNotFoundError(f"المجلد {folder} غير موجود!")
    files = [
        f for f in os.listdir(folder)
        if f.lower().endswith(extensions)
    ]
    if not files:
        raise FileNotFoundError(f"مجلد {folder} فارغ! أضف ملفات فيديو .mp4 أولاً.")
    return random.choice(files)


def post_video_facebook(caption, video_path):
    url = f"https://graph-video.facebook.com/{GRAPH_VERSION}/{FB_PAGE_ID}/videos"
    with open(video_path, "rb") as vid:
        files = {"source": vid}
        data = {
            "description": caption,
            "access_token": FB_ACCESS_TOKEN,
        }
        r = requests.post(url, data=data, files=files, timeout=180)
    print("Facebook Video Status:", r.status_code, r.text)
    r.raise_for_status()
    return r.json()


def post_reel_instagram(caption, video_filename):
    if not IG_USER_ID or not GITHUB_REPO:
        print("تم تخطي إنستغرام: IG_USER_ID غير مضاف.")
        return

    video_url = f"https://raw.githubusercontent.com/{GITHUB_REPO}/{GITHUB_REF}/videos/{video_filename}"
    create_url = f"https://graph.facebook.com/{GRAPH_VERSION}/{IG_USER_ID}/media"
    r1 = requests.post(create_url, data={
        "media_type": "REELS",
        "video_url": video_url,
        "caption": caption,
        "access_token": FB_ACCESS_TOKEN,
    }, timeout=60)
    print("IG Reel Create:", r1.status_code, r1.text)
    if r1.status_code != 200:
        return

    creation_id = r1.json().get("id")
    # انتظار معالجة الفيديو على سيرفرات إنستغرام
    for _ in range(12):
        status_url = f"https://graph.facebook.com/{GRAPH_VERSION}/{creation_id}"
        st = requests.get(status_url, params={
            "fields": "status_code",
            "access_token": FB_ACCESS_TOKEN,
        }, timeout=30).json()
        print("IG Reel Status:", st)
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            print("فشلت معالجة الفيديو على إنستغرام.")
            return
        time.sleep(10)

    publish_url = f"https://graph.facebook.com/{GRAPH_VERSION}/{IG_USER_ID}/media_publish"
    r2 = requests.post(publish_url, data={
        "creation_id": creation_id,
        "access_token": FB_ACCESS_TOKEN,
    }, timeout=60)
    print("IG Reel Publish:", r2.status_code, r2.text)


if __name__ == "__main__":
    filename = pick_media("videos", (".mp4", ".mov"))
    video_path = os.path.join("videos", filename)
    caption = generate_video_caption()

    print("=== النص المولّد ===\n", caption)
    print("=== الفيديو المختار ===\n", video_path)

    post_video_facebook(caption, video_path)
    post_reel_instagram(caption, filename)
