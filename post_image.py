import glob
import os
import random
import textwrap
import requests
from PIL import Image, ImageDraw, ImageFont
from google import genai

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
FB_PAGE_ID = os.environ["FB_PAGE_ID"]
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"]
GRAPH_VERSION = "v21.0"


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
    prompt = """
اكتب منشوراً ترويجياً قصيراً وجذاباً لتطبيق "ديوني" المخصص حصرياً لـ:
نقاط شحن الجوالات، المحلات والبقالات، وبسطات الدخان.
أعطني الرد بهذا الشكل فقط:
HEADLINE: عنوان رئيسي قصير جداً (3 إلى 5 كلمات) للصورة
BODY: جملة واحدة قصيرة تصف ميزة في التطبيق (بدون نت، كشف حساب PDF، تذكير واتساب)
CAPTION: وصف قصير للمنشور يستهدف نقاط الشحن والمحلات وبسطات الدخان مع رابط https://wa.me/972598772126 و4 هاشتاجات.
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
    # خلفية خضراء داكنة فخمة متناسقة مع هوية ديوني
    img = Image.new("RGBA", (W, H), (11, 56, 42, 255))
    draw = ImageDraw.Draw(img)

    # إطار ذهبي خارجي
    draw.rounded_rectangle(
        (30, 30, W - 30, H - 30),
        radius=40,
        outline=(218, 179, 86, 235),
        width=5,
    )

    # العنوان العلوي
    font_top = get_font(36)
    draw.text(
        (W // 2, 85),
        "تطبيق ديوني",
        font=font_top,
        fill=(218, 179, 86, 255),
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

    # إدراج لقطة شاشة حقيقية من داخل التطبيق داخل إطار جوال أنيق
    shot_path = get_random_screenshot()
    if shot_path:
        shot = Image.open(shot_path).convert("RGBA")
        max_w, max_h = 460, 680
        shot.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)

        px = (W - shot.width) // 2
        py = 225

        # إطار ذهبي حول لقطة التطبيق
        draw.rounded_rectangle(
            (px - 12, py - 12, px + shot.width + 12, py + shot.height + 12),
            radius=28,
            fill=(0, 0, 0, 255),
            outline=(218, 179, 86, 255),
            width=4,
        )
        img.paste(shot, (px, py), shot)
    else:
        font_warn = get_font(40)
        draw.text(
            (W // 2, H // 2),
            "أضف صور التطبيق في مجلد screenshots",
            font=font_warn,
            fill=(235, 235, 235, 255),
            anchor="mm",
            direction="rtl",
        )

    # النص السفلي ودعوة التواصل
    font_body = get_font(34)
    wrapped = textwrap.wrap(body, width=42)
    y = 945
    for ln in wrapped[:2]:
        draw.text(
            (W // 2, y),
            ln,
            font=font_body,
            fill=(235, 235, 235, 255),
            anchor="mm",
            direction="rtl",
        )
        y += 46

    font_cta = get_font(32)
    draw.text(
        (W // 2, 1020),
        "اطلب نسختك الآن عبر واتساب",
        font=font_cta,
        fill=(218, 179, 86, 255),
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
