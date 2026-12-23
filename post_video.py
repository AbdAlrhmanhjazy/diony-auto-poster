import asyncio
import json
import os
import random
import re
import time
import traceback
import PIL.Image

if not hasattr(PIL.Image, "ANTIALIAS"):
    PIL.Image.ANTIALIAS = PIL.Image.LANCZOS

import edge_tts
from moviepy.editor import (
    AudioFileClip,
    ColorClip,
    CompositeVideoClip,
    VideoFileClip,
    concatenate_videoclips,
)
import requests

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
PIXABAY_API_KEY = os.environ["PIXABAY_API_KEY"].strip()
FB_PAGE_ID = os.environ["FB_PAGE_ID"].strip()
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

GRAPH_URL = "https://graph.facebook.com/v21.0"

WEBSITE_URL = "https://abdalrhmanhjazy.github.io/Daftre/"
DOWNLOAD_URL = "https://github.com/AbdAlrhmanhjazy/Daftre/releases/latest/download/Diony.apk"
WHATSAPP_URL = "https://wa.me/972598772126"

FIRST_COMMENT_TEXT = (
    "🌐 صفحة تطبيق ديوني (الشرح بالفيديو + الصور + كل الميزات):\n"
    f"{WEBSITE_URL}\n\n"
    "📥 رابط تحميل تطبيق ديوني مباشرة:\n"
    f"{DOWNLOAD_URL}\n\n"
    "💬 للتواصل مع الإدارة أو الاستفسار (واسترجاع البيانات عند فرمتة الجوال) على واتساب:\n"
    f"{WHATSAPP_URL}"
)

SCRIPT_ANGLES = [
    "سلسلة احسبها معي: صاحب نقطة شحن جوالات بيبيع بـ 500 في اليوم، كيف يكتشف وين راحوا 50 شيكل نقصوا من الدرج باستخدام تطبيق ديوني",
    "سلسلة احسبها معي: بقالة بتسجل 20 دين يومياً على الورق ونسي زبونين بدون كتابة، شوف كم بتخسر آخر الشهر بدون تطبيق ديوني",
    "مشكلة ضياع دفتر الديون أو تلفه في البقالات والمحلات، وكيف يحلها تطبيق ديوني أوفلاين بدون إنترنت",
    "أصحاب نقط شحن الجوالات وبسط الدخان وتراكم الحسابات اليومية، وكيف ينظمها تطبيق ديوني بسهولة",
    "حماية حسابات المحل برمز سري PIN، ولو الجوال اتفرمت أو خرب تتواصل مع الإدارة وتسترجع كل بياناتك بسهولة",
    "ميزة كشف الحساب PDF وإرسال تذكير جاهز للزبون على واتساب بدون إحراج",
    "الخصوصية والأمان في تطبيق ديوني: بيانات الزباين محفوظة على جوالك نفسه وخفيف على الجوالات الضعيفة",
]

SEARCH_KEYWORDS = [
    "small business shop",
    "smartphone typing",
    "money counting cash",
    "store owner working",
    "grocery store counter",
    "mobile phone screen",
]

VOICES = [
    "ar-SA-HamedNeural",
    "ar-EG-ShakirNeural",
    "ar-JO-TaimNeural",
    "ar-AE-HamdanNeural",
    "ar-KW-FahedNeural",
    "ar-SA-ZariyahNeural",
    "ar-EG-SalmaNeural",
]

HASHTAGS_POOL = [
    "#تطبيق_ديوني #احسبها_معي #ديون #محلات #بقالة",
    "#تطبيق_ديوني #نقطة_شحن #حسابات #تجارة #أندرويد",
    "#تطبيق_ديوني #بسطة_دخان #إدارة_محلات #دفتر_ديون",
]


def send_telegram(text):
    if not TG_TOKEN or not TG_CHAT_ID:
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
            data={"chat_id": TG_CHAT_ID, "text": text},
            timeout=15,
        )
    except Exception:
        pass


