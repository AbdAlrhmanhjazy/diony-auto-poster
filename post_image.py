import json
import os
import random
import re
import time
import traceback
from PIL import Image, ImageDraw
import requests

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
FB_PAGE_ID = os.environ["FB_PAGE_ID"].strip()
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

GRAPH_URL = "https://graph.facebook.com/v21.0"

WEBSITE_URL = "https://abdalrhmanhjazy.github.io/diony-auto-poster/"
DOWNLOAD_URL = "https://github.com/AbdAlrhmanhjazy/Daftre/releases/latest/download/Diony.apk"
WHATSAPP_URL = "https://wa.me/972598772126"

FIRST_COMMENT_TEXT = (
    "🌐 صفحة تطبيق ديوني (الشرح بالفيديو + الصور + كل الميزات):\n"
    f"{WEBSITE_URL}\n\n"
    "📥 رابط تحميل تطبيق ديوني مباشرة:\n"
    f"{DOWNLOAD_URL}\n\n"
    "💬 للتواصل مع الإدارة أو الاستفسار (واسترجاع البيانات عند فرمتة الجوال) على واتساب:\n"
    f"{WHATSAPP_URL}"
)

THEMES = [
    {"name": "أخضر ديوني الفخم", "bg": (8, 36, 28), "card": (14, 58, 44), "accent": (245, 158, 11)},
    {"name": "زمردي داكن", "bg": (6, 46, 36), "card": (12, 74, 58), "accent": (251, 146, 60)},
    {"name": "كحلي مالي", "bg": (11, 25, 38), "card": (18, 42, 62), "accent": (34, 197, 94)},
]

TOPICS = [
    "مخصص لأصحاب نقط الشحن: بيعت بـ 500 في اليوم، كيف تكتشف وين راحوا 50 شيكل نقصوا من الدرج في ثواني؟",
    "مخصص لأصحاب البقالات: لما ييجي زبون مستعجل وتنسى تسجل عليه الدين على الورق، كيف بتخسر آخر الشهر؟",
    "مخصص لأصحاب بسط الدخان: تراكم المبالغ الصغيرة (5 و10 شيكل) آخر اليوم وكيف يجمعها تطبيق ديوني تلقائياً",
    "إخراج كشف حساب PDF ومشاركته للزبون على واتساب في 5 ثواني بدون إحراج",
    "سؤال تفاعلي: كم مرة ضاع عليك دين بسبب دفتر تمزق أو تبلل أو جوال اتفرمت؟",
    "زر العين السحري لإخفاء الأرقام أمام الزبائن + حماية الحسابات برمز PIN",
    "فصل ديون الزبائن (لك) عن مستحقات التجار (عليك) ومعرفة الرصيد الصافي فوراً",
]

