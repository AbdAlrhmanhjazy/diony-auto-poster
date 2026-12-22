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

DIRECT_DOWNLOAD_URL = "https://github.com/AbdAlrhmanhjazy/Daftre/releases/latest/download/Diony.apk"

# صوت عربي طبيعي واحد ثابت (تقدر تغيّره إلى ar-EG-ShakirNeural إذا تفضل المصري)
MAIN_VOICE = "ar-JO-TaimNeural"

# ألوان خلفيات أنيقة تتغير في كل فيديو لمشهد التطبيق
THEME_COLORS = [
    (11, 56, 42, 255),   # أخضر داكن
    (18, 38, 58, 255),   # أزرق ليلي
    (36, 36, 42, 255),   # رمادي فحمي
    (45, 28, 48, 255),   # بنفسجي داكن
]

# كلمات بحث مركزة حصرياً على داخل المحلات والكاشير والجوالات والحسابات
VIDEO_QUERIES = [
    "cashier register",
    "supermarket shelves",
    "grocery store indoor",
    "counting money desk",
    "smartphone app screen",
    "shopkeeper tablet",
    "retail checkout counter",
    "calculator accounting",
    "small business office",
    "credit card payment terminal",
    "wallet cash desk",
    "notebook pen accounting",
]

# كلمات محظورة لمنع أي فيديو فيه حيوانات أو كلاب أو طبيعة أو شوارع
BANNED_TAGS = {
    "dog", "dogs", "cat", "cats", "animal", "animals", "pet", "pets",
    "puppy", "kitten", "bird", "birds", "horse", "wildlife", "forest",
    "street", "road", "highway", "traffic", "car", "cars", "park",
    "beach", "ocean", "mountain", "nature", "tree", "trees", "flower",
}

