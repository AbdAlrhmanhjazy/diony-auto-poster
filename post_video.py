import asyncio
import json
import os
import random
import re
import traceback
import edge_tts
from moviepy.editor import (
    AudioFileClip,
    ColorClip,
    CompositeVideoClip,
    VideoFileClip,
    concatenate_videoclips,
)import asyncio
import json
import os
import random
import re
import traceback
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

MODELS = [
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
    "gemini-1.5-flash-latest",
    "gemini-1.5-pro",
]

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


def call_gemini(prompt):
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    last_err = None
    for model in MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        r = requests.post(url, json=payload, timeout=30)
        if r.status_code == 200:
            raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
            return json.loads(raw)
        last_err = f"{model} -> {r.status_code}: {r.text}"
    raise RuntimeError(f"لم يعمل أي موديل من القائمة. آخر خطأ: {last_err}")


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
- اختم بدعوة واضحة لتحميل التطبيق من المنشور المثبت في أعلى الصفحة أو الرابط في أول تعليق، والانضمام لمجموعة مستخدمي التطبيق لتبادل الخبرات.
- أضف في نهاية الـ caption هذه الهاشتاجات: {tags}

أعطني الرد بصيغة JSON صحيح فقط بدون أي كلام قبله أو بعده:
{{
  "voiceover": "نص التعليق الصوتي الجاهز للقراءة بصوت واضح ومباشر",
  "caption": "وصف قصير وجذاب لمنشور الفيسبوك مع الهاشتاجات",
  "comment": "تعليق أول يوجه الزبون للمنشور المثبت للتحميل وللانضمام لمجموعة مستخدمي تطبيق ديوني"
}}
"""
    return call_gemini(prompt)


async def make_voiceover(text, output_path="voice.mp3"):
    voice = random.choice(VOICES)
    communicate = edge_tts.Communicate(text, voice, rate="+5%")
    await communicate.save(output_path)


def download_stock_clips(count=3):
    paths = []
    used_urls = set()
    keywords = random.sample(SEARCH_KEYWORDS, k=min(count, len(SEARCH_KEYWORDS)))

    for idx, kw in enumerate(keywords):
        url = "https://pixabay.com/api/videos/"
        params = {
            "key": PIXABAY_API_KEY,
            "q": kw,
            "per_page": 10,
            "video_type": "film",
        }
        r = requests.get(url, params=params, timeout=30)
        r.raise_for_status()
        hits = r.json().get("hits", [])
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
            vr = requests.get(v_url, timeout=60)
            vr.raise_for_status()
            with open(path, "wb") as f:
                f.write(vr.content)
            paths.append(path)
            break

    if not paths:
        raise RuntimeError("لم يتم العثور على فيديوهات مناسبة في Pixabay")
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

    if video_id and first_comment:
        requests.post(
            f"{GRAPH_URL}/{video_id}/comments",
            data={"access_token": FB_ACCESS_TOKEN, "message": first_comment},
            timeout=30,
        )
    return video_id


def main():
    try:
        script = generate_script()
        asyncio.run(make_voiceover(script["voiceover"], "voice.mp3"))
        bg_paths = download_stock_clips(count=3)
        build_video(bg_paths, "voice.mp3", "final_video.mp4")
        video_id = upload_to_facebook("final_video.mp4", script["caption"], script.get("comment", ""))
        send_telegram(
            f"✅ تم نشر فيديو جديد على صفحة «تطبيق ديوني»\n"
            f"🆔 ID: {video_id}\n"
            f"🔗 https://www.facebook.com/{video_id}"
        )
    except Exception as e:
        send_telegram(f"❌ فشل تشغيل post_video.py\nالخطأ: {e}")
        traceback.print_exc()
        raise


if __name__ == "__main__":
    main()
import requests

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
PIXABAY_API_KEY = os.environ["PIXABAY_API_KEY"].strip()
FB_PAGE_ID = os.environ["FB_PAGE_ID"].strip()
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

GRAPH_URL = "https://graph.facebook.com/v21.0"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"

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
- اختم بدعوة واضحة لتحميل التطبيق من المنشور المثبت في أعلى الصفحة أو الرابط في أول تعليق، والانضمام لمجموعة مستخدمي التطبيق لتبادل الخبرات.
- أضف في نهاية الـ caption هذه الهاشتاجات: {tags}

أعطني الرد بصيغة JSON صحيح فقط بدون أي كلام قبله أو بعده:
{{
  "voiceover": "نص التعليق الصوتي الجاهز للقراءة بصوت واضح ومباشر",
  "caption": "وصف قصير وجذاب لمنشور الفيسبوك مع الهاشتاجات",
  "comment": "تعليق أول يوجه الزبون للمنشور المثبت للتحميل وللانضمام لمجموعة مستخدمي تطبيق ديوني"
}}
"""
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    r = requests.post(GEMINI_URL, json=payload, timeout=30)
    r.raise_for_status()
    raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
    return json.loads(raw)


async def make_voiceover(text, output_path="voice.mp3"):
    voice = random.choice(VOICES)
    communicate = edge_tts.Communicate(text, voice, rate="+5%")
    await communicate.save(output_path)


def download_stock_clips(count=3):
    paths = []
    used_urls = set()
    keywords = random.sample(SEARCH_KEYWORDS, k=min(count, len(SEARCH_KEYWORDS)))

    for idx, kw in enumerate(keywords):
        url = "https://pixabay.com/api/videos/"
        params = {
            "key": PIXABAY_API_KEY,
            "q": kw,
            "per_page": 10,
            "video_type": "film",
        }
        r = requests.get(url, params=params, timeout=30)
        r.raise_for_status()
        hits = r.json().get("hits", [])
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
            vr = requests.get(v_url, timeout=60)
            vr.raise_for_status()
            with open(path, "wb") as f:
                f.write(vr.content)
            paths.append(path)
            break

    if not paths:
        raise RuntimeError("لم يتم العثور على فيديوهات مناسبة في Pixabay")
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

    if video_id and first_comment:
        requests.post(
            f"{GRAPH_URL}/{video_id}/comments",
            data={"access_token": FB_ACCESS_TOKEN, "message": first_comment},
            timeout=30,
        )
    return video_id


def main():
    try:
        script = generate_script()
        asyncio.run(make_voiceover(script["voiceover"], "voice.mp3"))
        bg_paths = download_stock_clips(count=3)
        build_video(bg_paths, "voice.mp3", "final_video.mp4")
        video_id = upload_to_facebook("final_video.mp4", script["caption"], script.get("comment", ""))
        send_telegram(
            f"✅ تم نشر فيديو جديد على صفحة «تطبيق ديوني»\n"
            f"🆔 ID: {video_id}\n"
            f"🔗 https://www.facebook.com/{video_id}"
        )
    except Exception as e:
        send_telegram(f"❌ فشل تشغيل post_video.py\nالخطأ: {e}")
        traceback.print_exc()
        raise


if __name__ == "__main__":
    main()
