import os
import sys
import shutil
import urllib.request
import zipfile
import tarfile
import asyncio
import csv
import datetime
from pathlib import Path
from typing import Optional

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    ConversationHandler,
    CallbackQueryHandler,
    filters,
)

# ---- Conversation states ----
LANG, LINK, QUALITY = range(3)

# ---- Localization ----
LANGUAGES = {
    "en": {
        "welcome": "Welcome! Please select your language:",
        "send_link": "Please send the YouTube video link:",
        "invalid_link": "Please send a valid YouTube URL.",
        "choose_quality": "Choose download quality:\n64, 96, 128, 192, 256, 320 or best",
        "invalid_quality": (
            "Invalid quality. Please choose one of: 64, 96, 128, 192, 256, 320, best"
        ),
        "downloading": "Downloading... Please wait.",
        "cancelled": "Operation cancelled.",
        "error": "An error occurred: {}",
        "download_success": "Download successful! Sending the file.",
        "select_language": "Select your language / زبان خود را انتخاب کنید:",
        "log_saved": "Download logged.",
        "bot_ready": "Telegram bot is ready and polling...",
        "token_missing": "Environment variable TELEGRAM_BOT_TOKEN is not set.",
    },
    "fa": {
        "welcome": "سلام! لطفا زبان خود را انتخاب کنید:",
        "send_link": "لطفا لینک ویدیوی یوتیوب را ارسال کنید:",
        "invalid_link": "لطفا یک لینک یوتیوب معتبر ارسال کنید.",
        "choose_quality": "کیفیت دانلود را انتخاب کنید:\n64، 96، 128، 192، 256، 320 یا best",
        "invalid_quality": (
            "کیفیت نامعتبر است. لطفا یکی از موارد زیر را انتخاب کنید: 64، 96، 128، 192، 256، 320، best"
        ),
        "downloading": "در حال دانلود، لطفا صبر کنید...",
        "cancelled": "عملیات لغو شد.",
        "error": "خطا رخ داده: {}",
        "download_success": "دانلود با موفقیت انجام شد! ارسال فایل...",
        "select_language": "Select your language / زبان خود را انتخاب کنید:",
        "log_saved": "گزارش دانلود ذخیره شد.",
        "bot_ready": "بات تلگرام آماده است و در حال کار...",
        "token_missing": "متغیر محیطی TELEGRAM_BOT_TOKEN تنظیم نشده است.",
    },
}

# ---- Paths ----
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
LOG_FOLDER = os.path.join(BASE_DIR, "download_logs")
OUTPUT_ROOT = os.path.join(BASE_DIR, "downloads")
FFMPEG_CACHE_DIR = os.path.join(BASE_DIR, "ffmpeg_bin")

os.makedirs(LOG_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_ROOT, exist_ok=True)
os.makedirs(FFMPEG_CACHE_DIR, exist_ok=True)

# Keep user's chosen language in memory (simple in-memory mapping)
user_languages: dict[int, str] = {}


# ---- Utilities ----
def get_text(user_id: Optional[int], key: str) -> str:
    lang = user_languages.get(user_id or 0, "fa")
    return LANGUAGES.get(lang, LANGUAGES["fa"]).get(key, "")


def is_ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def download_ffmpeg_windows(destination_folder: str) -> Optional[str]:
    """Download and extract a Windows ffmpeg build. Return ffmpeg.exe path or None."""
    url = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
    local_zip = os.path.join(destination_folder, "ffmpeg.zip")

    if not os.path.exists(local_zip):
        urllib.request.urlretrieve(url, local_zip)

    with zipfile.ZipFile(local_zip, "r") as zip_ref:
        zip_ref.extractall(destination_folder)

    for root, _, files in os.walk(destination_folder):
        if "ffmpeg.exe" in files:
            return os.path.join(root, "ffmpeg.exe")
    return None


