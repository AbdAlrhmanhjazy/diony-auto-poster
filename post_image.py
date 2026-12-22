import json
import os
import random
import re
import traceback
from PIL import Image, ImageDraw
import requests

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
FB_PAGE_ID = os.environ["FB_PAGE_ID"].strip()
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

GRAPH_URL = "https://graph.facebook.com/v21.0"

TEMPLATES = [
    {"name": "احسبها معي", "bg": (30, 41, 59), "accent": (251, 146, 60), "tag": "سلسلة احسبها معي"},
    {"name": "بقالات ومحلات", "bg": (15, 23, 42), "accent": (34, 197, 94), "tag": "للبقالات والمحلات"},
    {"name": "نقط شحن الجوالات", "bg": (23, 37, 84), "accent": (56, 189, 248), "tag": "لنقط شحن الجوالات"},
    {"name": "بسط الدخان", "bg": (24, 24, 27), "accent": (245, 158, 11), "tag": "لبسط الدخان"},
    {"name": "مجتمع ديوني", "bg": (6, 78, 59), "accent": (110, 231, 183), "tag": "مجتمع أصحاب المحلات"},
]

TOPICS = [
    "سلسلة احسبها معي: صاحب نقطة شحن بيبيع بـ 500 في اليوم، كيف يكتشف وين راحوا 50 شيكل نقصوا من الدرج؟",
    "دعوة للانضمام لمجموعة مستخدمي تطبيق ديوني على فيسبوك لمشاركة التجارب والأسئلة مع أصحاب المحلات",
    "تذكير بالمنشور المثبت في أعلى الصفحة: فيه فيديو شرح سريع + رابط التحميل + طريقة التواصل مع الإدارة عند فرمتة الجوال",
    "ميزة كشف الحساب PDF وإرساله للزبون على واتساب بضغطة زر",
    "سؤال تفاعلي: أكبر مبلغ دين ضاع عليك بسبب دفتر ضاع أو جوال خرب؟",
    "كيف يحمي رمز PIN حسابات محلك، ولو اتفرمت الجوال تتواصل مع الإدارة لاسترجاع بياناتك",
]

HASHTAGS_POOL = [
    "#تطبيق_ديوني #احسبها_معي #ديون #محلات #بقالة",
    "#تطبيق_ديوني #نقطة_شحن #حسابات #أوفلاين #أندرويد",
    "#تطبيق_ديوني #بسطة_دخان #إدارة_محلات #دفتر_ديون",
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


def get_available_models():
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={GEMINI_API_KEY}"
    r = requests.get(url, timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"فشل جلب قائمة الموديلات ({r.status_code}): {r.text}")
    models = []
    for m in r.json().get("models", []):
        if "generateContent" in m.get("supportedGenerationMethods", []):
            name = m["name"].replace("models/", "")
            models.append(name)
    return models


def call_gemini(prompt):
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    available = get_available_models()
    if not available:
        raise RuntimeError("المفتاح الحالي لا يحتوي على أي موديل يدعم generateContent.")

    last_err = None
    for model in available:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        r = requests.post(url, json=payload, timeout=30)
        if r.status_code == 200:
            raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
            return json.loads(raw)
        last_err = f"{model} -> {r.status_code}: {r.text}"
    raise RuntimeError(f"لم يعمل أي موديل. آخر خطأ: {last_err}")


def generate_post_content(tpl):
    topic = random.choice(TOPICS)
    tags = random.choice(HASHTAGS_POOL)
    prompt = f"""
اكتب محتوى منشور صورة تسويقية لتطبيق أندرويد اسمه «تطبيق ديوني» (يعمل أوفلاين بدون إنترنت).
الفئة/القالب: {tpl['name']}
الموضوع: {topic}

معلومة مهمة:
- عند ذكر فرمتة الجوال أو خرابه، وضّح أن الزبون يتواصل مع الإدارة لاسترجاع كل بياناته (ولا تتكلم عن نسخ سحابي تلقائي).
- اذكر في نهاية البوست أو التعليق الأول أن رابط التحميل وفيديو الشرح موجود في المنشور المثبت في أعلى الصفحة، ويمكن الانضمام لمجموعة المستخدمين.
- أضف في نهاية الـ caption هذه الهاشتاجات: {tags}

أعطني الرد بصيغة JSON فقط بدون أي كلام إضافي:
{{
  "caption": "نص المنشور الجذاب على فيسبوك مع الهاشتاجات",
  "comment": "أول تعليق يوجه الزبون للمنشور المثبت للتحميل وللتواصل مع الإدارة ومجموعة المستخدمين"
}}
"""
    return call_gemini(prompt)


def create_image(tpl, out_path="post_img.png"):
    w, h = 1080, 1080
    img = Image.new("RGB", (w, h), tpl["bg"])
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, w, 24], fill=tpl["accent"])
    draw.rectangle([0, h - 24, w, h], fill=tpl["accent"])
    draw.rounded_rectangle([60, 70, w - 60, h - 70], radius=36, outline=tpl["accent"], width=4)

    screenshots_dir = "screenshots"
    if os.path.isdir(screenshots_dir):
        files = [f for f in os.listdir(screenshots_dir) if f.lower().endswith((".png", ".jpg", ".jpeg"))]
        if files:
            shot_path = os.path.join(screenshots_dir, random.choice(files))
            shot = Image.open(shot_path).convert("RGB")
            shot.thumbnail((680, 680))
            sx = (w - shot.width) // 2
            sy = (h - shot.height) // 2 + 20
            img.paste(shot, (sx, sy))

    img.save(out_path)
    return out_path


def upload_photo(img_path, caption, first_comment):
    url = f"{GRAPH_URL}/{FB_PAGE_ID}/photos"
    with open(img_path, "rb") as f:
        r = requests.post(
            url,
            data={"access_token": FB_ACCESS_TOKEN, "caption": caption},
            files={"source": f},
            timeout=60,
        )
    r.raise_for_status()
    post_id = r.json().get("post_id") or r.json().get("id")

    if post_id and first_comment:
        requests.post(
            f"{GRAPH_URL}/{post_id}/comments",
            data={"access_token": FB_ACCESS_TOKEN, "message": first_comment},
            timeout=30,
        )
    return post_id


def main():
    try:
        tpl = random.choice(TEMPLATES)
        content = generate_post_content(tpl)
        img_path = create_image(tpl, "post_img.png")
        post_id = upload_photo(img_path, content["caption"], content.get("comment", ""))
        send_telegram(
            f"✅ تم نشر صورة جديدة على صفحة «تطبيق ديوني»\n"
            f"🎨 القالب: {tpl['name']}\n"
            f"🆔 ID: {post_id}\n"
            f"🔗 https://www.facebook.com/{post_id}"
        )
    except Exception as e:
        send_telegram(f"❌ فشل تشغيل post_image.py\nالخطأ: {e}")
        traceback.print_exc()
        raise


if __name__ == "__main__":
    main()
