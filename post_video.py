import asyncio
import json
import os
import random
import re
import time
import traceback
from urllib.parse import quote
import PIL.Image

if not hasattr(PIL.Image, "ANTIALIAS"):
    PIL.Image.ANTIALIAS = PIL.Image.LANCZOS

import edge_tts
from moviepy.editor import (
    AudioFileClip,
    ColorClip,
    CompositeVideoClip,
    ImageClip,
    concatenate_videoclips,
)
import requests

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
FB_PAGE_ID = os.environ["FB_PAGE_ID"].strip()
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

GRAPH_URL = "https://graph.facebook.com/v21.0"

WEBSITE_URL = "https://abdalrhmanhjazy.github.io/diony-auto-poster/"
DOWNLOAD_URL = "https://github.com/AbdAlrhmanhjazy/Daftre/releases/latest/download/Diony.apk"
WHATSAPP_URL = "https://wa.me/972598772126"

FALLBACK_IMAGES_DIR = "screenshots/screenshots"

FIRST_COMMENT_TEXT = (
    "🌐 صفحة تطبيق ديوني (الشرح بالفيديو + الصور + كل الميزات):\n"
    f"{WEBSITE_URL}\n\n"
    "📥 رابط تحميل تطبيق ديوني مباشرة:\n"
    f"{DOWNLOAD_URL}\n\n"
    "💬 للتواصل مع الإدارة أو الاستفسار (واسترجاع البيانات عند فرمتة الجوال) على واتساب:\n"
    f"{WHATSAPP_URL}"
)