def download_ffmpeg_linux(destination_folder: str) -> Optional[str]:
    """Download and extract a static Linux ffmpeg build. Return ffmpeg binary path or None."""
    # BtbN static builds
    url = (
        "https://github.com/BtbN/FFmpeg-Builds/releases/latest/download/"
        "ffmpeg-master-latest-linux64-gpl.tar.xz"
    )
    archive_path = os.path.join(destination_folder, "ffmpeg-linux.tar.xz")

    if not os.path.exists(archive_path):
        urllib.request.urlretrieve(url, archive_path)

    # Extract
    with tarfile.open(archive_path, mode="r:xz") as tar:
        tar.extractall(destination_folder)

    # Search for ffmpeg binary inside extracted content
    for root, _, files in os.walk(destination_folder):
        if "ffmpeg" in files:
            ffmpeg_path = os.path.join(root, "ffmpeg")
            # Ensure it's executable
            try:
                os.chmod(ffmpeg_path, 0o755)
            except Exception:
                pass
            return ffmpeg_path
    return None


def ensure_ffmpeg() -> Optional[str]:
    """Ensure ffmpeg is available and return its path. May download a local copy if missing."""
    # 1) If ffmpeg exists in PATH, use it
    existing = shutil.which("ffmpeg")
    if existing:
        return existing

    # 2) Try previously downloaded cached copy
    for root, _, files in os.walk(FFMPEG_CACHE_DIR):
        if "ffmpeg" in files or "ffmpeg.exe" in files:
            return os.path.join(root, "ffmpeg" if "ffmpeg" in files else "ffmpeg.exe")

    # 3) Attempt platform-specific download
    try:
        if sys.platform.startswith("win"):
            return download_ffmpeg_windows(FFMPEG_CACHE_DIR)
        elif sys.platform.startswith("linux"):
            return download_ffmpeg_linux(FFMPEG_CACHE_DIR)
        else:
            # For macOS or others, instruct manual install
            return None
    except Exception:
        return None


def log_download(row: dict) -> None:
    fieldnames = [
        "user_id",
        "username",
        "chat_id",
        "datetime",
        "url",
        "quality",
        "file_path",
        "file_size_bytes",
        "status",
        "error",
    ]
    log_file = os.path.join(LOG_FOLDER, "downloads_log.csv")
    file_exists = os.path.isfile(log_file)

    with open(log_file, "a", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


def organize_output_folder() -> str:
    today = datetime.datetime.now()
    folder = os.path.join(
        OUTPUT_ROOT, str(today.year), f"{today.month:02d}", f"{today.day:02d}"
    )
    os.makedirs(folder, exist_ok=True)
    return folder


def sanitize_filename(name: str) -> str:
    safe = "".join(ch for ch in name if ch.isalnum() or ch in (" ", "-", "_"))
    return safe.strip() or "audio"


def download_audio_to_mp3(url: str, quality: str, ffmpeg_path: Optional[str], output_dir: str) -> str:
    import yt_dlp

    quality_map = {
        "64": "64",
        "96": "96",
        "128": "128",
        "192": "192",
        "256": "256",
        "320": "320",
        "best": "0",
    }
    bitrate = quality_map.get(quality, "0")

    # Pre-fetch info to compute filename
    info = yt_dlp.YoutubeDL({"quiet": True}).extract_info(url, download=False)
    title = info.get("title", "audio")
    safe_title = sanitize_filename(title)
    output_mp3_path = os.path.join(output_dir, f"{safe_title}.mp3")

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": os.path.join(output_dir, "%(title)s.%(ext)s"),
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": bitrate,
            }
        ],
        "quiet": True,
        "noplaylist": True,
        "no_warnings": True,
    }

    if ffmpeg_path:
        # yt_dlp accepts either a directory or full path
        ydl_opts["ffmpeg_location"] = os.path.dirname(ffmpeg_path)

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

    if not os.path.exists(output_mp3_path):
        # Fallback: try to find any mp3 created in output_dir recently
        candidates = [
            p for p in Path(output_dir).glob("*.mp3")
        ]
        if candidates:
            # pick latest modified
            candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
            return str(candidates[0])
        raise FileNotFoundError("Downloaded MP3 file not found")

    return output_mp3_path


