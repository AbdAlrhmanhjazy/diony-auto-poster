import os
import random
import textwrap
import time
import requests
import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont
from google import genai

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
FB_PAGE_ID = os.environ["FB_PAGE_ID"]
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"]
IG_USER_ID = os.environ.get("IG_USER_ID", "").strip()
GITHUB_REPO = os.environ.get("GITHUB_REPOSITORY", "")
GITHUB_REF = os.environ.get("GITHUB_REF_NAME", "main")
GRAPH_VERSION = "v21.0"


def shape_ar(text):
    reshaped = arabic_reshaper.reshape(text)
    return get_display(reshaped)


def get_font(size):
    # يحاول إيجاد خط عربي مثبّت في Ubuntu على GitHub Actions
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def generate_content():
    client = genai.Client(api_key=GEMINI_API_KEY)
    topics = [
        "التطبيق يعمل بدون إنترنت 100% ومناسب في كل الأوقات",
        "إرسال كشف حساب PDF أو مصور للزبون بضغطة زر",
        "فصل كامل بين ديون الزبائن وديون التجار والموردين",
        "تذكير تلقائي عبر واتساب ورسائل SMS مباشرة من الجوال",
        "حماية بيانات المحل برمز PIN وآلة حاسبة مدمجة",
    ]
    topic = random.choice(topics)
    prompt = f"""
أنت مصمم وكاتب إعلانات لتطبيق "ديوني" لإدارة ديون المحلات والزبائن.
ركّز على ميزة: ({topic}).
أعطني النتيجة بهذا التنسيق الدقيق فقط بدون أي كلام إضافي:
HEADLINE: عنوان عريض قصير وجذاب جداً للصورة (4 إلى 6 كلمات فقط)
SUBTEXT: جملة قصيرة توضيحية للصورة (8 إلى 12 كلمة)
CAPTION: منشور تسويقي كامل للفيسبوك والإنستغرام مع إيموجي خفيفة وينتهي برابط واتساب https://wa.me/972598772126 و4 هاشتاجات.
"""
    resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt).text.strip()
    headline = "تطبيق ديوني لحسابات محلك"
    subtext = "وداعاً للدفتر الورقي.. كل ديونك منظمة بدون إنترنت"
    caption = resp

    for line in resp.splitlines():
        if line.startswith("HEADLINE:"):
            headline = line.replace("HEADLINE:", "").strip()
        elif line.startswith("SUBTEXT:"):
            subtext = line.replace("SUBTEXT:", "").strip()
        elif line.startswith("CAPTION:"):
            idx = resp.find("CAPTION:")
            caption = resp[idx + len("CAPTION:"):].strip()
            break
    return headline, subtext, caption


def create_design_image(headline, subtext, out_path="generated_post.png"):
    W, H = 1080, 1080
    img = Image.new("RGB", (W, H), (14, 77, 56))  # أخضر داكن فخم
    draw = ImageDraw.Draw(img)

    # دوائر وإطار زخرفي ذهبي/أخضر فاتح
    draw.ellipse((-180, -180, 380, 380), fill=(22, 107, 78))
    draw.ellipse((700, 720, 1280, 1280), fill=(19, 94, 68))
    draw.rounded_rectangle((60, 60, W - 60, H - 60), radius=45, outline=(218, 179, 86), width=5)

    # شارة اسم التطبيق في الأعلى
    draw.rounded_rectangle((W // 2 - 200, 120, W // 2 + 200, 200), radius=40, fill=(218, 179, 86))
    font_badge = get_font(40)
    draw.text((W // 2, 160), shape_ar("تطبيق ديوني"), font=font_badge, fill=(14, 77, 56), anchor="mm")

    # العنوان الرئيسي
    font_head = get_font(68)
    lines = textwrap.wrap(headline, width=20)
    y = 370
    for ln in lines[:3]:
        draw.text((W // 2, y), shape_ar(ln), font=font_head, fill=(255, 255, 255), anchor="mm")
        y += 95

    # خط فاصل ذهبي
    draw.line((W // 2 - 140, y + 10, W // 2 + 140, y + 10), fill=(218, 179, 86), width=5)

    # النص الفرعي
    font_sub = get_font(40)
    sub_lines = textwrap.wrap(subtext, width=32)
    y += 75
    for ln in sub_lines[:3]:
        draw.text((W // 2, y), shape_ar(ln), font=font_sub, fill=(220, 240, 230), anchor="mm")
        y += 62

    # زر الدعوة لاتخاذ إجراء في الأسفل
    draw.rounded_rectangle((170, H - 230, W - 170, H - 130), radius=50, fill=(255, 255, 255))
    font_cta = get_font(36)
    draw.text((W // 2, H - 180), shape_ar("تواصل واتساب لتفعيل نسختك الآن"), font=font_cta, fill=(14, 77, 56), anchor="mm")

    img.save(out_path, "PNG")
    return out_path


def post_facebook(caption, image_path):
    url = f"https://graph.facebook.com/{GRAPH_VERSION}/{FB_PAGE_ID}/photos"
    with open(image_path, "rb") as f:
        r = requests.post(url, data={"caption": caption, "access_token": FB_ACCESS_TOKEN}, files={"source": f}, timeout=60)
    print("Facebook Status:", r.status_code, r.text)
    r.raise_for_status()


def post_instagram(caption, image_path):
    if not IG_USER_ID:
        print("تم تخطي إنستغرام: IG_USER_ID غير مضاف.")
        return
    # لإنستغرام يلزم رابط عام للصورة؛ إذا كانت محفوظة محلياً فقط نكتفي بفيسبوك ما لم تُرفع لرابط عام
    print("ملاحظة: للنشر التلقائي للصورة المولدة على إنستغرام، سيتم تخطي IG هنا أو رفعها كـ Release/URL عام.")


if __name__ == "__main__":
    headline, subtext, caption = generate_content()
    print("HEADLINE:", headline)
    print("SUBTEXT:", subtext)
    print("CAPTION:\n", caption)
    img_path = create_design_image(headline, subtext)
    post_facebook(caption, img_path)
    post_instagram(caption, img_path)
