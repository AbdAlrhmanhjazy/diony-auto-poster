import os
import random
import re
import time
import traceback
from urllib.parse import quote
from PIL import Image
import requests

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
FB_PAGE_ID = os.environ["FB_PAGE_ID"].strip()
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

# عدد الستوريات (افتراضي 1 للجدولة، أو تكتب 12 في التشغيل اليدوي)
STORY_COUNT = int(os.environ.get("STORY_COUNT", "1").strip() or "1")

GRAPH_URL = "https://graph.facebook.com/v21.0"

STORY_IDEAS = [
    "شاشة هاتف أندرويد ثلاثية الأبعاد تعرض الواجهة الرئيسية لتطبيق مالي أخضر داكن مع بطاقات إجمالي الديون والرصيد الصافي",
    "شاشة موبايل تعرض ميزة تصدير كشف حساب PDF مع أيقونة مستند وأيقونة واتساب ثلاثية الأبعاد على خلفية خضراء داكنة",
    "واجهة حماية الحسابات برمز PIN ولوحة أرقام سرية مع أيقونة قفل ودرع حماية لامع باللون الأخضر والبرتقالي",
    "تصميم إعلاني يوضح ميزة زر العين السحري لإخفاء الأرقام وحماية خصوصية الحسابات على شاشة هاتف ذكي",
    "تصميم 3D لهاتف أندرويد يعرض فصل ديون الزبائن عن مستحقات التجار في قوائم مرتبة وواضحة",
    "هاتف ذكي عائم يعرض تطبيق حسابات مالية مع شارة سحابة مشطوبة للدلالة على العمل بدون إنترنت بالكامل",
    "واجهة إضافة زبون جديد وتسجيل مبلغ دين وسداد بضغطة زر على شاشة هاتف حديث باللون الأخضر الزمردي",
    "تصميم إنفوجرافيك عمودي لتطبيق ديون يظهر جدول كشف حساب منظم ببطاقات خضراء وبرتقالية",
    "مقارنة بصرية بين واجهة تطبيق رقمي نظيف ومنظم على هاتف ذكي وأيقونات ورقية باهتة في الخلفية",
    "شاشة نسخ احتياطي للبيانات واسترجاعها مع أيقونة درع وحماية رقمية بأسلوب 3D حديث",
    "تصميم واجهة إحصائيات مالية شهرية مع رسوم بيانية بسيطة وأرقام بارزة على شاشة هاتف أندرويد",
    "لقطة استوديو احترافية لهاتف ذكي عائم يعرض لوحة تحكم مالية خضراء داكنة مع لمسات برتقالية مضيئة",
]

FALLBACK_DIR = "screenshots/screenshots"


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


def get_story_prompt(idea):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
    prompt = (
        f"أعطني وصفاً إنجليزياً قصيراً (جملة واحدة فقط) لتوليد صورة عمودية 9:16 عبارة عن تصميم 3D لاستعراض واجهة تطبيق أندرويد مالي (UI mockup) "
        f"عن هذه الفكرة: {idea}.\n"
        f"تعليمات صارمة: ممنوع منعاً باتاً وجود أي أشخاص أو وجوه أو أيادي بشرية (ZERO humans, NO people, NO faces, NO hands).\n"
        f"استخدم ألوان أخضر داكن (dark emerald green) مع لمسات برتقالية وخلفية داكنة نظيفة. بدون نصوص أو كلمات. أعد الجملة الإنجليزية فقط."
    )
    try:
        r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=30)
        if r.status_code == 200:
            text = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            return re.sub(r"[\"\n`]", " ", text).strip()
    except Exception:
        pass
    return (
        "Sleek modern 3D mobile app showcase vertical 9:16 of a floating Android smartphone displaying "
        "a dark emerald green and orange finance debt management app UI with balance summary cards, "
        "PDF icon, security lock shield, clean dark background, zero humans, no people, no faces, no hands, no text"
    )


def generate_story_image(idea, out_path="story_img.jpg"):
    prompt = get_story_prompt(idea)
    encoded = quote(
        f"{prompt}, 3D mobile app mockup, professional UI showcase graphic, "
        "dark emerald green and orange accents, vertical 9:16, high resolution, "
        "no humans, no people, no faces, no hands, no text"
    )
    seed = random.randint(1, 999999)
    url = f"https://image.pollinations.ai/prompt/{encoded}?width=720&height=1280&seed={seed}&nologo=true"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }
    try:
        r = requests.get(url, headers=headers, timeout=90)
        if r.status_code == 200 and len(r.content) > 10000:
            with open(out_path, "wb") as f:
                f.write(r.content)
            return out_path
        else:
            print(f"فشل Pollinations: status={r.status_code}, size={len(r.content)}")
    except Exception as e:
        print(f"خطأ أثناء توليد صورة الستوري: {e}")

    if os.path.isdir(FALLBACK_DIR):
        files = [f for f in os.listdir(FALLBACK_DIR) if f.lower().endswith((".jpg", ".jpeg", ".png"))]
        if files:
            shot = Image.open(os.path.join(FALLBACK_DIR, random.choice(files))).convert("RGB")
            canvas = Image.new("RGB", (720, 1280), (15, 23, 42))
            shot.thumbnail((660, 1180))
            canvas.paste(shot, ((720 - shot.width) // 2, (1280 - shot.height) // 2))
            canvas.save(out_path)
            return out_path

    raise RuntimeError("تعذّر توليد صورة الستوري ولا توجد صور بديلة.")


def upload_photo_story(img_path):
    with open(img_path, "rb") as f:
        r1 = requests.post(
            f"{GRAPH_URL}/{FB_PAGE_ID}/photos",
            data={"access_token": FB_ACCESS_TOKEN, "published": "false"},
            files={"source": f},
            timeout=60,
        )
    r1.raise_for_status()
    photo_id = r1.json().get("id")
    if not photo_id:
        raise RuntimeError(f"لم يتم استلام photo_id للقصة: {r1.text}")

    r2 = requests.post(
        f"{GRAPH_URL}/{FB_PAGE_ID}/photo_stories",
        data={"access_token": FB_ACCESS_TOKEN, "photo_id": photo_id},
        timeout=60,
    )
    r2.raise_for_status()
    return r2.json().get("post_id") or r2.json().get("id")


def main():
    try:
        ideas = STORY_IDEAS.copy()
        random.shuffle(ideas)

        success_ids = []
        failed = []

        for i in range(STORY_COUNT):
            idea = ideas[i % len(ideas)]
            img_file = f"story_img_{i}.jpg"
            try:
                img_path = generate_story_image(idea, img_file)
                story_id = upload_photo_story(img_path)
                success_ids.append(story_id)
                print(f"✅ تم نشر ستوري {i+1}/{STORY_COUNT}: {story_id}")
            except Exception as e:
                failed.append(f"#{i+1}: {e}")
                print(f"❌ فشل ستوري {i+1}/{STORY_COUNT}: {e}")

            # فاصل زمني بسيط بين كل ستوري والثانية لتفادي الحظر
            if i < STORY_COUNT - 1:
                time.sleep(8)

        msg = f"📖 تقرير نشر الستوريات على صفحة «تطبيق ديوني»:\n✅ نجح: {len(success_ids)} من {STORY_COUNT}"
        if failed:
            msg += f"\n❌ فشل: {len(failed)}\n" + "\n".join(failed[:3])
        send_telegram(msg)
    except Exception as e:
        send_telegram(f"❌ فشل تشغيل post_story.py\nالخطأ: {e}")
        traceback.print_exc()
        raise


if __name__ == "__main__":
    main()
