import os
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import edge_tts
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler,
                          ContextTypes, MessageHandler, filters)

TOKEN = os.environ["BOT_TOKEN"]

VOICES = {
    "nabanita": ("Nabanita (meye, BD)", "bn-BD-NabanitaNeural"),
    "pradeep": ("Pradeep (chele, BD)", "bn-BD-PradeepNeural"),
    "tanishaa": ("Tanishaa (meye, India)", "bn-IN-TanishaaNeural"),
    "bashkar": ("Bashkar (chele, India)", "bn-IN-BashkarNeural"),
}
DEFAULT_VOICE = "bn-IN-BashkarNeural"
SPEEDS = {"slow": "-15%", "normal": "+0%", "fast": "+15%"}


# Render er jonno chhoto health server (UptimeRobot ping korbe)
class Health(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):
        pass


def run_health():
    port = int(os.environ.get("PORT", "10000"))
    HTTPServer(("0.0.0.0", port), Health).serve_forever()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Bhai, amake Bangla script pathao, ami MP3 voice baniye dibo.\n\n"
        "/voice - voice bachho\n"
        "/speed slow | normal | fast - gotir poriborton"
    )


async def voice_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = [[InlineKeyboardButton(v[0], callback_data=k)] for k, v in VOICES.items()]
    await update.message.reply_text("Voice bachho:", reply_markup=InlineKeyboardMarkup(rows))


async def voice_pick(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    context.user_data["voice"] = VOICES[q.data][1]
    await q.edit_message_text("Thik ache: " + VOICES[q.data][0])


async def speed_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    arg = context.args[0].lower() if context.args else ""
    if arg not in SPEEDS:
        await update.message.reply_text("Likho: /speed slow ba /speed normal ba /speed fast")
        return
    context.user_data["rate"] = SPEEDS[arg]
    await update.message.reply_text("Speed: " + arg)


async def make_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (update.message.text or "").strip()
    if not text:
        return
    voice = context.user_data.get("voice", DEFAULT_VOICE)
    rate = context.user_data.get("rate", "+0%")
    wait = await update.message.reply_text("Voice banachhi...")
    path = tempfile.mktemp(suffix=".mp3")
    try:
        await edge_tts.Communicate(text, voice, rate=rate).save(path)
        with open(path, "rb") as f:
            await update.message.reply_document(f, filename="voice.mp3")
        await wait.delete()
    except Exception as e:
        await wait.edit_text("Error hoyeche, abar chesta koro. (" + str(e)[:100] + ")")
    finally:
        if os.path.exists(path):
            os.remove(path)


def main():
    threading.Thread(target=run_health, daemon=True).start()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("voice", voice_cmd))
    app.add_handler(CommandHandler("speed", speed_cmd))
    app.add_handler(CallbackQueryHandler(voice_pick))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, make_voice))
    app.run_polling()


if __name__ == "__main__":
    main()
