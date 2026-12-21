import asyncio
import os
import textwrap
import requests
import edge_tts
import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips
from google import genai

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
FB_PAGE_ID = os.environ["FB_PAGE_ID"]
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"]
GRAPH_VERSION = "v21.0"


def shape_ar(text):
    return get_display(arabic_reshaper.reshape(text))


def get_font(size):
    for p in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def generate_script():
    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = """
اكتب سيناريو قصير جداً (3 جمل فقط، مدته 12 ثانية) لفيديو ريلز لتطبيق "ديوني" لإدارة ديون المحلات بدون إنترنت.
أعطني الرد بهذا الشكل فقط:
LINE1: جملة خطافة عن مشكلة نسيان الديون أو ضياع الدفتر الورقي
LINE2: الحل مع تطبيق ديوني (بدون نت، كشف حساب PDF، تذكير واتساب)
LINE3: دعوة سريعة للتواصل على واتساب لتفعيل النسخة
CAPTION: وصف قصير للمنشور مع رابط https://wa.me/972598772126 و4 هاشتاجات.
"""
    txt = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt).text.strip()
    lines = ["لسا بتسجل ديون محلك على دفتر ورق؟", "مع تطبيق ديوني كل حساباتك محفوظة بدون إنترنت وبضغطة زر!", "تواصل معنا على واتساب الآن لتفعيل نسختك!"]
    caption = txt
    for ln in txt.splitlines():
        if ln.startswith("LINE1:"):
            lines[0] = ln.replace("LINE1:", "").strip()
        elif ln.startswith("LINE2:"):
            lines[1] = ln.replace("LINE2:", "").strip()
        elif ln.startswith("LINE3:"):
            lines[2] = ln.replace("LINE3:", "").strip()
        elif ln.startswith("CAPTION:"):
            caption = txt[txt.find("CAPTION:") + len("CAPTION:"):].strip()
            break
    return lines, caption


def make_slide(text, idx):
    W, H = 1080, 1920
    colors = [(14, 77, 56), (18, 56, 82), (24, 62, 48)]
    img = Image.new("RGB", (W, H), colors[idx % len(colors)])
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((70, 120, W - 70, H - 120), radius=60, outline=(218, 179, 86), width=6)

    font_top = get_font(48)
    draw.text((W // 2, 240), shape_ar("تطبيق ديوني"), font=font_top, fill=(218, 179, 86), anchor="mm")

    font_main = get_font(66)
    wrapped = textwrap.wrap(text, width=18)
    y = H // 2 - (len(wrapped) * 45)
    for w in wrapped:
        draw.text((W // 2, y), shape_ar(w), font=font_main, fill=(255, 255, 255), anchor="mm")
        y += 105

    path = f"slide_{idx}.png"
    img.save(path, "PNG")
    return path


async def make_voice(text, out_audio):
    communicate = edge_tts.Communicate(text, voice="ar-JO-TaimNeural")
    await communicate.save(out_audio)


def build_video(lines, out_video="generated_reel.mp4"):
    clips = []
    for i, line in enumerate(lines):
        slide = make_slide(line, i)
        audio_path = f"voice_{i}.mp3"
        asyncio.run(make_voice(line, audio_path))
        audio_clip = AudioFileClip(audio_path)
        img_clip = ImageClip(slide).set_duration(audio_clip.duration + 0.4).set_audio(audio_clip)
        clips.append(img_clip)
    final = concatenate_videoclips(clips, method="compose")
    final.write_videofile(out_video, fps=24, codec="libx264", audio_codec="aac")
    return out_video


def post_video_facebook(caption, video_path):
    url = f"https://graph-video.facebook.com/{GRAPH_VERSION}/{FB_PAGE_ID}/videos"
    with open(video_path, "rb") as v:
        r = requests.post(url, data={"description": caption, "access_token": FB_ACCESS_TOKEN}, files={"source": v}, timeout=180)
    print("Facebook Video Status:", r.status_code, r.text)
    r.raise_for_status()


if __name__ == "__main__":
    lines, caption = generate_script()
    print("SCRIPT:", lines)
    video_path = build_video(lines)
    post_video_facebook(caption, video_path)
