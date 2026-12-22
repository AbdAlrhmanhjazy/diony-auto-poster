import asyncio
import json
import os
import random
import re
import edge_tts
from moviepy.editor import AudioFileClip, ColorClip, CompositeVideoClip, VideoFileClip, concatenate_videoclips
import requests

# الإعدادات من GitHub Secrets
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
PIXABAY_API_KEY = os.environ["PIXABAY_API_KEY"]
FB_PAGE_ID = os.environ["FB_PAGE_ID"]
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()

GRAPH_URL = "https://graph.facebook.com/v21.0"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"

# زوايا الأفكار للفيديوهات
SCRIPT_ANGLES = [
    "مشكلة ضياع دفتر الديون أو تلفه في البقالات والمحلات، وكيف يحلها تطبيق ديوني أوفلاين بدون إنترنت",
    "أصحاب نقط شحن الجوالات وبسط الدخان وتراكم الحسابات اليومية، وكيف ينظمها تطبيق ديوني بسهولة",
    "حماية حسابات المحل برمز سري PIN، ولو الجوال اتفرمت أو خرب تتواصل مع الإدارة وتسترجع كل بياناتك بسهولة",
    "ميزة كشف الحساب PDF وإرسال تذكير جاهز للزبون على واتساب بدون إحراج",
    "كيف تتابع أرباحك وديونك في المحل بدقة وسرعة من الجوال بدون نت وبدون اشتراكات شهرية معقدة",
]

SEARCH_KEYWORDS = [
    "small business shop",
    "smartphone typing",
    "money counting cash",
    "store owner working",
    "grocery store counter",
]


def generate_script():
    angle = random.choice(SCRIPT_ANGLES)
    prompt = f"""
أنت كاتب محتوى تسويقي محترف لتطبيق أندرويد اسمه «تطبيق ديوني» (يعمل 100% أوفلاين بدون إنترنت).
اكتب سكريبت فيديو قصير (مدة 25-35 ثانية) باللهجة العربية البيضاء القريبة من أصحاب المحلات والبقالات ونقط شحن الجوالات وبسط الدخان.
الزاوية المطلوبة: {angle}

معلومة مهمة: عند ذكر فرمتة الجوال أو خرابه، وضّح أن الزبون يتواصل مع الإدارة لاسترجاع كل بياناته (ولا تتكلم عن نسخ احتياطي سحابي تلقائي).

أعطني الرد بهذا الشكل فقط (JSON صحيح بدون أي كلام قبله أو بعده):
{{
  "voiceover": "نص التعليق الصوتي الجاهز للقراءة بصوت واضح ومباشر",
  "caption": "وصف قصير وجذاب لمنشور الفيسبوك مع هاشتاجات مناسبة",
  "comment": "تعليق أول يشرح للزبون كيف يحمّل التطبيق أو يتواصل لطلب النسخة"
}}
"""
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    r = requests.post(GEMINI_URL, json=payload, timeout=30)
    r.raise_for_status()
    raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
    return json.loads(raw)


async def make_voiceover(text, output_path="voice.mp3"):
    # صوت عربي رجالي واضح
    voice = "ar-SA-HamedNeural"
    communicate = edge_tts.Communicate(text, voice, rate="+5%")
    await communicate.save(output_path)


def download_stock_video(output_path="bg.mp4"):
    keyword = random.choice(SEARCH_KEYWORDS)
    url = "https://pixabay.com/api/videos/"
    params = {
        "key": PIXABAY_API_KEY,
        "q": keyword,
        "per_page": 10,
        "video_type": "film",
    }
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    hits = r.json().get("hits", [])
    if not hits:
        raise RuntimeError("لم يتم العثور على فيديو مناسب في Pixabay")

    video_info = random.choice(hits)["videos"]
    video_url = (video_info.get("medium") or video_info.get("small"))["url"]

    vr = requests.get(video_url, timeout=60)
    vr.raise_for_status()
    with open(output_path, "wb") as f:
        f.write(vr.content)
    return output_path


def build_video(bg_path="bg.mp4", audio_path="voice.mp3", out_path="final_video.mp4"):
    audio = AudioFileClip(audio_path)
    duration = audio.duration + 0.5

    clip = VideoFileClip(bg_path).without_audio()

    # قص الفيديو إلى مقاس عمودي 9:16 مناسب للريلز والفيسبوك
    target_w, target_h = 720, 1280
    clip_ratio = clip.w / clip.h
    target_ratio = target_w / target_h
    if clip_ratio > target_ratio:
        clip = clip.resize(height=target_h)
        x_center = clip.w / 2
        clip = clip.crop(x1=x_center - target_w / 2, x2=x_center + target_w / 2)
    else:
        clip = clip.resize(width=target_w)
        y_center = clip.h / 2
        clip = clip.crop(y1=y_center - target_h / 2, y2=y_center + target_h / 2)

    # تكرار الفيديو إذا كان أقصر من الصوت
    if clip.duration < duration:
        repeats = int(duration // clip.duration) + 1
        clip = concatenate_videoclips([clip] * repeats)
    clip = clip.subclip(0, duration)

    # شريط تقدم (Progress Bar) أسفل الفيديو
    bar_h = 10
    progress_bar = (
        ColorClip(size=(target_w, bar_h), color=(37, 211, 102))
        .set_duration(duration)
        .set_position(lambda t: (int(-target_w + target_w * (t / duration)), target_h - bar_h))
    )

    final = CompositeVideoClip([clip, progress_bar]).set_audio(audio)
    final.write_videofile(
        out_path,
        fps=24,
        codec="libx264",
        audio_codec="aac",
        threads=2,
        logger=None,
    )
    clip.close()
    audio.close()
    final.close()
    return out_path


def upload_to_facebook(video_path, caption, first_comment):
    url = f"{GRAPH_URL}/{FB_PAGE_ID}/videos"
    with open(video_path, "rb") as vf:
        r = requests.post(
            url,
            data={"access_token": FB_ACCESS_TOKEN, "description": caption},
            files={"source": vf},
            timeout=120,
        )
    r.raise_for_status()
    video_id = r.json().get("id")
    print(f"✅ تم نشر الفيديو بنجاح! ID: {video_id}")

    # إضافة أول تعليق تلقائياً
    if video_id and first_comment:
        cr = requests.post(
            f"{GRAPH_URL}/{video_id}/comments",
            data={"access_token": FB_ACCESS_TOKEN, "message": first_comment},
            timeout=30,
        )
        if cr.status_code == 200:
            print("✅ تم إضافة التعليق الأول تلقائياً.")
        else:
            print(f"⚠️ تعذّر إضافة التعليق: {cr.text}")


def main():
    print("1️⃣ توليد السكريبت عبر Gemini...")
    script = generate_script()

    print("2️⃣ تحويل النص إلى صوت عبر Edge-TTS...")
    asyncio.run(make_voiceover(script["voiceover"], "voice.mp3"))

    print("3️⃣ تحميل فيديو الخلفية من Pixabay...")
    download_stock_video("bg.mp4")

    print("4️⃣ تجميع الفيديو النهائي...")
    build_video("bg.mp4", "voice.mp3", "final_video.mp4")

    print("5️⃣ رفع الفيديو إلى صفحة تطبيق ديوني...")
    upload_to_facebook("final_video.mp4", script["caption"], script.get("comment", ""))


if __name__ == "__main__":
    main()
