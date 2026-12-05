import html
import json
import logging
import os
import random
import re
from pathlib import Path

from dotenv import load_dotenv
from telegram import CopyTextButton, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import BadRequest
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    PicklePersistence,
)

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    level=logging.INFO,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise SystemExit("BOT_TOKEN не найден. Добавь его в файл .env")

# Необязательные данные для кнопок «поддержка» и «связаться» (храни в .env)
SUPPORT_CARD = os.getenv("SUPPORT_CARD", "").replace(" ", "")
CONTACT_EMAIL = os.getenv("CONTACT_EMAIL", "")

MAX_LEN = 4096  # лимит Telegram на длину сообщения

with open(BASE_DIR / "questions.json", "r", encoding="utf-8") as file:
    questions = json.load(file)

logger.info("Questions loaded: %d", len(questions))


# ---------- Вспомогательные функции ----------

def safe(value):
    """Экранирует текст для HTML и отключает автоссылки Telegram."""
    value = str(value)
    value = re.sub(r"(?<=[A-Za-z0-9_])\.(?=[A-Za-z_])", ".\u200b", value)  # ссылки
    value = re.sub(r"@(?=[A-Za-z])", "@\u200b", value)                     # @username
    value = re.sub(r"#(?=[A-Za-z0-9_])", "#\u200b", value)                 # #хештеги
    value = re.sub(r"/(?=[A-Za-z])", "/\u200b", value)                     # /команды
    return html.escape(value)


def split_ru(value):
    """'English text (русский перевод)' -> ('English text', 'русский перевод')."""
    value = str(value)
    if " (" in value:
        en, ru = value.rsplit(" (", 1)
        return en, ru.rstrip(")")
    return value, ""


def reset_state(context):
    context.user_data["opened_sections"] = []
    context.user_data["remaining_questions"] = []
    context.user_data.pop("current_question", None)


def get_current_question(context):
    """Возвращает текущий вопрос или None (в памяти хранится только индекс)."""
    idx = context.user_data.get("current_question")
    if isinstance(idx, int) and 0 <= idx < len(questions):
        return questions[idx]
    return None


def build_question_text(question, opened):
    category = safe(question.get("category", "Общее"))
    subcategory = safe(question.get("subcategory", "Общее"))

    text = (
        f"<code>[{category} - {subcategory}]</code>\n"
        f"<b>{safe(question.get('question', ''))}</b>\n"
        f"{safe(question.get('translation', ''))}\n"
        f"<tg-spoiler><b>{safe(question.get('answer', ''))}</b>\n"
        f"{safe(question.get('answer_translation', ''))}</tg-spoiler>"
    )

    if "example" not in opened:
        return text

    line = "\n────────────────────"
    parts = [
        f"{line}\n<code>{safe(question.get('example', ''))}</code>{line}\n",
        f"<code>{safe(question.get('explanation_en', ''))}</code>\n"
        f"{safe(question.get('explanation_ru', ''))}{line}\n",
        f"<code>{safe(question.get('tips_en', ''))}</code>\n"
        f"{safe(question.get('tips_ru', ''))}{line}\n",
    ]

    for item in question.get("terms", []):
        type_en, type_ru = split_ru(item.get("type", ""))
        desc_en, desc_ru = split_ru(item.get("description", ""))
        parts.append(
            f"<code>{safe(item.get('term', ''))}</code> — "
            f"<code>{safe(type_en)}</code>. <code>{safe(desc_en)}</code>\n"
            f"{safe(type_ru)}. {safe(desc_ru)}\n"
        )

    # Добавляем блоки, пока влезаем в лимит Telegram (теги не ломаем)
    for part in parts:
        if len(text) + len(part) > MAX_LEN:
            break
        text += part

    return text


# ---------- Экраны ----------

async def render_start(update: Update, edit=False):
    text = (
        "Изучай технические концепции и технологии Full Stack-разработки.\n\n"
        "▶️ следующий вопрос\n\n"
        "🔴 пример и разбор\n\n"
        "⏹️ завершить тренировку"
    )
    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton("▶️", callback_data="next_question"),
        InlineKeyboardButton("❤️", callback_data="open_support"),
        InlineKeyboardButton("✉️", callback_data="open_contact"),
    ]])

    if edit:
        await update.callback_query.edit_message_text(
            text, reply_markup=keyboard, parse_mode="HTML"
        )
    else:
        await update.effective_message.reply_text(
            text, reply_markup=keyboard, parse_mode="HTML"
        )