def get_available_models():
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={GEMINI_API_KEY}"
    r = requests.get(url, timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"فشل جلب قائمة الموديلات ({r.status_code}): {r.text}")
    models = []
    for m in r.json().get("models", []):
        if "generateContent" in m.get("supportedGenerationMethods", []):
            name = m["name"].replace("models/", "")
            models.append(name)
    return models


def call_gemini(prompt):
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    available = get_available_models()
    if not available:
        raise RuntimeError("المفتاح الحالي لا يحتوي على أي موديل يدعم generateContent.")

    last_err = None
    for model in available:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        try:
            r = requests.post(url, json=payload, timeout=60)
            if r.status_code == 200:
                raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
                if match:
                    return json.loads(match.group(0))
                last_err = f"{model} -> الرد لا يحتوي على JSON صحيح"
            else:
                last_err = f"{model} -> {r.status_code}: {r.text}"
        except Exception as e:
            last_err = f"{model} -> خطأ في الاتصال أو المهلة: {e}"
    raise RuntimeError(f"لم يعمل أي موديل. آخر خطأ: {last_err}")


def generate_script():
    angle = random.choice(SCRIPT_ANGLES)
    tags = random.choice(HASHTAGS_POOL)
    prompt = f"""
أنت كاتب محتوى تسويقي محترف لتطبيق أندرويد اسمه «تطبيق ديوني» (يعمل أوفلاين بدون إنترنت، خفيف على الجوالات).
اكتب سكريبت فيديو قصير (25-35 ثانية) باللهجة العربية البيضاء القريبة من أصحاب المحلات والبقالات ونقط شحن الجوالات وبسط الدخان.
الزاوية المطلوبة: {angle}

تعليمات مهمة:
- ابدأ بأول جملة كـ Hook صادم أو سؤال يجذب الانتباه خلال أول 3 ثواني.
- عند ذكر فرمتة الجوال أو خرابه، وضّح أن الزبون يتواصل مع الإدارة لاسترجاع كل بياناته (ولا تتكلم عن نسخ احتياطي سحابي تلقائي).
- اختم بدعوة واضحة لتحميل التطبيق والتواصل عبر الرابط الموجود في أول تعليق.
- أضف في نهاية الـ caption هذه الهاشتاجات: {tags}

أعطني الرد بصيغة JSON صحيح فقط بدون أي كلام قبله أو بعده:
{{
  "voiceover": "نص التعليق الصوتي الجاهز للقراءة بصوت واضح ومباشر",
  "caption": "وصف قصير وجذاب لمنشور الفيسبوك مع الهاشتاجات"
}}
"""
    return call_gemini(prompt)


async def make_voiceover(text, output_path="voice.mp3"):
    voices = VOICES.copy()
    random.shuffle(voices)
    last_err = None

    for voice in voices:
        try:
            communicate = edge_tts.Communicate(text, voice, rate="+5%")
            await communicate.save(output_path)
            if os.path.exists(output_path) and os.path.getsize(output_path) > 1000:
                return
        except Exception as e:
            last_err = f"{voice} -> {e}"
            await asyncio.sleep(2)

    raise RuntimeError(f"فشل توليد الصوت بكل الأصوات المتاحة. آخر خطأ: {last_err}")


def download_stock_clips(count=3):
    paths = []
    used_urls = set()
    keywords = random.sample(SEARCH_KEYWORDS, k=min(count, len(SEARCH_KEYWORDS)))
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }

    for idx, kw in enumerate(keywords):
        url = "https://pixabay.com/api/videos/"
        params = {
            "key": PIXABAY_API_KEY,
            "q": kw,
            "per_page": 10,
            "video_type": "film",
        }
        try:
            r = requests.get(url, params=params, headers=headers, timeout=30)
            if r.status_code == 429:
                time.sleep(5)
                continue
            r.raise_for_status()
            hits = r.json().get("hits", [])
        except Exception:
            continue

        if not hits:
            continue

        random.shuffle(hits)
        for hit in hits:
            v_info = hit["videos"]
            v_url = (v_info.get("medium") or v_info.get("small"))["url"]
            if v_url in used_urls:
                continue
            used_urls.add(v_url)
            path = f"bg_{idx}.mp4"
            try:
                vr = requests.get(v_url, headers=headers, timeout=60)
                if vr.status_code == 429:
                    time.sleep(4)
                    continue
                vr.raise_for_status()
                with open(path, "wb") as f:
                    f.write(vr.content)
                paths.append(path)
                time.sleep(2)
                break
            except Exception:
                continue

    if not paths:
        raise RuntimeError("لم يتم العثور على فيديوهات مناسبة أو تم تقييد التحميل مؤقتاً من Pixabay")
    return paths


