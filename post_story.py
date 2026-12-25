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
    "صاحب بقالة مبتسم في محله يحمل جوال أندرويد يعرض واجهة تطبيق مالية خضراء داكنة",
    "لقطة قريبة ليد صاحب محل شحن جوالات يراجع حسابات الزبائن على الجوال",
    "بائع خضروات وفواكه ينظم حسابات الديون على جواله بجانب الميزان",
    "طاولة محل خشبية عليها جوال يعرض تطبيق حسابات أخضر داكن وآلة حاسبة",
    "صاحب بسطة دخان يسجل الديون الصغيرة بسهولة على جواله بدون دفتر ورق",
    "تاجر ملابس يبتسم وهو يصدر كشف حساب PDF على جواله الأندرويد",
    "صاحب سوبرماركت يمسك جواله داخل المحل والرفوف خلفه مرتبة بإضاءة دافئة",
    "يد تحمل هاتفاً أندرويد داخل محل تجاري يعرض شاشة مالية خضراء واضحة",
    "صاحب محل أدوات منزلية يراجع رصيده الصافي على هاتفه بدون إنترنت",
    "موظف في نقطة بيع صغيرة يغلق دفتر الورق ويستخدم جواله لتسجيل الديون",
    "محل بقالة عربي حديث ومرتب وصاحبه يعرض تطبيقه المالي على الهاتف",
    "لقطة احترافية لهاتف ذكي على كاونتر خشبي داخل دكان بجانب قهوة عربية وآلة حاسبة",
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
        f"أعطني وصفاً إنجليزياً قصيراً (جملة واحدة فقط) لتوليد صورة عمودية 9:16 واقعية وإعلانية لتطبيق ديوني "
        f"عن هذه الفكرة: {idea}. بدون أي نصوص أو كلمات داخل الصورة. أعد الجملة الإنجليزية فقط."
    )
    try:
        r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=30)
        if r.status_code == 200:
            text = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            return re.sub(r"[\"\n`]", " ", text).strip()
    except Exception:
        pass
    return (
        "Realistic vertical 9:16 commercial photo of a smiling Middle Eastern grocery shop owner "
        "holding an Android smartphone showing a dark emerald green finance app, warm shop background, no text"
    )


def generate_story_image(idea, out_path="story_img.jpg"):
    prompt = get_story_prompt(idea)
    encoded = quote(f"{prompt}, photorealistic, high resolution, vertical 9:16, no text")
    seed = random.randint(1, 999999)
    url = f"https://image.pollinations.ai/prompt/{encoded}?width=720&height=1280&seed={seed}&nologo=true"
    try:
        r = requests.get(url, timeout=90)
        if r.status_code == 200 and len(r.content) > 10000:
            with open(out_path, "wb") as f:
                f.write(r.content)
            return out_path
    except Exception:
        pass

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