# ---- Handlers ----
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id if user else 0

    keyboard = [
        [
            InlineKeyboardButton("English", callback_data="lang_en"),
            InlineKeyboardButton("فارسی", callback_data="lang_fa"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        LANGUAGES["fa"]["select_language"], reply_markup=reply_markup
    )
    return LANG


async def language_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    selected = query.data
    user_id = query.from_user.id

    if selected == "lang_en":
        user_languages[user_id] = "en"
    elif selected == "lang_fa":
        user_languages[user_id] = "fa"

    await query.edit_message_text(text=get_text(user_id, "send_link"))
    return LINK


def _is_valid_youtube_url(text: str) -> bool:
    text = text.strip().lower()
    return ("youtube.com" in text) or ("youtu.be" in text)


async def get_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    text = (update.message.text or "").strip()

    if not _is_valid_youtube_url(text):
        await update.message.reply_text(get_text(user_id, "invalid_link"))
        return LINK

    context.user_data["url"] = text
    await update.message.reply_text(get_text(user_id, "choose_quality"))
    return QUALITY


async def _handle_download_and_send(
    application,
    bot_data: dict,
    chat_id: int,
    user,
    url: str,
    quality: str,
    user_lang: str,
):
    try:
        # Ensure ffmpeg (offloaded to thread to avoid blocking loop)
        ffmpeg_path = bot_data.get("ffmpeg_path")
        if not ffmpeg_path:
            ffmpeg_path = await asyncio.to_thread(ensure_ffmpeg)
            if ffmpeg_path:
                bot_data["ffmpeg_path"] = ffmpeg_path

        base_folder = organize_output_folder()

        # Download in a worker thread
        output_file_path = await asyncio.to_thread(
            download_audio_to_mp3, url, quality, ffmpeg_path, base_folder
        )

        # Send audio
        file_size = os.path.getsize(output_file_path) if os.path.exists(output_file_path) else 0
        async with application.bot.session:
            with open(output_file_path, "rb") as f:
                await application.bot.send_audio(chat_id=chat_id, audio=f)

        # Log success
        log_data = {
            "user_id": user.id,
            "username": user.username or "",
            "chat_id": chat_id,
            "datetime": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "url": url,
            "quality": quality,
            "file_path": output_file_path,
            "file_size_bytes": file_size,
            "status": "success",
            "error": "",
        }
        await asyncio.to_thread(log_download, log_data)

        await application.bot.send_message(
            chat_id=chat_id, text=LANGUAGES[user_lang]["log_saved"]
        )
    except Exception as e:
        # Notify error
        await application.bot.send_message(
            chat_id=chat_id,
            text=LANGUAGES[user_lang]["error"].format(str(e)),
        )
        # Log error
        log_data = {
            "user_id": user.id,
            "username": user.username or "",
            "chat_id": chat_id,
            "datetime": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "url": url,
            "quality": quality,
            "file_path": "",
            "file_size_bytes": 0,
            "status": "error",
            "error": str(e),
        }
        await asyncio.to_thread(log_download, log_data)


async def get_quality(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    user_id = user.id
    quality = (update.message.text or "").strip().lower()

    if quality not in ["64", "96", "128", "192", "256", "320", "best"]:
        await update.message.reply_text(get_text(user_id, "invalid_quality"))
        return QUALITY

    context.user_data["quality"] = quality
    await update.message.reply_text(get_text(user_id, "downloading"))

    url = context.user_data.get("url")
    chat_id = update.effective_chat.id
    user_lang = user_languages.get(user_id, "fa")

    # Offload blocking download to background coroutine
    context.application.create_task(
        _handle_download_and_send(
            context.application,
            context.bot_data,
            chat_id,
            user,
            url,
            quality,
            user_lang,
        )
    )

    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    await update.message.reply_text(get_text(user_id, "cancelled"))
    return ConversationHandler.END


def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        # Print helpful message in both languages for visibility
        print(LANGUAGES["en"]["token_missing"])  # noqa: T201
        print(LANGUAGES["fa"]["token_missing"])  # noqa: T201
        sys.exit(1)

    app = ApplicationBuilder().token(token).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            LANG: [CallbackQueryHandler(language_callback)],
            LINK: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_link)],
            QUALITY: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_quality)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(conv_handler)

    # Ready
    print(LANGUAGES["fa"]["bot_ready"])  # noqa: T201

    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