HASHTAGS_POOL = [
    "#تطبيق_ديوني #احسبها_معي #ديون #محلات #بقالة",
    "#تطبيق_ديوني #نقطة_شحن #حسابات #بدون_إنترنت #أندرويد",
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
            models.append(m["name"].replace("models/", ""))
    return models


def call_gemini(prompt):
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    available = get_available_models()
    if not available:
        raise RuntimeError("المفتاح الحالي لا يحتوي على أي موديل يدعم generateContent.")

    last_err = None
    for model in available:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        try:
            r = requests.post(url, json=payload, timeout=60)
            if r.status_code == 200:
                raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
                if match:
                    return json.loads(match.group(0))
                last_err = f"{model} -> الرد لا يحتوي على JSON صحيح"
            else:
                last_err = f"{model} -> {r.status_code}: {r.text}"
        except Exception as e:
            last_err = f"{model} -> خطأ في الاتصال أو المهلة: {e}"
    raise RuntimeError(f"لم يعمل أي موديل. آخر خطأ: {last_err}")


def generate_post_caption(theme):
    topic = random.choice(TOPICS)
    tags = random.choice(HASHTAGS_POOL)
    prompt = f"""
اكتب منشور فيسبوك تسويقي قصير وجذاب لتطبيق أندرويد اسمه «تطبيق ديوني» (يعمل بدون إنترنت بالكامل، خفيف على الجوالات).
الموضوع الدقيق المطلوب التركيز عليه: {topic}

تعليمات مهمة:
- ركّز على المشكلة الدقيقة والموقف اليومي، ولا تتكلم بشكل عام أو تكرر كل الميزات.
- عند ذكر فرمتة الجوال أو خرابه، وضّح أن الزبون يتواصل مع الإدارة لاسترجاع كل بياناته.
- اذكر في نهاية البوست أن رابط صفحة التطبيق والتحميل والتواصل موجود في أول تعليق.
- أضف في نهاية الـ caption هذه الهاشتاجات: {tags}

أعطني الرد بصيغة JSON فقط بدون أي كلام إضافي:
{{
  "caption": "نص المنشور الجذاب على فيسبوك مع الهاشتاجات"
}}
"""
    return call_gemini(prompt)


def find_screenshots_dir():
    for path in ["screenshots/screenshots", "screenshots"]:
        if os.path.isdir(path):
            files = [f for f in os.listdir(path) if f.lower().endswith((".png", ".jpg", ".jpeg"))]
            if files:
                return path, files
    raise RuntimeError("لم يتم العثور على صور داخل مجلد screenshots أو screenshots/screenshots.")


def create_premium_app_image(theme, out_path="post_img.png"):
    w, h = 1080, 1080
    img = Image.new("RGB", (w, h), theme["bg"])
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, w, 18], fill=theme["accent"])
    draw.rectangle([0, h - 18, w, h], fill=theme["accent"])
    draw.rounded_rectangle([48, 48, w - 48, h - 48], radius=40, fill=theme["card"], outline=theme["accent"], width=3)

    draw.ellipse([w - 220, -80, w + 80, 220], outline=theme["accent"], width=2)
    draw.ellipse([-80, h - 220, 220, h + 80], outline=theme["accent"], width=2)

    shots_dir, files = find_screenshots_dir()
    shot_path = os.path.join(shots_dir, random.choice(files))
    shot = Image.open(shot_path).convert("RGB")

    shot.thumbnail((560, 860), Image.LANCZOS)
    sx = (w - shot.width) // 2
    sy = (h - shot.height) // 2

    pad = 16
    draw.rounded_rectangle(
        [sx - pad + 10, sy - pad + 14, sx + shot.width + pad + 10, sy + shot.height + pad + 14],
        radius=42,
        fill=(4, 15, 12),
    )
    draw.rounded_rectangle(
        [sx - pad, sy - pad, sx + shot.width + pad, sy + shot.height + pad],
        radius=38,
        fill=(20, 24, 28),
        outline=theme["accent"],
        width=4,
    )

    img.paste(shot, (sx, sy))
    img.save(out_path, quality=95)
    return out_path


def upload_photo(img_path, caption):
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

    comment_status = "لم تتم المحاولة"
    if post_id:
        time.sleep(5)
        try:
            cr = requests.post(
                f"{GRAPH_URL}/{post_id}/comments",
                data={"access_token": FB_ACCESS_TOKEN, "message": FIRST_COMMENT_TEXT},
                timeout=30,
            )
            if cr.status_code == 200:
                comment_status = "✅ تم إضافة التعليق الأول بنجاح"
            else:
                comment_status = f"❌ فشل التعليق ({cr.status_code}): {cr.text}"
        except Exception as e:
            comment_status = f"❌ خطأ أثناء إضافة التعليق: {e}"

    return post_id, comment_status


def upload_photo_story(img_path):
    with open(img_path, "rb") as f:
        r1 = requests.post(
            f"{GRAPH_URL}/{FB_PAGE_ID}/photos",
            data={"access_token": FB_ACCESS_TOKEN, "published": "false"},
            files={"source": f},
            timeout=60,
        )
    r1.raise_for_status()
    photo_id = r1.json().get("id")
    if not photo_id:
        raise RuntimeError(f"لم يتم استلام photo_id للقصة: {r1.text}")

    r2 = requests.post(
        f"{GRAPH_URL}/{FB_PAGE_ID}/photo_stories",
        data={"access_token": FB_ACCESS_TOKEN, "photo_id": photo_id},
        timeout=60,
    )
    r2.raise_for_status()
    return r2.json().get("post_id") or r2.json().get("id")


def main():
    try:
        theme = random.choice(THEMES)
        content = generate_post_caption(theme)
        img_path = create_premium_app_image(theme, "post_img.png")
        post_id, comment_status = upload_photo(img_path, content["caption"])

        try:
            story_id = upload_photo_story(img_path)
            story_status = f"✅ تم نشر الستوري: {story_id}"
        except Exception as se:
            story_status = f"❌ فشل الستوري: {se}"

        send_telegram(
            f"✅ تم نشر صورة جديدة على صفحة «تطبيق ديوني»\n"
            f"🎨 الثيم: {theme['name']}\n"
            f"🆔 ID: {post_id}\n"
            f"💬 التعليق: {comment_status}\n"
            f"📖 الستوري: {story_status}\n"
            f"🔗 https://www.facebook.com/{post_id}"
        )
    except Exception as e:
        send_telegram(f"❌ فشل تشغيل post_image.py\nالخطأ: {e}")
        traceback.print_exc()
        raise


if __name__ == "__main__":
    main()
