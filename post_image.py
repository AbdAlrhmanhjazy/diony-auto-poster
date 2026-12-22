import glob
import os
import random
import textwrap
import time
from datetime import datetime
import requests
from PIL import Image, ImageDraw, ImageFont
from google import genai

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
FB_PAGE_ID = os.environ["FB_PAGE_ID"]
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"]
GRAPH_VERSION = "v21.0"

DIRECT_DOWNLOAD_URL = "https://github.com/AbdAlrhmanhjazy/Daftre/releases/latest/download/Diony.apk"
GITHUB_RELEASE_API = "https://api.github.com/repos/AbdAlrhmanhjazy/Daftre/releases/latest"
WHATSAPP_URL = "https://wa.me/972598772126"

TOPICS = [
    "موقف محرج مع زبون أنكر إنه أخذ أغراض بدَين لأن الورقة انقطعت أو ضاعت",
    "تعب صاحب البقالة آخر اليوم وهو بيحسب الدفتر الورقي وبيلاقي فرق في الحساب",
    "صاحب نقطة شحن جوالات بينسى يسجّل رصيد زبون مستعجل وقت الزحمة",
    "صاحب بسطة دخان بيعطي علب بالدَين وبعد أسبوع بينسى كم صار عالزبون",
    "انقطاع الإنترنت عند التاجر وحاجته لتطبيق حسابات شغال أوفلاين بدون نت",
    "إحراج مطالبة الزبون بالفلوس وجهاً لوجه، وكيف تذكير الواتساب الرسمي في التطبيق بحل المشكلة بذوق",
    "ميزة كشف الحساب PDF بضغطة زر وأثرها في كسب ثقة الزبون",
    "حماية حسابات المحل برقم سري PIN ونسخ احتياطي آمن لو الجوال اتفرمت أو خرب",
]

THEMES = [
    ((11, 56, 42, 255), (218, 179, 86, 255), (235, 235, 235, 255)),
    ((15, 23, 42, 255), (56, 189, 248, 255), (226, 232, 240, 255)),
    ((30, 27, 75, 255), (167, 139, 250, 255), (245, 243, 255, 255)),
    ((69, 10, 32, 255), (251, 113, 133, 255), (255, 241, 242, 255)),
    ((17, 24, 39, 255), (245, 158, 11, 255), (243, 244, 246, 255)),
    ((12, 45, 72, 255), (45, 212, 191, 255), (240, 253, 250, 255)),
]


