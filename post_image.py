import os
import random
import textwrap
from io import BytesIO
import requests
from PIL import Image, ImageDraw, ImageFont
from google import genai

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
FB_PAGE_ID = os.environ["FB_PAGE_ID"]
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"]
PIXABAY_API_KEY = os.environ.get("PIXABAY_API_KEY")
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
اكتب منشوراً ترويجياً قصيراً وجذاباً لتطبيق "ديوني" لإدارة ديون المحلات والزبائن بدون إنترنت.
أعطني الرد بهذا الشكل فقط:
HEADLINE: عنوان رئيسي قصير جداً (3 إلى 5 كلمات) للصورة
BODY: جملة واحدة قصيرة عن ميزة في التطبيق (بدون نت، كشف حساب PDF، تذكير واتساب)
CAPTION: وصف قصير للمنشور على فيسبوك مع رابط https://wa.me/972598772126 و4 هاشتاجات.
"""
    txt = client.models.generate_content(
        model="gemini-3.5-flash-lite", contents=prompt
    ).text.strip()

    headline = "رتّب ديون محلك بسهولة"
    body = "تطبيق ديوني يعمل 100% بدون إنترنت مع كشوفات حساب PDF وتذكير واتساب."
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


def fetch_pixabay_image(W, H):
    if not PIXABAY_API_KEY:
        return None
    queries = [
        "small shop owner",
        "grocery store counter",
        "business smartphone accounting",
        "retail store cashier",
    ]
    url = "https://pixabay.com/api/"
    params = {
        "key": PIXABAY_API_KEY,
        "q": random.choice(queries),
        "image_type": "photo",
        "per_page": 5,
    }
    try:
        r = requests.get(url, params=params, timeout=30)
        r.raise_for_status()
        hits = r.json().get("hits", [])
        if not hits:
            return None
        img_url = random.choice(hits)["largeImageURL"]
        img_resp = requests.get(img_url, timeout=30)
        img_resp.raise_for_status()
        bg = Image.open(BytesIO(img_resp.content)).convert("RGB")

        # قص الصورة لتناسب المقاس المربع مع الحفاظ على التناسب
        bg_ratio = bg.width / bg.height
        target_ratio = W / H
        if bg_ratio > target_ratio:
            new_w = int(bg.height * target_ratio)
            left = (bg.width - new_w) // 2
            bg = bg.crop((left, 0, left + new_w, bg.height))
        else:
            new_h = int(bg.width / target_ratio)
            top = (bg.height - new_h) // 2
            bg = bg.crop((0, top, bg.width, top + new_h))
        return bg.resize((W, H), Image.Resampling.LANCZOS)
    except Exception as e:
        print("Pixabay image fallback:", e)
        return None


def make_image(headline, body, out_path="generated_post.png"):
    W, H = 1080, 1080
    bg = fetch_pixabay_image(W, H)

    if bg is None:
        base = Image.new("RGBA", (W, H), (14, 77, 56, 255))
    else:
        base = bg.convert("RGBA")

    # طبقة داكنة شفافة لوضوح النص العربي
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 145))
    img = Image.alpha_composite(base, overlay)
    draw = ImageDraw.Draw(img)

    # إطار ذهبي أنيق
    draw.rounded_rectangle(
        (45, 45, W - 45, H - 45),
        radius=45,
        outline=(218, 179, 86, 235),
        width=6,
    )

    # اسم التطبيق في الأعلى
    font_top = get_font(46)
    draw.text(
        (W // 2, 140),
        "تطبيق ديوني",
        font=font_top,
        fill=(218, 179, 86, 255),
        anchor="mm",
        direction="rtl",
    )

    # العنوان الرئيسي
    font_head = get_font(68)
    head_lines = textwrap.wrap(headline, width=20)
    y = H // 2 - 120
    for ln in head_lines:
        draw.text(
            (W // 2, y),
            ln,
            font=font_head,
            fill=(255, 255, 255, 255),
            anchor="mm",
            direction="rtl",
        )
        y += 95

    # النص الفرعي
    font_body = get_font(44)
    body_lines = textwrap.wrap(body, width=30)
    y += 40
    for ln in body_lines:
        draw.text(
            (W // 2, y),
            ln,
            font=font_body,
            fill=(235, 235, 235, 255),
            anchor="mm",
            direction="rtl",
        )
        y += 68

    # دعوة للتواصل في الأسفل
    font_cta = get_font(38)
    draw.text(
        (W // 2, H - 125),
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