SCRIPT_ANGLES = [
    "موقف خاص بأصحاب نقط الشحن: بيعت بـ 500 في اليوم، كيف تكتشف وين راحوا 50 شيكل نقصوا من الدرج باستخدام تطبيق ديوني",
    "موقف خاص بأصحاب البقالات: زبون مستعجل أخذ أغراض وما لحقت تكتب على الورق، كم بتخسر آخر الشهر بدون تطبيق ديوني؟",
    "موقف خاص بأصحاب بسط الدخان: الديون الصغيرة المتراكمة (5 و10 شيكل) اللي بتضيع بالدفتر، وكيف يحفظها تطبيق ديوني بضغطة زر",
    "خطوة عملية واحدة: كيف تطلّع كشف حساب PDF لزبون وتبعته واتساب في 5 ثواني بدون إحراج",
    "حماية خصوصية محلك: زر العين لإخفاء الأرقام أمام الزبائن + قفل PIN، ولو الجوال اتفرمت تتواصل مع الإدارة لاسترجاع بياناتك",
    "فصل كامل بين ديون الزبائن (لك) ومستحقات التجار (عليك) ومعرفة الرصيد الصافي فوراً بدون إنترنت بالكامل",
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


def clean_text_for_tts(text: str) -> str:
    text = re.sub(r"[^\u0600-\u06FF\u0750-\u077F0-9a-zA-Z\s.,!?؟،؛:\-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def get_available_models():
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={GEMINI_API_KEY}"
    r = requests.get(url, timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"فشل جلب قائمة الموديلات ({r.status_code}): {r.text}")
    models = []
    for m in r.json().get("models", []):
        if "generateContent" in m.get("supportedGenerationMethods", []):
            models.append(m["name"].replace("models/", ""))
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
أنت كاتب محتوى تسويقي محترف لتطبيق أندرويد اسمه «تطبيق ديوني» (يعمل بدون إنترنت بالكامل، خفيف على الجوالات).
اكتب سكريبت فيديو قصير (20-30 ثانية) باللهجة العربية البيضاء القريبة من أصحاب المحلات والبقالات ونقط شحن الجوالات وبسط الدخان.
الزاوية الدقيقة المطلوبة: {angle}

تعليمات مهمة:
- ركّز على موقف واحد محدد، وابدأ بأول جملة كـ Hook صادم أو سؤال يجذب الانتباه خلال أول 3 ثواني.
- عند ذكر فرمتة الجوال أو خرابه، وضّح أن الزبون يتواصل مع الإدارة لاسترجاع كل بياناته.
- اختم بدعوة واضحة لمشاهدة الشرح وتحميل التطبيق من الرابط الموجود في أول تعليق.
- أضف في نهاية الـ caption هذه الهاشتاجات: {tags}
- اكتب 4 أوصاف (image_prompts) باللغة الإنجليزية لتوليد 4 صور تسويقية عمودية (9:16) عبارة عن تصاميم 3D لواجهات تطبيق مالي على هاتف أندرويد (dark emerald green & orange theme)، مع بطاقات أرصدة، أيقونات PDF، قفل PIN، وشارة عمل بدون إنترنت.
- ممنوع منعاً باتاً وجود أي أشخاص أو وجوه أو أيادي بشرية (ZERO humans, NO people, NO faces, NO hands). بدون نصوص.

أعطني الرد بصيغة JSON صحيح فقط بدون أي كلام قبله أو بعده:
{{
  "voiceover": "نص التعليق الصوتي الجاهز للقراءة بصوت واضح ومباشر بدون إيموجي أو نجوم",
  "caption": "وصف قصير وجذاب لمنشور الفيسبوك مع الهاشتاجات",
  "image_prompts": [
    "Sleek modern 3D mobile app showcase vertical 9:16 of a floating Android smartphone displaying a dark emerald green finance and debt management interface, zero people, no hands",
    "Vertical 3D UI showcase graphic of a mobile screen showing PDF statement export and WhatsApp sharing icon, dark green theme, zero people, no hands",
    "Vertical promotional 3D graphic 9:16 of an Android phone displaying a security PIN keypad with glowing shield lock icon, emerald green and orange accents, zero people, no hands",
    "Minimal modern vertical 3D app infographic 9:16 showing offline cloud badge, balance summary cards, calculators, dark green finance style, zero people, no hands"
  ]
}}
"""
    return call_gemini(prompt)


async def make_voiceover(text, output_path="voice.mp3"):
    clean_text = clean_text_for_tts(text)
    if not clean_text:
        raise RuntimeError("نص التعليق الصوتي فارغ بعد التنظيف.")

    voices = VOICES.copy()
    random.shuffle(voices)
    last_err = None

    for voice in voices:
        try:
            communicate = edge_tts.Communicate(clean_text, voice, rate="+5%")
            await communicate.save(output_path)
            if os.path.exists(output_path) and os.path.getsize(output_path) > 1000:
                return
        except Exception as e:
            last_err = f"{voice} -> {e}"
            await asyncio.sleep(2)

    raise RuntimeError(f"فشل توليد الصوت بكل الأصوات المتاحة. آخر خطأ: {last_err}")


def get_fallback_app_images(count=4):
    if not os.path.isdir(FALLBACK_IMAGES_DIR):
        return []
    valid_ext = (".jpg", ".jpeg", ".png")
    imgs = [
        os.path.join(FALLBACK_IMAGES_DIR, f)
        for f in os.listdir(FALLBACK_IMAGES_DIR)
        if f.lower().endswith(valid_ext)
    ]
    if not imgs:
        return []
    random.shuffle(imgs)
    return imgs[:count]


def generate_ai_images(prompts, count=4):
    paths = []
    default_prompts = [
        "Sleek modern 3D mobile app showcase vertical 9:16 of a floating Android smartphone displaying a dark emerald green finance and debt management interface, balance cards, zero humans, no people, no hands",
        "Vertical 3D UI showcase graphic of a mobile screen showing PDF statement export and WhatsApp sharing icon, dark green theme, orange accents, zero humans, no people, no hands",
        "Vertical promotional 3D graphic 9:16 of an Android phone displaying a security PIN keypad with glowing shield lock icon, emerald green and orange accents, zero humans, no people, no hands",
        "Minimal modern vertical 3D app infographic 9:16 showing offline cloud badge, balance summary cards, calculators, dark green finance style, zero humans, no people, no hands",
    ]
    use_prompts = (prompts if isinstance(prompts, list) and len(prompts) >= 1 else default_prompts)[:count]
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }

    for idx, p in enumerate(use_prompts):
        out_file = f"ai_slide_{idx}.jpg"
        try:
            encoded = quote(
                f"{p}, 3D mobile app mockup, professional UI showcase graphic, "
                "dark emerald green and orange accents, vertical 9:16, high resolution, "
                "no humans, no people, no faces, no hands, no text"
            )
            seed = random.randint(1, 999999)
            url = f"https://image.pollinations.ai/prompt/{encoded}?width=720&height=1280&seed={seed}&nologo=true"
            r = requests.get(url, headers=headers, timeout=90)
            if r.status_code == 200 and len(r.content) > 10000:
                with open(out_file, "wb") as f:
                    f.write(r.content)
                paths.append(out_file)
                time.sleep(1.5)
                continue
            else:
                print(f"فشل Pollinations للشريحة {idx}: status={r.status_code}, size={len(r.content)}")
        except Exception as e:
            print(f"تعذّر توليد الصورة {idx}: {e}")

    if len(paths) < 2:
        fallbacks = get_fallback_app_images(count=count)
        if fallbacks:
            return fallbacks

    if not paths:
        raise RuntimeError("تعذّر توليد الصور ولا توجد صور بديلة في screenshots/screenshots.")
    return paths


def fit_vertical_image(clip, target_w=720, target_h=1280):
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


def build_video(img_paths, audio_path="voice.mp3", out_path="final_video.mp4"):
    target_w, target_h = 720, 1280
    audio = AudioFileClip(audio_path)
    duration = audio.duration + 0.5
    seg_len = duration / len(img_paths)

    clips = []
    for p in img_paths:
        c = ImageClip(p).set_duration(seg_len)
        c = fit_vertical_image(c, target_w, target_h)
        c = c.resize(lambda t: 1.0 + 0.06 * (t / seg_len)).set_position("center")
        c = CompositeVideoClip([c], size=(target_w, target_h)).set_duration(seg_len)
        clips.append(c)

    base = concatenate_videoclips(clips, method="compose").subclip(0, duration)
    overlay = ColorClip(size=(target_w, target_h), color=(10, 15, 25)).set_opacity(0.16).set_duration(duration)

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


def upload_video_story(video_path):
    r1 = requests.post(
        f"{GRAPH_URL}/{FB_PAGE_ID}/video_stories",
        data={"access_token": FB_ACCESS_TOKEN, "upload_phase": "start"},
        timeout=30,
    )
    r1.raise_for_status()
    data1 = r1.json()
    video_id = data1["video_id"]
    upload_url = data1["upload_url"]

    file_size = os.path.getsize(video_path)
    with open(video_path, "rb") as vf:
        r2 = requests.post(
            upload_url,
            headers={
                "Authorization": f"OAuth {FB_ACCESS_TOKEN}",
                "offset": "0",
                "file_size": str(file_size),
            },
            data=vf,
            timeout=120,
        )
    r2.raise_for_status()

    r3 = requests.post(
        f"{GRAPH_URL}/{FB_PAGE_ID}/video_stories",
        data={
            "access_token": FB_ACCESS_TOKEN,
            "upload_phase": "finish",
            "video_id": video_id,
        },
        timeout=60,
    )
    r3.raise_for_status()
    return video_id


def main():
    try:
        script = generate_script()
        asyncio.run(make_voiceover(script["voiceover"], "voice.mp3"))
        img_paths = generate_ai_images(script.get("image_prompts", []), count=4)
        build_video(img_paths, "voice.mp3", "final_video.mp4")
        video_id, comment_status = upload_to_facebook("final_video.mp4", script["caption"])

        try:
            story_id = upload_video_story("final_video.mp4")
            story_status = f"✅ تم نشر ستوري الفيديو: {story_id}"
        except Exception as se:
            story_status = f"❌ فشل ستوري الفيديو: {se}"

        send_telegram(
            f"✅ تم نشر فيديو جديد على صفحة «تطبيق ديوني»\n"
            f"🆔 ID: {video_id}\n"
            f"💬 التعليق: {comment_status}\n"
            f"📖 الستوري: {story_status}\n"
            f"🔗 https://www.facebook.com/{video_id}"
        )
    except Exception as e:
        send_telegram(f"❌ فشل تشغيل post_video.py\nالخطأ: {e}")
        traceback.print_exc()
        raise


if __name__ == "__main__":
    main()