async def render_question(update: Update, context: ContextTypes.DEFAULT_TYPE, edit=False):
    question = get_current_question(context)
    if question is None:
        return

    text = build_question_text(question, context.user_data.get("opened_sections", []))
    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton("▶️", callback_data="next_question"),
        InlineKeyboardButton("🔴", callback_data="toggle_example"),
        InlineKeyboardButton("⏹️", callback_data="stop_to_start"),
    ]])

    if edit:
        await update.callback_query.edit_message_text(
            text, reply_markup=keyboard, parse_mode="HTML"
        )
    else:
        await update.effective_message.reply_text(
            text, reply_markup=keyboard, parse_mode="HTML"
        )


# ---------- Обработчики ----------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reset_state(context)
    await render_start(update)


async def stop_to_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()
    reset_state(context)
    await render_start(update, edit=True)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Я помогу тебе подготовиться к Full Stack собеседованию!\n\n"
        "Доступные команды:\n"
        "/start — начать работу\n"
        "/next — следующий вопрос\n"
        "/help — показать помощь\n"
    )


async def next_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.callback_query:
        await update.callback_query.answer()

    # В памяти храним только индексы вопросов, а не сами вопросы
    remaining = [
        i for i in context.user_data.get("remaining_questions", [])
        if isinstance(i, int) and 0 <= i < len(questions)
    ]

    # Если вопросы закончились, перемешиваем новую колоду
    if not remaining:
        remaining = list(range(len(questions)))
        random.shuffle(remaining)

    context.user_data["current_question"] = remaining.pop()
    context.user_data["remaining_questions"] = remaining
    context.user_data["opened_sections"] = []

    await render_question(update, context)


async def toggle_section(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query

    # Кнопка из старого сообщения, а текущего вопроса нет (например, после /start)
    if get_current_question(context) is None:
        await query.answer("Нажми /next, чтобы получить вопрос", show_alert=True)
        return

    await query.answer()

    section = query.data.replace("toggle_", "")
    opened = context.user_data.setdefault("opened_sections", [])
    if section in opened:
        opened.remove(section)
    else:
        opened.append(section)

    await render_question(update, context, edit=True)


async def open_support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    text = "<b>Рад, что ты пользуешься Full Stack Interview Trainer!</b>\n🇰🇿 Сказать Рахмет 💳"

    rows = []
    if SUPPORT_CARD:
        pretty = " ".join(SUPPORT_CARD[i:i + 4] for i in range(0, len(SUPPORT_CARD), 4))
        rows.append([InlineKeyboardButton(pretty, copy_text=CopyTextButton(SUPPORT_CARD))])
    rows.append([InlineKeyboardButton("⬅️", callback_data="stop_to_start")])

    await query.edit_message_text(
        text, reply_markup=InlineKeyboardMarkup(rows), parse_mode="HTML"
    )


async def open_contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    rows = []
    if CONTACT_EMAIL:
        rows.append([InlineKeyboardButton(CONTACT_EMAIL, copy_text=CopyTextButton(CONTACT_EMAIL))])
    rows.append([InlineKeyboardButton("⬅️", callback_data="stop_to_start")])

    await query.edit_message_text(
        "<b>Связаться с автором ✍️</b>\n",
        reply_markup=InlineKeyboardMarkup(rows),
        parse_mode="HTML",
    )


async def on_error(update, context: ContextTypes.DEFAULT_TYPE):
    err = context.error
    if isinstance(err, BadRequest):
        msg = str(err)
        # Нажатие на старую кнопку или повторное нажатие: не ошибка
        if "Query is too old" in msg or "Message is not modified" in msg:
            return
    logger.error("Ошибка в обработчике", exc_info=err)


# ---------- Запуск ----------

def main():
    persistence = PicklePersistence(filepath=str(BASE_DIR / "bot_data.pickle"))
    app = ApplicationBuilder().token(BOT_TOKEN).persistence(persistence).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("next", next_question))
    app.add_handler(CallbackQueryHandler(next_question, pattern="^next_question$"))
    app.add_handler(CallbackQueryHandler(toggle_section, pattern="^toggle_example$"))
    app.add_handler(CallbackQueryHandler(stop_to_start, pattern="^stop_to_start$"))
    app.add_handler(CallbackQueryHandler(open_support, pattern="^open_support$"))
    app.add_handler(CallbackQueryHandler(open_contact, pattern="^open_contact$"))
    app.add_error_handler(on_error)

    # drop_pending_updates: не обрабатывать нажатия, накопленные пока бот был выключен
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()