import os
import random
import time
import requests
from google import genai

# قراءة المفاتيح من GitHub Secrets
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
FB_PAGE_ID = os.environ["FB_PAGE_ID"]
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"]
IG_USER_ID = os.environ.get("IG_USER_ID", "").strip()
GITHUB_REPO = os.environ.get("GITHUB_REPOSITORY", "")
GITHUB_REF = os.environ.get("GITHUB_REF_NAME", "main")

GRAPH_VERSION = "v21.0"


def generate_caption():
    client = genai.Client(api_key=GEMINI_API_KEY)
    topics = [
        "التطبيق يعمل بدون إنترنت 100% ومناسب في كل الأوقات",
        "إرسال كشف حساب PDF أو مصور للزبون بضغطة زر",
        "فصل كامل بين ديون الزبائن وديون التجار والموردين",
        "تذكير تلقائي عبر واتساب ورسائل SMS مباشرة من الجوال",
        "حماية بيانات المحل برمز PIN وآلة حاسبة مدمجة",
        "وداعاً للدفتر الورقي وضياع الحسابات — كل شيء محفوظ في جوالك",
    ]
    topic = random.choice(topics)

    prompt = f"""
اكتب منشوراً تسويقياً قصيراً وجذاباً باللهجة البيضاء/الشامية القريبة للتجار وأصحاب المحلات لتطبيق "ديوني" (تطبيق إدارة الديون والحسابات).
ركّز في هذا المنشور على ميزة: ({topic}).
الشروط:
- ابدأ بجملة خطّافة (Hook) تلامس مشكلة حقيقية عند التاجر.
- استخدم نقاط مختصرة وإيموجي مناسب بدون مبالغة.
- اختم بدعوة واضحة للتواصل عبر واتساب لتفعيل النسخة: https://wa.me/972598772126
- أضف 4 هاشتاجات مناسبة في النهاية.
- لا تكتب أي مقدمات، أعطني نص المنشور مباشرة.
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
        raise FileNotFoundError(f"مجلد {folder} فارغ! أضف ملفات أولاً.")
    return random.choice(files)


def post_image_facebook(caption, image_path):
    url = f"https://graph.facebook.com/{GRAPH_VERSION}/{FB_PAGE_ID}/photos"
    with open(image_path, "rb") as img:
        files = {"source": img}
        data = {
            "caption": caption,
            "access_token": FB_ACCESS_TOKEN,
        }
        r = requests.post(url, data=data, files=files, timeout=60)
    print("Facebook Image Status:", r.status_code, r.text)
    r.raise_for_status()
    return r.json()


def post_image_instagram(caption, image_filename):
    if not IG_USER_ID or not GITHUB_REPO:
        print("تم تخطي إنستغرام: IG_USER_ID غير مضاف أو المستودع خاص (يجب رابط مباشر عام للصورة).")
        return

    image_url = f"https://raw.githubusercontent.com/{GITHUB_REPO}/{GITHUB_REF}/images/{image_filename}"
    create_url = f"https://graph.facebook.com/{GRAPH_VERSION}/{IG_USER_ID}/media"
    r1 = requests.post(create_url, data={
        "image_url": image_url,
        "caption": caption,
        "access_token": FB_ACCESS_TOKEN,
    }, timeout=60)
    print("IG Create Container:", r1.status_code, r1.text)
    if r1.status_code != 200:
        return

    creation_id = r1.json().get("id")
    time.sleep(5)

    publish_url = f"https://graph.facebook.com/{GRAPH_VERSION}/{IG_USER_ID}/media_publish"
    r2 = requests.post(publish_url, data={
        "creation_id": creation_id,
        "access_token": FB_ACCESS_TOKEN,
    }, timeout=60)
    print("IG Publish:", r2.status_code, r2.text)


if __name__ == "__main__":
    filename = pick_media("images", (".jpg", ".jpeg", ".png"))
    image_path = os.path.join("images", filename)
    caption = generate_caption()

    print("=== النص المولّد ===\n", caption)
    print("=== الصورة المختارة ===\n", image_path)

    post_image_facebook(caption, image_path)
    post_image_instagram(caption, filename)
