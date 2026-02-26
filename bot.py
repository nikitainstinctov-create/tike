import logging
import os
import threading
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from flask import Flask

# --- НАСТРОЙКИ (ВСТАВЬ СВОИ ДАННЫЕ) ---
BOT_TOKEN = "8773685470:AAFncNBztIiFSgmYLNcg4e2QJUe8BfIo_yc"  # Вставь токен от BotFather
ADMIN_IDS = [1055444433]  # Например: [123456789, 987654321]
# --------------------------------------

# Хранилище даты
target_date = None

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Проверка на админа
def is_admin(user_id):
    return user_id in ADMIN_IDS

# --- Flask сервер для Render (чтобы не отключал бота) ---
app = Flask(__name__)

@app.route('/')
def home():
    return "Бот для счастливых отношений работает! ❤️"

@app.route('/health')
def health():
    return "OK", 200

def run_flask():
    """Запускаем Flask сервер на порту из переменной окружения"""
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)
# --------------------------------------------------------

# --- Команда /start ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("❤️ Узнать сколько осталось ❤️", callback_data='check_date')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "Привет! Это наш личный бот-счетчик 🤗\n\n"
        "Я буду считать дни до нашей встречи!",
        reply_markup=reply_markup
    )

# --- Обработчик кнопок ---
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    global target_date
    
    if query.data == 'check_date':
        if target_date:
            now = datetime.now()
            if target_date > now:
                delta = target_date - now
                days = delta.days
                hours = delta.seconds // 3600
                minutes = (delta.seconds % 3600) // 60
                seconds = delta.seconds % 60
                
                await query.edit_message_text(
                    f"❤️ **До нашей встречи осталось:**\n"
                    f"{days} дней\n"
                    f"{hours} часов\n"
                    f"{minutes} минут\n"
                    f"{seconds} секунд",
                    parse_mode='Markdown'
                )
            else:
                await query.edit_message_text("Наша встреча уже наступила! 🎉")
        else:
            # Если дата не задана
            if is_admin(query.from_user.id):
                keyboard = [[InlineKeyboardButton("➕ Установить дату", callback_data='add_date')]]
                await query.edit_message_text(
                    "Дата встречи пока не установлена. Хочешь добавить?",
                    reply_markup=InlineKeyboardMarkup(keyboard)
                )
            else:
                await query.edit_message_text("Дата встречи ещё не установлена. Ждём, когда админ её добавит :)")

    elif query.data == 'add_date':
        await query.edit_message_text(
            "Отправь мне дату в формате ДД.ММ.ГГГГ\n"
            "Например: 25.12.2025"
        )
        context.user_data['awaiting_date'] = True

# --- Обработчик текста (для ввода даты) ---
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global target_date
    
    if context.user_data.get('awaiting_date') and is_admin(update.message.from_user.id):
        try:
            # Пробуем распарсить дату в формате ДД.ММ.ГГГГ
            day, month, year = map(int, update.message.text.split('.'))
            new_date = datetime(year, month, day)
            target_date = new_date
            
            context.user_data['awaiting_date'] = False
            
            keyboard = [[InlineKeyboardButton("❤️ Узнать сколько осталось ❤️", callback_data='check_date')]]
            await update.message.reply_text(
                f"✅ Отлично! Я запомнил:\n{new_date.strftime('%d.%m.%Y')}",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        except:
            await update.message.reply_text(
                "❌ Неверный формат. Используй ДД.ММ.ГГГГ\nНапример: 25.12.2025"
            )

# --- Команда /reset (только для админов) ---
async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global target_date
    if is_admin(update.message.from_user.id):
        target_date = None
        await update.message.reply_text("Дата встречи сброшена")
    else:
        await update.message.reply_text("Эта команда только для админов")

# --- Запуск бота ---
def run_bot():
    """Запускаем Telegram бота"""
    app_bot = Application.builder().token(BOT_TOKEN).build()
    
    # Добавляем обработчики
    app_bot.add_handler(CommandHandler("start", start))
    app_bot.add_handler(CommandHandler("reset", reset))
    app_bot.add_handler(CallbackQueryHandler(button_handler))
    app_bot.add_handler(CommandHandler("reset", reset))
    
    logger.info("Бот запущен и готов к работе!")
    app_bot.run_polling()

# --- Точка входа ---
if __name__ == "__main__":
    # Запускаем Flask в отдельном потоке
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    
    # Запускаем бота (в главном потоке)
    run_bot()