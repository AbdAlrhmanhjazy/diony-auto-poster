import asyncio
import glob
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
LINE2: الحل مع تطبيق ديوني (افتح التطبيق وسجّل كل زبون وتاجر بدون نت مع كشف حساب PDF وتذكير واتساب)
LINE3: دعوة سريعة للتواصل على واتساب لتفعيل نسختك الآن
CAPTION: وصف قصير للمنشور يستهدف نقاط الشحن والمحلات وبسطات الدخان مع رابط https://wa.me/972598772126 و4 هاشتاجات.
"""
    txt = client.models.generate_content(
        model="gemini-3.5-flash-lite", contents=prompt
    ).text.strip()
    lines = [
        "صاحب نقطة شحن أو بسطة دخان؟ الديون الصغيرة بتضيع على الدفتر!",
        "مع تطبيق ديوني بتفتح حساب كل زبون وتاجر بدون نت وبضغطة زر!",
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


def get_random_screenshot():
    files = []
    for ext in ("*.png", "*.jpg", "*.jpeg"):
        files.extend(glob.glob(os.path.join("screenshots", ext)))
    if not files:
        return None
    return random.choice(files)


def make_app_scene_image(text, shot_path, out_path="app_scene.png"):
    W, H = 1080, 1920
    img = Image.new("RGBA", (W, H), (11, 56, 42, 255))
    draw = ImageDraw.Draw(img)

    # شريط علوي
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

    # عرض لقطة شاشة حقيقية من داخل التطبيق في منتصف الشاشة
    if shot_path and os.path.exists(shot_path):
        shot = Image.open(shot_path).convert("RGBA")
        shot.thumbnail((720, 1080), Image.Resampling.LANCZOS)
        px = (W - shot.width) // 2
        py = 260
        draw.rounded_rectangle(
            (px - 14, py - 14, px + shot.width + 14, py + shot.height + 14),
            radius=32,
            fill=(0, 0, 0, 255),
            outline=(218, 179, 86, 255),
            width=5,
        )
        img.paste(shot, (px, py), shot)

    # صندوق النص بالأسفل
    draw.rounded_rectangle(
        (60, 1420, W - 60, 1760),
        radius=35,
        fill=(0, 0, 0, 185),
        outline=(218, 179, 86, 230),
        width=4,
    )
    font_main = get_font(52)
    wrapped = textwrap.wrap(text, width=24)
    y = 1590 - ((len(wrapped) - 1) * 42)
    for w in wrapped:
        draw.text(
            (W // 2, y),
            w,
            font=font_main,
            fill=(255, 255, 255, 255),
            anchor="mm",
            direction="rtl",
        )
        y += 84

    img.convert("RGB").save(out_path, "PNG")
    return out_path


def make_text_overlay(text, idx):
    W, H = 1080, 1920
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # شريط داكن شفاف خلف العنوان العلوي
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
    communicate = edge_tts.Communicate(
        text, voice="ar-JO-TaimNeural", rate="+12%"
    )
    await communicate.save(out_audio)


def build_video(lines, out_video="generated_reel.mp4"):
    queries = [
        "shop owner smartphone",
        "grocery store cashier",
        "man paying phone store",
    ]
    clips = []
    shot_path = get_random_screenshot()

    for i, line in enumerate(lines):
        audio_path = f"voice_{i}.mp3"
        asyncio.run(make_voice(line, audio_path))
        audio_clip = AudioFileClip(audio_path)
        duration = audio_clip.duration

        # المشهد الأوسط (رقم 1) يعرض واجهة التطبيق الحقيقية إذا توفرت في مجلد screenshots
        if i == 1 and shot_path:
            scene_img = make_app_scene_image(line, shot_path, f"app_scene_{i}.png")
            composed = ImageClip(scene_img).set_duration(duration).set_audio(audio_clip)
            clips.append(composed)
            continue

        raw_video = f"bg_{i}.mp4"
        download_pixabay_video(queries[i % len(queries)], raw_video)
        bg_clip = VideoFileClip(raw_video).without_audio()

        if bg_clip.duration < duration:
            bg_clip = bg_clip.loop(duration=duration)
        else:
            bg_clip = bg_clip.subclip(0, duration)

        bg_clip = bg_clip.resize(height=1920)
        if bg_clip.w > 1080:
            x_center = bg_clip.w / 2
            bg_clip = bg_clip.crop(x1=x_center - 540, x2=x_center + 540)
        else:
            bg_clip = bg_clip.resize(width=1080)

        overlay_path = make_text_overlay(line, i)
        overlay_clip = ImageClip(overlay_path).set_duration(duration)

        composed = CompositeVideoClip([bg_clip, overlay_clip], size=(1080, 1920))
        composed = composed.set_audio(audio_clip)
        clips.append(composed)

    final = concatenate_videoclips(clips, method="compose")
    final.write_videofile(out_video, fps=24, codec="libx264", audio_codec="aac")
    return out_video


def post_video_facebook(caption, video_path):
    url = f"https://graph-video.facebook.com/{GRAPH_VERSION}/{FB_PAGE_ID}/videos"
    with open(video_path, "rb") as v:
        r = requests.post(
            url,
            data={"description": caption, "access_token": FB_ACCESS_TOKEN},
            files={"source": v},
            timeout=180,
        )
    print("Facebook Video Status:", r.status_code, r.text)
    r.raise_for_status()


if __name__ == "__main__":
    lines, caption = generate_script()
    print("SCRIPT:", lines)
    video_path = build_video(lines)
    post_video_facebook(caption, video_path)