# مواضيع مختلفة يتحدث عنها Gemini في كل فيديو
SCRIPT_ANGLES = [
    "مشكلة نسيان الديون الصغيرة اليومية في نقاط شحن الجوالات وبسطات الدخان",
    "ضياع أو تلف الدفتر الورقي وكيف تطبيق ديوني بيحفظ كل الحسابات بدون إنترنت",
    "إرسال كشف حساب PDF رسمي وتذكير واتساب للزبائن بضغطة زر",
    "تنظيم حسابات الزبائن والموردين (التجار) في مكان واحد بسرعة وقت الضغط",
    "الفرق بين الشغل الفوضوي على الورق والشغل المرتب مع تطبيق ديوني",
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


def generate_script():
    client = genai.Client(api_key=GEMINI_API_KEY)
    angle = random.choice(SCRIPT_ANGLES)
    prompt = f"""
اكتب سيناريو قصير جداً وحماسي (3 جمل مترابطة، مدته 12 ثانية) لفيديو ريلز لتطبيق "ديوني" المخصص حصرياً لـ:
نقاط شحن الجوالات، البقالات والمحلات التجارية، وبسطات الدخان.
ركز في هذا الفيديو تحديداً على الزاوية التالية: {angle}

مهم جداً للنطق الصوتي السليم:
- اكتب كل جملة بنسختين:
  1) LINE1 / LINE2 / LINE3: نص واضح بدون تشكيل ليُعرض ككتابة على الفيديو.
  2) VOICE1 / VOICE2 / VOICE3: نفس الجملة بالضبط لكن بلغة عربية سليمة ومُشكَّلة بالكامل بالحركات (الفتحة، الضمة، الكسرة، السكون، الشدة، التنوين) لكي يقرأها قارئ النصوص الصوتي بنطق صحيح بدون أي خطأ، خصوصاً كلمة "دُيُونِي" و"مَحَلِّكَ" و"بَسْطَتِكَ".

أعطني الرد بهذا الشكل فقط:
LINE1: جملة خطافة قصيرة تُعرض على الشاشة
VOICE1: نفس الجملة مُشكَّلة بالكامل بالحركات للنطق الصحيح
LINE2: الحل مع تطبيق ديوني (بدون نت، كشف حساب PDF، تذكير واتساب)
VOICE2: نفس الجملة مُشكَّلة بالكامل بالحركات للنطق الصحيح (اكتب PDF بالعربية: بي دي إف)
LINE3: دعوة سريعة لتحميل التطبيق مجاناً لمدة 10 أيام من الرابط في الوصف
VOICE3: نفس الجملة مُشكَّلة بالكامل بالحركات للنطق الصحيح
CAPTION: وصف قصير وجذاب للمنشور يستهدف نقاط الشحن والمحلات وبسطات الدخان، مع ذكر التجربة المجانية 10 أيام، وبدون روابط لأنني سأضيفها تلقائياً، وأضف 4 هاشتاجات.
"""
    txt = client.models.generate_content(
        model="gemini-3.5-flash-lite", contents=prompt
    ).text.strip()

    lines = [
        "هل تضيع ديونك الصغيرة في المحل؟",
        "مع تطبيق ديوني احفظ كل الحسابات بدون إنترنت وبضغطة زر!",
        "حمّل التطبيق مجاناً لمدة 10 أيام من الرابط في الوصف!",
    ]
    voice_lines = [
        "هَلْ تَضِيعُ دُيُونُكَ الصَّغِيرَةُ فِي المَحَلِّ؟",
        "مَعَ تَطْبِيقِ دُيُونِي، احْفَظْ كُلَّ الحِسَابَاتِ بِدُونِ إِنْتَرْنِت وَبِضَغْطَةِ زِرٍّ!",
        "حَمِّلِ التَّطْبِيقَ مَجَّاناً لِمُدَّةِ عَشَرَةِ أَيَّامٍ مِنَ الرَّابِطِ فِي الوَصْفِ!",
    ]
    caption = txt

    for ln in txt.splitlines():
        if ln.startswith("LINE1:"):
            lines[0] = ln.replace("LINE1:", "").strip()
        elif ln.startswith("LINE2:"):
            lines[1] = ln.replace("LINE2:", "").strip()
        elif ln.startswith("LINE3:"):
            lines[2] = ln.replace("LINE3:", "").strip()
        elif ln.startswith("VOICE1:"):
            voice_lines[0] = ln.replace("VOICE1:", "").strip()
        elif ln.startswith("VOICE2:"):
            voice_lines[1] = ln.replace("VOICE2:", "").strip()
        elif ln.startswith("VOICE3:"):
            voice_lines[2] = ln.replace("VOICE3:", "").strip()
        elif ln.startswith("CAPTION:"):
            caption = txt[txt.find("CAPTION:") + len("CAPTION:") :].strip()
            break

    footer = (
        f"\n\n🎁 جرّب التطبيق مجاناً لمدة 10 أيام!\n"
        f"📥 رابط التنزيل المباشر (أندرويد):\n{DIRECT_DOWNLOAD_URL}\n"
        f"💬 للتواصل والتفعيل عبر واتساب:\nhttps://wa.me/972598772126"
    )
    if DIRECT_DOWNLOAD_URL not in caption:
        caption = caption + footer

    return lines, voice_lines, caption


def download_pixabay_video(query, out_path, used_ids):
    url = "https://pixabay.com/api/videos/"
    params = {
        "key": PIXABAY_API_KEY,
        "q": query,
        "video_type": "film",
        "category": "business",  # فلترة رسمية لفيديوهات الأعمال والمحلات فقط
        "per_page": 30,
    }
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    all_hits = r.json().get("hits", [])

    # تصفية صارمة: استبعاد المستخدم مسبقاً + استبعاد أي فيديو فيه كلمات محظورة
    hits = []
    for h in all_hits:
        if h.get("id") in used_ids:
            continue
        tags_str = (h.get("tags") or "").lower()
        tags_set = {t.strip() for t in tags_str.split(",")}
        if tags_set & BANNED_TAGS:
            continue
        hits.append(h)

    if not hits:
        # محاولة احتياطية بكلمة مضمونة من داخل مكتب/محل
        fallback_params = {
            "key": PIXABAY_API_KEY,
            "q": "counting money",
            "video_type": "film",
            "category": "business",
            "per_page": 20,
        }
        fr = requests.get(url, params=fallback_params, timeout=30)
        fr.raise_for_status()
        hits = [
            h for h in fr.json().get("hits", [])
            if h.get("id") not in used_ids
            and not ({t.strip() for t in (h.get("tags") or "").lower().split(",")} & BANNED_TAGS)
        ]

    if not hits:
        raise ValueError(f"No clean store video found for query: {query}")

    video = random.choice(hits)
    used_ids.add(video.get("id"))
    print(f"Selected video ID={video.get('id')} | tags={video.get('tags')}")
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


def make_app_scene_image(text, shot_path, bg_color, out_path="app_scene.png"):
    W, H = 1080, 1920
    img = Image.new("RGBA", (W, H), bg_color)
    draw = ImageDraw.Draw(img)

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


async def make_voice(text, out_audio, voice_name=MAIN_VOICE):
    clean_text = (
        text.replace("...", " ")
        .replace("!", "، ")
        .replace("؟", "؟ ")
        .replace(".", " ")
        .strip()
    )
    communicate = edge_tts.Communicate(
        clean_text, voice=voice_name, rate="+0%", pitch="+0Hz"
    )
    await communicate.save(out_audio)


def build_video(lines, voice_lines, out_video="generated_reel.mp4"):
    bg_color = random.choice(THEME_COLORS)
    chosen_queries = random.sample(VIDEO_QUERIES, k=len(lines))
    used_ids = set()
    print(f"Using natural voice: {MAIN_VOICE} | queries: {chosen_queries}")

    # 1. توليد الصوت كاملاً دفعة واحدة من النص المُشكَّل بالحركات
    full_script = "، ".join(v.strip() for v in voice_lines)
    full_audio_path = "full_voice.mp3"
    asyncio.run(make_voice(full_script, full_audio_path, MAIN_VOICE))
    full_audio = AudioFileClip(full_audio_path)
    total_duration = full_audio.duration

    # 2. توزيع مدة الصوت المتصل على المشاهد بالتناسب مع طول كل جملة
    lengths = [max(len(ln), 1) for ln in lines]
    total_len = sum(lengths)
    durations = [total_duration * (l / total_len) for l in lengths]

    clips = []
    shot_path = get_random_screenshot()

    for i, (line, duration) in enumerate(zip(lines, durations)):
        if i == 1 and shot_path:
            scene_img = make_app_scene_image(
                line, shot_path, bg_color, f"app_scene_{i}.png"
            )
            composed = ImageClip(scene_img).set_duration(duration)
            clips.append(composed)
            continue

        raw_video = f"bg_{i}.mp4"
        download_pixabay_video(chosen_queries[i], raw_video, used_ids)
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
        clips.append(composed)

    # 3. دمج المشاهد أولاً ثم تركيب الصوت المتصل فوقها بالكامل
    final = concatenate_videoclips(clips, method="compose").set_audio(full_audio)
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
    lines, voice_lines, caption = generate_script()
    print("SCRIPT:", lines)
    print("VOICE:", voice_lines)
    video_path = build_video(lines, voice_lines)
    post_video_facebook(caption, video_path)
