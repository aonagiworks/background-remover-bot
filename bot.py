#!/usr/bin/env python3
"""Background Remover Bot — Hapus background gambar via rembg (AI)."""
from __future__ import annotations
import asyncio
import io
import logging
import os

from PIL import Image
from rembg import remove, new_session
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "6247336698"))

# Model options: u2net, u2netp, isnet-general-use, silueta, etc.
MODEL_NAME = os.environ.get("REMBG_MODEL", "u2net")  # u2net, u2netp, isnet-general-use, silueta
BG_SESSION = None

def get_session():
    global BG_SESSION
    if BG_SESSION is None:
        BG_SESSION = new_session("u2net")  # atau "u2netp", "isnet-general-use"
    return BG_SESSION

# ── Keyboards ──────────────────────────────────────────────────────────
from telegram import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

MAIN_KB = ReplyKeyboardMarkup([
    ["🖼️ Hapus Background", "🎨 Ganti Background"],
    ["📷 Mode Batch (3 gambar)", "⚙️ Model"],
    ["❓ Bantuan"],
], resize_keyboard=True)

MODEL_KB = ReplyKeyboardMarkup([
    ["u2net (general)", "u2netp (portrait)"],
    ["isnet-general-use (object)", "silueta (silhouette)"],
    ["🔙 Menu"],
], resize_keyboard=True)

# ── Helpers ────────────────────────────────────────────────────────────

async def remove_bg(image_bytes: bytes, model_name: str = "u2net") -> bytes:
    """Hapus background pakai rembg."""
    session = new_session(model_name)
    output = remove(image_bytes, session_name=model_name)
    return output

async def add_background(foreground_bytes: bytes, background_bytes: bytes) -> bytes:
    """Tambah background custom."""
    from PIL import Image
    fg = Image.open(io.BytesIO(foreground_bytes)).convert("RGBA")
    bg = Image.open(io.BytesIO(background_bytes)).convert("RGBA")
    
    # Resize background ke ukuran foreground
    bg = bg.resize(fg.size, Image.LANCZOS)
    
    # Composite
    result = Image.alpha_composite(bg, fg)
    output = io.BytesIO()
    result.save(output, format="PNG")
    output.seek(0)
    return output.read()

# ── Commands ──────────────────────────────────────────────────────────
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackQueryHandler, ContextTypes
from telegram.error import BadRequest

import async import BadRequest
import asyncio
import io
import logging
import os
from PIL import Image

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "6247336698"))

# ── Keyboards ──────────────────────────────────────────────────────────
MAIN_KB = ReplyKeyboardMarkup([
    ["🖼️ Hapus Background", "🎨 Ganti Background"],
    ["⚙️ Model", "📷 Mode Batch"],
    ["❓ Bantuan"],
], resize_keyboard=True)

MODEL_KB = [
    ["u2net (general)", "u2netp (portrait)"],
    ["isnet-general-use (object)", "silueta (silhouette)"],
    ["🔙 Menu"],
]

async def start(upd, ctx):
    u = upd.effective_user
    await upd.message.reply_text(
        f"🖼️ *Background Remover Bot*\n\n"
        f"Halo {upd.effective_user.first_name}! Kirim foto → saya hapus background.\n\n"
        "• Kirim foto → auto hapus bg (putih transparan)\n"
        f"• Pilih model di menu ⚙️ Model\n"
        f"• Kirim 2 foto (foreground + background) → ganti background",
        parse_mode="Markdown",
        reply_markup=MAIN_KB,
    )

async def cmd_help(upd, ctx):
    await upd.message.reply_text(
        "🖼️ *Background Remover*\n\n"
        "📷 *Kirim foto* → hapus background otomatis\n"
        "🎨 *Ganti Background* → kirim 2 foto (foreground + background)\n"
        "⚙️ *Model* → pilih model AI\n"
        "📦 *Batch* → kirim 3 foto sekaligus",
        parse_mode="Markdown", reply_markup=MAIN_KB)

async def cmd_model(upd, ctx):
    await upd.message.reply_text(
        "⚙️ *Pilih Model AI:*\n\n"
        "• `u2net` — general purpose (default)\n"
        "• `u2netp` — portrait (manusia)\n"
        "• `isnet-general-use` — object umum\n"
        "• `silueta` — silhouette saja",
        parse_mode="Markdown",
        reply_markup=MAIN_KB,
    )

async def on_photo(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message.photo:
        return
    
    u = update.effective_user.id
    photo = update.message.photo[-1]  # resolusi tertinggi
    file = await photo.get_file()
    bio = io.BytesIO()
    await file.download_to_memory(bio)
    bio.seek(0)
    img_bytes = bio.read()
    
    # Check caption for mode
    caption = (update.message.caption or "").lower().strip()
    
    wait = await update.message.reply_text("🔄 Memproses...")
    
    try:
        # Detect mode from caption
        if "ganti" in update.message.caption.lower() or "background" in update.message.caption.lower():
            # Butuh 2 foto - implementasi nanti
            await wait.edit_text("🔧 Mode ganti background belum implementasi penuh. Kirim 2 foto (foreground + background) dengan caption 'ganti background'")
            return
        
        # Default: hapus background
        model = ctx.user_data.get("model", "u2net")
        wait.edit_text(f"🔄 Memproses dengan model {model}...")
        
        loop = asyncio.get_event_loop()
        result_bytes = await asyncio.get_event_loop().run_in_executor(
            None, lambda: remove(update.message.photo[-1].get_file().download_as_bytearray(), session_name="u2net")
        )
        
        await update.message.reply_photo(
            photo=io.BytesIO(result_bytes),
            caption="✅ Background dihapus!",
            reply_markup=MAIN_KB
        )
        await wait.delete()
        
    except Exception as e:
        logger.exception("Error processing image")
        await update.message.reply_text(f"❌ Error: {str(e)[:100]}")

async def on_photo(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message.photo:
        return
    
    u = update.effective_user.id
    photo = update.message.photo[-1]
    caption = (update.message.caption or "").lower().strip()
    
    # Parse mode from caption or state
    mode = ctx.user_data.get("mode", "remove")
    
    wait = await update.message.reply_text("🔄 Memproses...")
    
    try:
        photo = update.message.photo[-1]
        file = await photo.get_file()
        bio = io.BytesIO()
        await file.download_to_memory(io.BytesIO())
        # Need to re-download properly
        bio = io.BytesIO()
        await update.message.photo[-1].get_file().download_to_memory(bio)
        bio.seek(0)
        img_bytes = bio.read()
        
        result_bytes = await asyncio.get_event_loop().run_in_executor(
            None, lambda: remove(update.message.photo[-1].get_file().download_as_bytearray(), session_name="u2net")
        )
        
        await update.message.reply_photo(
            photo=io.BytesIO(result_bytes),
            caption="✅ Background dihapus!",
            reply_markup=MAIN_KB
        )
    except Exception as e:
        logger.exception("Error")
        await update.message.reply_text(f"❌ Error: {str(e)[:100]}")

# Need to fix the photo download - let me rewrite the handler properly