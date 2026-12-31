import os
import random
import time
import traceback
from PIL import Image, ImageDraw
import requests

FB_PAGE_ID = os.environ["FB_PAGE_ID"].strip()
FB_ACCESS_TOKEN = os.environ["FB_ACCESS_TOKEN"].strip()
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

STORY_COUNT = int(os.environ.get("STORY_COUNT", "1").strip() or "1")
GRAPH_URL = "https://graph.facebook.com/v21.0"

THEMES = [
    {"bg": (8, 36, 28), "card": (14, 58, 44), "accent": (245, 158, 11)},
    {"bg": (6, 46, 36), "card": (12, 74, 58), "accent": (251, 146, 60)},
    {"bg": (11, 25, 38), "card": (18, 42, 62), "accent": (34, 197, 94)},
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


def get_all_screenshots():
    for path in ["screenshots/screenshots", "screenshots"]:
        if os.path.isdir(path):
            files = [
                os.path.join(path, f)
                for f in os.listdir(path)
                if f.lower().endswith((".jpg", ".jpeg", ".png"))
            ]
            if files:
                random.shuffle(files)
                return files
    raise RuntimeError("لم يتم العثور على صور داخل مجلد screenshots أو screenshots/screenshots.")


def build_story_image(shot_path, out_path="story_img.jpg"):
    w, h = 720, 1280
    theme = random.choice(THEMES)
    canvas = Image.new("RGB", (w, h), theme["bg"])
    draw = ImageDraw.Draw(canvas)

    draw.rectangle([0, 0, w, 16], fill=theme["accent"])
    draw.rectangle([0, h - 16, w, h], fill=theme["accent"])
    draw.rounded_rectangle([32, 48, w - 32, h - 48], radius=36, fill=theme["card"], outline=theme["accent"], width=3)

    shot = Image.open(shot_path).convert("RGB")
    shot.thumbnail((560, 1020), Image.LANCZOS)

    sx = (w - shot.width) // 2
    sy = (h - shot.height) // 2

    pad = 14
    draw.rounded_rectangle(
        [sx - pad + 8, sy - pad + 12, sx + shot.width + pad + 8, sy + shot.height + pad + 12],
        radius=38,
        fill=(4, 15, 12),
    )
    draw.rounded_rectangle(
        [sx - pad, sy - pad, sx + shot.width + pad, sy + shot.height + pad],
        radius=34,
        fill=(20, 24, 28),
        outline=theme["accent"],
        width=4,
    )

    canvas.paste(shot, (sx, sy))
    canvas.save(out_path, quality=95)
    return out_path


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
        shots = get_all_screenshots()
        success_ids = []
        failed = []

        for i in range(STORY_COUNT):
            shot_path = shots[i % len(shots)]
            img_file = f"story_img_{i}.jpg"
            try:
                img_path = build_story_image(shot_path, img_file)
                story_id = upload_photo_story(img_path)
                success_ids.append(story_id)
                print(f"✅ تم نشر ستوري {i+1}/{STORY_COUNT}: {story_id}")
            except Exception as e:
                failed.append(f"#{i+1}: {e}")
                print(f"❌ فشل ستوري {i+1}/{STORY_COUNT}: {e}")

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