def fit_vertical(clip, target_w=720, target_h=1280):
    clip_ratio = clip.w / clip.h
    target_ratio = target_w / target_h
    if clip_ratio > target_ratio:
        clip = clip.resize(height=target_h)
        xc = clip.w / 2
        clip = clip.crop(x1=xc - target_w / 2, x2=xc + target_w / 2)
    else:
        clip = clip.resize(width=target_w)
        yc = clip.h / 2
        clip = clip.crop(y1=yc - target_h / 2, y2=yc + target_h / 2)
    return clip


def build_video(bg_paths, audio_path="voice.mp3", out_path="final_video.mp4"):
    target_w, target_h = 720, 1280
    audio = AudioFileClip(audio_path)
    duration = audio.duration + 0.5

    clips = []
    for p in bg_paths:
        c = VideoFileClip(p).without_audio()
        c = fit_vertical(c, target_w, target_h)
        seg_len = min(c.duration, max(6, duration / len(bg_paths)))
        clips.append(c.subclip(0, seg_len))

    base = concatenate_videoclips(clips, method="compose")
    if base.duration < duration:
        repeats = int(duration // base.duration) + 1
        base = concatenate_videoclips([base] * repeats, method="compose")
    base = base.subclip(0, duration)

    overlay = ColorClip(size=(target_w, target_h), color=(10, 15, 25)).set_opacity(0.22).set_duration(duration)

    bar_h = 10
    progress_bar = (
        ColorClip(size=(target_w, bar_h), color=(37, 211, 102))
        .set_duration(duration)
        .set_position(lambda t: (int(-target_w + target_w * (t / duration)), target_h - bar_h))
    )

    final = CompositeVideoClip([base, overlay, progress_bar]).set_audio(audio)
    final.write_videofile(
        out_path,
        fps=24,
        codec="libx264",
        audio_codec="aac",
        threads=2,
        logger=None,
    )
    for c in clips:
        c.close()
    base.close()
    audio.close()
    final.close()
    return out_path


def upload_to_facebook(video_path, caption):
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

    comment_status = "لم تتم المحاولة"
    if video_id:
        time.sleep(10)
        try:
            cr = requests.post(
                f"{GRAPH_URL}/{video_id}/comments",
                data={"access_token": FB_ACCESS_TOKEN, "message": FIRST_COMMENT_TEXT},
                timeout=30,
            )
            if cr.status_code == 200:
                comment_status = "✅ تم إضافة التعليق الأول بنجاح"
            else:
                comment_status = f"❌ فشل التعليق ({cr.status_code}): {cr.text}"
        except Exception as e:
            comment_status = f"❌ خطأ أثناء إضافة التعليق: {e}"

    return video_id, comment_status


def main():
    try:
        script = generate_script()
        asyncio.run(make_voiceover(script["voiceover"], "voice.mp3"))
        bg_paths = download_stock_clips(count=3)
        build_video(bg_paths, "voice.mp3", "final_video.mp4")
        video_id, comment_status = upload_to_facebook("final_video.mp4", script["caption"])
        send_telegram(
            f"✅ تم نشر فيديو جديد على صفحة «تطبيق ديوني»\n"
            f"🆔 ID: {video_id}\n"
            f"💬 التعليق: {comment_status}\n"
            f"🔗 https://www.facebook.com/{video_id}"
        )
    except Exception as e:
        send_telegram(f"❌ فشل تشغيل post_video.py\nالخطأ: {e}")
        traceback.print_exc()
        raise


if __name__ == "__main__":
    main()