def get_font(size):
    for p in [
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def get_latest_version():
    try:
        r = requests.get(GITHUB_RELEASE_API, timeout=10)
        if r.status_code == 200:
            return r.json().get("tag_name", "")
    except Exception:
        pass
    return ""


def call_gemini_with_fallback(prompt):
    client = genai.Client(api_key=GEMINI_API_KEY)
    for model_name in ["gemini-3.5-flash-lite", "gemini-2.5-flash"]:
        try:
            return client.models.generate_content(
                model=model_name, contents=prompt
            ).text.strip()
        except Exception as e:
            print(f"⚠️ فشل الموديل {model_name}: {e} — تجربة البديل...")
            time.sleep(2)
    raise RuntimeError("تعذّر الاتصال بموديلات Gemini حالياً.")


def generate_post():
    chosen_topic = random.choice(TOPICS)
    seed = datetime.now().strftime("%Y-%m-%d %H:%M")

    prompt = f"""
أنت خبير تسويق ميداني للتجار وأصحاب المحلات البسطاء: نقاط شحن الجوالات، المحلات والبقالات، وبسطات الدخان.
اكتب منشور فيسبوك قصير وجذاب باللهجة البيضاء القريبة من الشارع عن تطبيق "ديوني" (تطبيق أندرويد أوفلاين لإدارة الديون).

ركز على هذا الموضوع: «{chosen_topic}»
معرّف التنويع: {seed}

القواعد:
1. ابدأ بسطر خطّاف (Hook) يلمس وجع التاجر اليومي.
2. لا تضع أي روابط نهائياً داخل النص.
3. اذكر أن التطبيق متاح بتجربة مجانية 10 أيام ويعمل بدون إنترنت.
4. اختم بدعوة واضحة للتعليق: "اكتب كلمة (ديوني) أو (تم) في تعليق وهيبعتلك رابط التحميل المباشر فوراً 👇"
5. أضف 4 هاشتاجات.

أعطني الرد بهذا الشكل فقط:
HEADLINE: عنوان رئيسي قصير جداً (3 إلى 5 كلمات)
BODY: جملة واحدة قصيرة تصف الميزة
CAPTION: نص المنشور الكامل
"""
    txt = call_gemini_with_fallback(prompt)
    headline = "ديون محلك وبسطتك بأمان"
    body = "تطبيق ديوني لنقاط الشحن والمحلات وبسطات الدخان — يعمل بدون إنترنت."
    caption = txt

    for ln in txt.splitlines():
        if ln.startswith("HEADLINE:"):
            headline = ln.replace("HEADLINE:", "").strip()
        elif ln.startswith("BODY:"):
            body = ln.replace("BODY:", "").strip()
        elif ln.startswith("CAPTION:"):
            caption = txt[txt.find("CAPTION:") + len("CAPTION:") :].strip()
            break
    return headline, body, caption


def get_random_screenshot():
    files = []
    for ext in ("*.png", "*.jpg", "*.jpeg"):
        files.extend(glob.glob(os.path.join("screenshots", ext)))
    return random.choice(files) if files else None


def make_image(headline, body, out_path="generated_post.png"):
    W, H = 1080, 1080
    bg_color, accent_color, body_color = random.choice(THEMES)
    template = random.choice(["mockup", "compare", "feature"])

    img = Image.new("RGBA", (W, H), bg_color)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((30, 30, W - 30, H - 30), radius=40, outline=accent_color, width=5)

    font_top = get_font(36)
    draw.text((W // 2, 85), "تطبيق ديوني", font=font_top, fill=accent_color, anchor="mm", direction="rtl")

    font_head = get_font(52)
    draw.text((W // 2, 155), headline, font=font_head, fill=(255, 255, 255, 255), anchor="mm", direction="rtl")

    shot_path = get_random_screenshot()

    if template == "compare":
        # قالب مقارنة: دفتر ورقي vs تطبيق ديوني
        draw.rounded_rectangle((60, 240, W // 2 - 20, 880), radius=30, fill=(60, 20, 20, 200), outline=(239, 68, 68, 255), width=4)
        draw.rounded_rectangle((W // 2 + 20, 240, W - 60, 880), radius=30, fill=(20, 60, 35, 200), outline=(34, 197, 94, 255), width=4)

        f_title = get_font(44)
        f_item = get_font(34)
        draw.text((W // 4 + 20, 310), "الدفتر الورقي ❌", font=f_title, fill=(248, 113, 113, 255), anchor="mm", direction="rtl")
        draw.text((3 * W // 4 - 20, 310), "تطبيق ديوني ✅", font=f_title, fill=(74, 222, 128, 255), anchor="mm", direction="rtl")

        bad = ["يضيع أو يتلف بسهولة", "أخطاء في الجمع والحساب", "صعوبة البحث عن اسم", "لا يوجد نسخ احتياطي"]
        good = ["حفظ آمن وبرمز PIN", "حساب تلقائي دقيق", "بحث فوري بضغطة زر", "كشف PDF وتذكير واتساب"]

        for i, (b, g) in enumerate(zip(bad, good)):
            yy = 430 + i * 105
            draw.text((W // 4 + 20, yy), b, font=f_item, fill=(255, 230, 230, 255), anchor="mm", direction="rtl")
            draw.text((3 * W // 4 - 20, yy), g, font=f_item, fill=(230, 255, 235, 255), anchor="mm", direction="rtl")

    elif template == "feature" and shot_path:
        # قالب بطاقة ميزة: لقطة يسار + 3 نقاط يمين
        shot = Image.open(shot_path).convert("RGBA")
        shot.thumbnail((420, 680), Image.Resampling.LANCZOS)
        px, py = 80, 230
        draw.rounded_rectangle((px - 10, py - 10, px + shot.width + 10, py + shot.height + 10), radius=26, fill=(0, 0, 0, 255), outline=accent_color, width=4)
        img.paste(shot, (px, py), shot)

        f_pt = get_font(38)
        points = [
            "✅ يعمل بدون إنترنت",
            "✅ كشوفات حساب PDF",
            "✅ تذكير دفع واتساب",
            "✅ حماية برمز سري PIN",
        ]
        yy = 340
        for pt in points:
            draw.text((780, yy), pt, font=f_pt, fill=body_color, anchor="mm", direction="rtl")
            yy += 110

    else:
        # قالب Mockup الأساسي
        if shot_path:
            shot = Image.open(shot_path).convert("RGBA")
            shot.thumbnail((460, 680), Image.Resampling.LANCZOS)
            px, py = (W - shot.width) // 2, 225
            draw.rounded_rectangle((px - 12, py - 12, px + shot.width + 12, py + shot.height + 12), radius=28, fill=(0, 0, 0, 255), outline=accent_color, width=4)
            img.paste(shot, (px, py), shot)

    font_body = get_font(34)
    y = 945
    for ln in textwrap.wrap(body, width=42)[:2]:
        draw.text((W // 2, y), ln, font=font_body, fill=body_color, anchor="mm", direction="rtl")
        y += 46

    font_cta = get_font(32)
    draw.text((W // 2, 1020), "تجربة مجانية 10 أيام • رابط التحميل في أول تعليق", font=font_cta, fill=accent_color, anchor="mm", direction="rtl")

    img.convert("RGB").save(out_path, "PNG")
    return out_path


def add_first_comment(post_id):
    time.sleep(3)
    ver = get_latest_version()
    ver_text = f" (إصدار {ver})" if ver else ""
    comment_url = f"https://graph.facebook.com/{GRAPH_VERSION}/{post_id}/comments"
    comment_text = (
        f"🎁 جرّب تطبيق «ديوني»{ver_text} مجاناً لمدة 10 أيام (أندرويد - يعمل بدون نت)!\n\n"
        f"📥 رابط التنزيل المباشر:\n{DIRECT_DOWNLOAD_URL}\n\n"
        f"💬 للتواصل والتفعيل عبر واتساب:\n{WHATSAPP_URL}"
    )
    res = requests.post(comment_url, data={"message": comment_text, "access_token": FB_ACCESS_TOKEN}, timeout=30)
    print("First comment:", res.status_code)


def post_image_facebook(caption, image_path):
    url = f"https://graph.facebook.com/{GRAPH_VERSION}/{FB_PAGE_ID}/photos"
    with open(image_path, "rb") as img_file:
        r = requests.post(url, data={"caption": caption, "access_token": FB_ACCESS_TOKEN}, files={"source": img_file}, timeout=120)
    print("Facebook Image Status:", r.status_code, r.text)
    r.raise_for_status()
    data = r.json()
    target_id = data.get("post_id") or data.get("id")
    if target_id:
        add_first_comment(target_id)


if __name__ == "__main__":
    headline, body, caption = generate_post()
    print("POST:", headline, "|", body)
    image_path = make_image(headline, body)
    post_image_facebook(caption, image_path)
