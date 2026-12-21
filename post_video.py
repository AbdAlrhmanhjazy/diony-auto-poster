import asyncio
import os
import random
import textwrap
import requests
import edge_tts
from PIL import Image, ImageDraw, ImageFont

# إصلاح توافق مكتبة Pillow الحديثة مع MoviePy
if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.Resampling.LANCZOS

from moviepy.editor import (
    VideoFileClip,
    ImageClip,
    AudioFileClip,
    CompositeVideoClip,
    concatenate_videoclips,
)
from google import genai

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
FB_PAGE_ID = os.environ["FB_PAGE_ID"]
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"]
PIXABAY_API_KEY = os.environ["PIXABAY_API_KEY"]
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


def generate_script():
    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = """
اكتب سيناريو قصير جداً وحماسي باللهجة العربية القريبة للناس (3 جمل مترابطة وسلسة في النطق، مدته 12 ثانية) لفيديو ريلز لتطبيق "ديوني" المخصص حصرياً لـ:
نقاط شحن الجوالات، البقالات والمحلات التجارية، وبسطات الدخان.
لا تضع نقاطاً كثيرة أو فواصل طويلة تقطع الكلام.
أعطني الرد بهذا الشكل فقط:
LINE1: جملة خطافة سريعة تخاطب صاحب نقطة شحن أو محل أو بسطة دخان عن ضياع الديون اليومية في الدفتر الورقي
LINE2: الحل مع تطبيق ديوني (كل حساباتك بدون نت مع كشف حساب PDF وتذكير واتساب بضغطة زر)
LINE3: دعوة سريعة للتواصل على واتساب لتفعيل نسختك الآن
CAPTION: وصف قصير للمنشور يستهدف نقاط الشحن والمحلات وبسطات الدخان مع رابط https://wa.me/972598772126 و4 هاشتاجات.
"""
    txt = client.models.generate_content(
        model="gemini-3.5-flash-lite", contents=prompt
    ).text.strip()
    lines = [
        "صاحب نقطة شحن أو بسطة دخان؟ الديون الصغيرة بتضيع على الدفتر!",
        "مع تطبيق ديوني كل حسابات زبائنك محفوظة بدون نت وبضغطة زر!",
        "تواصل معنا على واتساب الآن لتفعيل نسختك!",
    ]
    caption = txt
    for ln in txt.splitlines():
        if ln.startswith("LINE1:"):
            lines[0] = ln.replace("LINE1:", "").strip()
        elif ln.startswith("LINE2:"):
            lines[1] = ln.replace("LINE2:", "").strip()
        elif ln.startswith("LINE3:"):
            lines[2] = ln.replace("LINE3:", "").strip()
        elif ln.startswith("CAPTION:"):
            caption = txt[txt.find("CAPTION:") + len("CAPTION:") :].strip()
            break
    return lines, caption


def download_pixabay_video(query, out_path):
    url = "https://pixabay.com/api/videos/"
    params = {
        "key": PIXABAY_API_KEY,
        "q": query,
        "video_type": "film",
        "per_page": 5,
    }
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    hits = r.json().get("hits", [])
    if not hits:
        raise ValueError(f"No Pixabay video found for query: {query}")
    video = random.choice(hits)
    videos = video.get("videos", {})
    video_info = videos.get("large") or videos.get("medium") or videos.get("small")
    video_url = video_info["url"]
    with requests.get(video_url, stream=True, timeout=60) as vr:
        vr.raise_for_status()
        with open(out_path, "wb") as f:
            for chunk in vr.iter_content(chunk_size=8192):
                f.write(chunk)
    return out_path


def make_text_overlay(text, idx):
    W, H = 1080, 1920
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # شريط داكن شفاف خلف العنوان العلوي لضمان وضوحه فوق أي فيديو
    draw.rounded_rectangle(
        (W // 2 - 210, 115, W // 2 + 210, 205),
        radius=30,
        fill=(0, 0, 0, 175),
        outline=(218, 179, 86, 230),
        width=3,
    )
    font_top = get_font(44)
    draw.text(
        (W // 2, 160),
        "تطبيق ديوني",
        font=font_top,
        fill=(218, 179, 86, 255),
        anchor="mm",
        direction="rtl",
    )

    # الصندوق الأوسط للنص الرئيسي
    draw.rounded_rectangle(
        (60, H // 2 - 220, W - 60, H // 2 + 220),
        radius=40,
        fill=(0, 0, 0, 175),
        outline=(218, 179, 86, 230),
        width=4,
    )

    font_main = get_font(58)
    wrapped = textwrap.wrap(text, width=22)
    y = H // 2 - ((len(wrapped) - 1) * 48)
    for w in wrapped:
        draw.text(
            (W // 2, y),
            w,
            font=font_main,
            fill=(255, 255, 255, 255),
            anchor="mm",
            direction="rtl",
        )
        y += 96

    path = f"overlay_{idx}.png"
    img.save(path, "PNG")
    return path


async def make_voice(text, out_audio):
    # تسريع طفيف (+12%) ليكون الإيقاع طبيعي وسلس بدون تقطيع أو ملل
    communicate = edge_tts.Communicate(
        text, voice="ar-JO-TaimNeural", rate="+12%"
    )
    await communicate.save(out_audio)


def build_video(lines, out_video="generated_reel.mp4"):
    queries = [
        "smartphone charging cable",
        "cashier counting money",
        "grocery store counter",
    ]
    clips = []
    for i
