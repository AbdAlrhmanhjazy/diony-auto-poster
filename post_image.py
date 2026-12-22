import glob
import os
import random
import textwrap
from datetime import datetime
import requests
from PIL import Image, ImageDraw, ImageFont
from google import genai

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
FB_PAGE_ID = os.environ["FB_PAGE_ID"]
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"]
GRAPH_VERSION = "v21.0"

DIRECT_DOWNLOAD_URL = "https://github.com/AbdAlrhmanhjazy/Daftre/releases/latest/download/Diony.apk"

TOPICS = [
    "خطر نسيان ديون الزبائن في المحلات وكيف تحفظ حقك بدقة",
    "ميزة كشف الحساب PDF بضغطة زر وأثرها في كسب ثقة الزبون",
    "تذكير الزبائن بالواتساب بأسلوب لطيف ومحترم بدون إحراج",
    "مقارنة بين دفتر الورق الذي يضيع وتطبيق ديوني بدون إنترنت",
    "حماية حسابات المحل برقم سري PIN ونسخ احتياطي آمن",
    "كيف تتابع ديون الموردين والتجار وتنظم دفعاتك اليومية",
    "توفير الوقت عند تسديد الديون وإرسال إيصال فوري للزبون",
    "أهمية العمل بدون إنترنت لأصحاب نقاط الشحن والمحلات وبسطات الدخان",
]

THEMES = [
    # (خلفية, لون الإطار والعنوان العلوي, لون النص الثانوي)
    ((11, 56, 42, 255), (218, 179, 86, 255), (235, 235, 235, 255)),   # زمردي وذهبي
    ((15, 23, 42, 255), (56, 189, 248, 255), (226, 232, 240, 255)),   # كحلي وسماوي
    ((30, 27, 75, 255), (167, 139, 250, 255), (245, 243, 255, 255)),  # بنفسجي تقني
    ((69, 10, 32, 255), (251, 113, 133, 255), (255, 241, 242, 255)),  # عنابي فخم
    ((17, 24, 39, 255), (245, 158, 11, 255), (243, 244, 246, 255)),   # أسود وذهبي
    ((12, 45, 72, 255), (45, 212, 191, 255), (240, 253, 250, 255)),   # أزرق ملكي وفيروزي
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


def generate_post():
    client = genai.Client(api_key=GEMINI_API_KEY)
    chosen_topic = random.choice(TOPICS)
    seed = datetime.now().strftime("%Y-%m-%d %H:%M")

    prompt = f"""
اكتب منشوراً ترويجياً قصيراً وجذاباً لتطبيق "ديوني" المخصص حصرياً لـ:
نقاط شحن الجوالات، المحلات والبقالات، وبسطات الدخان.
ركز في هذا المنشور تحديداً على هذا الموضوع:
«{chosen_topic}»
معرّف التنويع (لا تكرر أي صياغة سابقة): {seed}

أعطني الرد بهذا الشكل فقط:
HEADLINE: عنوان رئيسي قصير جداً (3 إلى 5 كلمات) للصورة
BODY: جملة واحدة قصيرة تصف الميزة
CAPTION: وصف قصير وجذاب للمنشور يستهدف نقاط الشحن والمحلات وبسطات الدخان، مع ذكر أنه متاح بتجربة مجانية 10 أيام، ولا تكتب روابط لأنني سأضيفها تلقائياً، وأضف 4 هاشتاجات.
"""
    txt = client.models.generate_content(
        model="gemini-3.5-flash-lite", contents=prompt
    ).text.strip()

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

    # إضافة رابط التنزيل المباشر وواتساب والتجربة المجانية تلقائياً لكل منشور
    footer = (
        f"\n\n🎁 جرّب التطبيق مجاناً لمدة 10 أيام!\n"
        f"📥 رابط التنزيل المباشر (أندرويد):\n{DIRECT_DOWNLOAD_URL}\n"
        f"💬 للتواصل والتفعيل عبر واتساب:\nhttps://wa.me/972598772126"
    )
    if DIRECT_DOWNLOAD_URL not in caption:
        caption = caption + footer

    return headline, body, caption


def get_random_screenshot():
    files = []
    for ext in ("*.png", "*.jpg", "*.jpeg"):
        files.extend(glob.glob(os.path.join("screenshots", ext)))
    if not files:
        return None
    return random.choice(files)


def make_image(headline, body, out_path="generated_post.png"):
    W, H = 1080, 1080
    bg_color, accent_color, body_color = random.choice(THEMES)

    img = Image.new("RGBA", (W, H), bg_color)
    draw = ImageDraw.Draw(img)

    # إطار خارجي بلون الثيم المختار
    draw.rounded_rectangle(
        (30, 30, W - 30, H - 30),
        radius=40,
        outline=accent_color,
        width=5,
    )

    # العنوان العلوي
    font_top = get_font(36)
    draw.text(
        (W // 2, 85),
        "تطبيق ديوني",
        font=font_top,
        fill=accent_color,
        anchor="mm",
        direction="rtl",
    )

    font_head = get_font(54)
    draw.text(
        (W // 2, 155),
        headline,
        font=font_head,
        fill=(255, 255, 255, 255),
        anchor="mm",
        direction="rtl",
    )

    # إدراج لقطة شاشة عشوائية من داخل التطبيق داخل إطار جوال أنيق
    shot_path = get_random_screenshot()
    if shot_path:
        shot = Image.open(shot_path).convert("RGBA")
        max_w, max_h = 460, 680
        shot.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)

        px = (W - shot.width) // 2
        py = 225

        # إطار حول لقطة التطبيق
        draw.rounded_rectangle(
            (px - 12, py - 12, px + shot.width + 12, py + shot.height + 12),
            radius=28,
            fill=(0, 0, 0, 255),
            outline=accent_color,
            width=4,
        )
        img.paste(shot, (px, py), shot)
    else:
        font_warn = get_font(40)
        draw.text(
            (W // 2, H // 2),
            "أضف صور التطبيق في مجلد screenshots",
            font=font_warn,
            fill=body_color,
            anchor="mm",
            direction="rtl",
        )

    # النص السفلي ودعوة التحميل المجاني
    font_body = get_font(34)
    wrapped = textwrap.wrap(body, width=42)
    y = 945
    for ln in wrapped[:2]:
        draw.text(
            (W // 2, y),
            ln,
            font=font_body,
            fill=body_color,
            anchor="mm",
            direction="rtl",
        )
        y += 46

    font_cta = get_font(32)
    draw.text(
        (W // 2, 1020),
        "حمّل التطبيق مجاناً لمدة 10 أيام • رابط التحميل في الوصف",
        font=font_cta,
        fill=accent_color,
        anchor="mm",
        direction="rtl",
    )

    img.convert("RGB").save(out_path, "PNG")
    return out_path


def post_image_facebook(caption, image_path):
    url = f"https://graph.facebook.com/{GRAPH_VERSION}/{FB_PAGE_ID}/photos"
    with open(image_path, "rb") as img_file:
        r = requests.post(
            url,
            data={"caption": caption, "access_token": FB_ACCESS_TOKEN},
            files={"source": img_file},
            timeout=120,
        )
    print("Facebook Image Status:", r.status_code, r.text)
    r.raise_for_status()


if __name__ == "__main__":
    headline, body, caption = generate_post()
    print("POST:", headline, "|", body)
    image_path = make_image(headline, body)
    post_image_facebook(caption, image_path)
