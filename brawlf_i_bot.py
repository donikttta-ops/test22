#!/usr/bin/env python3
"""
BrawlFi - Telegram бот симулятор Brawl Stars
Полноценный бот в одном файле
"""

import telebot
from telebot import types
import sqlite3
import random
import datetime
import time
import threading
from collections import defaultdict

# ==================== НАСТРОЙКИ ====================
TOKEN = "8875748952:AAGDCQSiW11blFAxsNBIWeep-pHfGApiSAw"  # <-- ЗАМЕНИ НА ТОКЕН СВОЕГО БОТА
ADMINS = [8675923089,8144110555]  # <-- ВПИШИ ID АДМИНОВ

bot = telebot.TeleBot(TOKEN)

# ==================== БАЗА ДАННЫХ ====================
DB_NAME = "brawlf i.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Пользователи
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            cups INTEGER DEFAULT 0,
            gems INTEGER DEFAULT 50,
            coins INTEGER DEFAULT 1000,
            stars INTEGER DEFAULT 0,
            registration_date TEXT,
            tag TEXT,
            referral_code TEXT,
            referred_by INTEGER
        )
    ''')
    
    # Владение бойцами
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_brawlers (
            user_id INTEGER,
            brawler_name TEXT,
            trophies INTEGER DEFAULT 0,
            primes INTEGER DEFAULT 0,
            PRIMARY KEY (user_id, brawler_name)
        )
    ''')
    
    # Призы пользователя
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_prizes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            prize_type TEXT,
            prize_name TEXT,
            date_received TEXT
        )
    ''')
    
    # Рефералы
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS referrals (
            referrer_id INTEGER,
            referred_id INTEGER,
            date TEXT,
            PRIMARY KEY (referrer_id, referred_id)
        )
    ''')
    
    # Акции в магазине (создаются админами)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS shop_promotions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            description TEXT,
            discount_percent INTEGER,
            active INTEGER DEFAULT 1
        )
    ''')
    
    # Регистрация на ШД+
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sd_plus_registrations (
            user_id INTEGER PRIMARY KEY,
            registered_at TEXT
        )
    ''')
    
    conn.commit()
    conn.close()

init_db()

# ==================== СПИСОК БОЙЦОВ ====================
ALL_BRAWLERS = [
    "Шелли", "Нита", "Кольт", "Булл", "Джесси", "Брок", "Динамайк", "Бо", "Тик", "8-БИТ",
    "Эмз", "Сту", "Рико", "Дэррил", "Пенни", "Карл", "Джеки",
    "Пайпер", "Пэм", "Фрэнк", "Биби", "Беа", "Нани", "Эдгар", "Грифф", "Гром", "Бонни",
    "Мортис", "Тара", "Джин", "Макс", "Мистер П", "Спраут", "Байрон", "Скуик", "Грей",
    "Спайк", "Ворон", "Леон", "Сэнди", "Амбер", "Мэг", "Гэйл", "Вольт", "Колетт", "Лу",
    "Генерал Гавс", "Белль", "Базз", "Эш", "Лола", "Фэнг", "Ева", "Отис", "Джанет", "Анджело",
    "Дамиан", "Старр Нова", "Болт"
]

# ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================
def get_user(user_id, username=None, first_name=None):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    
    if not user:
        # Создаем нового пользователя
        tag = f"#{random.randint(100000, 999999)}"
        reg_date = datetime.datetime.now().strftime("%Y-%m-%d")
        referral_code = f"ref_{user_id}"
        
        cursor.execute('''
            INSERT INTO users (user_id, username, first_name, registration_date, tag, referral_code)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, username or "Игрок", first_name or "Игрок", reg_date, tag, referral_code))
        
        # Даем стартового бойца
        cursor.execute('''
            INSERT INTO user_brawlers (user_id, brawler_name, trophies)
            VALUES (?, 'Шелли', 500)
        ''', (user_id,))
        
        conn.commit()
        cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        user = cursor.fetchone()
    
    conn.close()
    return user

def update_user_cups(user_id, amount):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET cups = cups + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

def update_user_gems(user_id, amount):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET gems = gems + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

def update_user_coins(user_id, amount):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET coins = coins + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

def get_user_brawlers(user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT brawler_name, trophies, primes FROM user_brawlers WHERE user_id = ?", (user_id,))
    brawlers = cursor.fetchall()
    conn.close()
    return {b[0]: {"trophies": b[1], "primes": b[2]} for b in brawlers}

def add_brawler(user_id, brawler_name, trophies=0):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR IGNORE INTO user_brawlers (user_id, brawler_name, trophies)
        VALUES (?, ?, ?)
    ''', (user_id, brawler_name, trophies))
    conn.commit()
    conn.close()

def has_brawler(user_id, brawler_name):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM user_brawlers WHERE user_id = ? AND brawler_name = ?", (user_id, brawler_name))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def add_prize(user_id, prize_type, prize_name):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    cursor.execute('''
        INSERT INTO user_prizes (user_id, prize_type, prize_name, date_received)
        VALUES (?, ?, ?, ?)
    ''', (user_id, prize_type, prize_name, date))
    conn.commit()
    conn.close()

def get_user_prizes(user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT prize_type, prize_name, date_received FROM user_prizes WHERE user_id = ? ORDER BY id DESC", (user_id,))
    prizes = cursor.fetchall()
    conn.close()
    return prizes

def get_top_users(limit=10):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT first_name, tag, cups FROM users ORDER BY cups DESC LIMIT ?", (limit,))
    top = cursor.fetchall()
    conn.close()
    return top

def get_user_rank(user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users WHERE cups > (SELECT cups FROM users WHERE user_id = ?)", (user_id,))
    rank = cursor.fetchone()[0] + 1
    conn.close()
    return rank

# ==================== ГЛАВНОЕ МЕНЮ ====================
def create_main_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    btn_play = types.InlineKeyboardButton("🎮 Играть", callback_data="menu_play")
    btn_brawlers = types.InlineKeyboardButton("🥷 Бойцы", callback_data="menu_brawlers")
    btn_rating = types.InlineKeyboardButton("🏆 Рейтинг", callback_data="menu_rating")
    btn_referral = types.InlineKeyboardButton("👥 Реферальная система", callback_data="menu_referral")
    btn_shop = types.InlineKeyboardButton("🛒 Магазин", callback_data="menu_shop")
    btn_profile = types.InlineKeyboardButton("👤 Профиль", callback_data="menu_profile")
    
    markup.add(btn_play, btn_brawlers)
    markup.add(btn_rating, btn_referral)
    markup.add(btn_shop, btn_profile)
    
    return markup

@bot.message_handler(commands=['start'])
def start_handler(message):
    user = get_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
    
    # Обработка реферальной ссылки
    args = message.text.split()
    if len(args) > 1 and args[1].startswith("ref_"):
        try:
            referrer_id = int(args[1].split("_")[1])
            if referrer_id != message.from_user.id:
                conn = sqlite3.connect(DB_NAME)
                cursor = conn.cursor()
                cursor.execute("SELECT 1 FROM referrals WHERE referrer_id = ? AND referred_id = ?", 
                              (referrer_id, message.from_user.id))
                if not cursor.fetchone():
                    cursor.execute("INSERT INTO referrals (referrer_id, referred_id, date) VALUES (?, ?, ?)",
                                  (referrer_id, message.from_user.id, datetime.datetime.now().strftime("%Y-%m-%d")))
                    # Награда рефереру
                    update_user_gems(referrer_id, 2)
                    bot.send_message(referrer_id, "🎉 Новый реферал! Получено +2 гема!")
                conn.commit()
                conn.close()
        except:
            pass
    
    welcome_text = (
        f"🎮 *Добро пожаловать в BrawlFi!*\n\n"
        f"Привет, {message.from_user.first_name}!\n"
        f"Твой тег: {user[7]}\n\n"
        f"Выбери действие в меню ниже:"
    )
    
    bot.send_message(
        message.chat.id, 
        welcome_text, 
        parse_mode="Markdown",
        reply_markup=create_main_menu()
    )

@bot.callback_query_handler(func=lambda call: call.data == "main_menu")
def back_to_main(call):
    bot.edit_message_text(
        "🎮 Главное меню BrawlFi",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=create_main_menu()
    )

# ==================== ИГРАТЬ ====================
@bot.callback_query_handler(func=lambda call: call.data == "menu_play")
def play_menu(call):
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    btn1 = types.InlineKeyboardButton("🥚 Поймай Чекушку", callback_data="game_checkushka")
    btn2 = types.InlineKeyboardButton("⚡ ШД+ (каждые 10 мин)", callback_data="game_sdplus")
    btn3 = types.InlineKeyboardButton("🏀 Баскетбол", callback_data="game_basketball")
    btn_back = types.InlineKeyboardButton("◀️ Назад", callback_data="main_menu")
    
    markup.add(btn1, btn2, btn3, btn_back)
    
    bot.edit_message_text(
        "🎮 *Выбери режим игры:*",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

# --- ПОЙМАЙ ЧЕКУШКУ ---
@bot.callback_query_handler(func=lambda call: call.data == "game_checkushka")
def game_checkushka(call):
    markup = types.InlineKeyboardMarkup(row_width=3)
    
    btn1 = types.InlineKeyboardButton("🥚 1", callback_data="checkushka_1")
    btn2 = types.InlineKeyboardButton("🥚 2", callback_data="checkushka_2")
    btn3 = types.InlineKeyboardButton("🥚 3", callback_data="checkushka_3")
    btn_back = types.InlineKeyboardButton("◀️ Назад", callback_data="menu_play")
    
    markup.add(btn1, btn2, btn3)
    markup.add(btn_back)
    
    bot.edit_message_text(
        "🥚 *Поймай Чекушку!*\n\n"
        "Выбери ячейку, в которой лежит чекушка.\n"
        "Победа: +6 кубков | Поражение: -3 кубка",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("checkushka_"))
def handle_checkushka(call):
    choice = int(call.data.split("_")[1])
    correct = random.randint(1, 3)
    
    user_id = call.from_user.id
    
    if choice == correct:
        update_user_cups(user_id, 6)
        result = "🎉 *Победа!* Чекушка найдена!\n+6 кубков"
    else:
        update_user_cups(user_id, -3)
        result = f"😢 *Промах!* Чекушка была в ячейке {correct}\n-3 кубка"
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔄 Играть снова", callback_data="game_checkushka"))
    markup.add(types.InlineKeyboardButton("◀️ В меню", callback_data="menu_play"))
    
    bot.edit_message_text(
        result,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

# --- ШД+ ---
sd_plus_lock = threading.Lock()
sd_plus_winner = None

@bot.callback_query_handler(func=lambda call: call.data == "game_sdplus")
def game_sdplus(call):
    user_id = call.from_user.id
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT registered_at FROM sd_plus_registrations WHERE user_id = ?", (user_id,))
    registered = cursor.fetchone()
    conn.close()
    
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    if registered:
        text = "✅ Ты уже зарегистрирован на ШД+!\n\n"
        text += "Жди 10 минут с момента регистрации.\n"
        text += "Рандомный игрок получит +12 кубков."
        
        btn_play = types.InlineKeyboardButton("🎲 Симулировать розыгрыш", callback_data="sdplus_draw")
        markup.add(btn_play)
    else:
        text = "⚡ *ШД+*\n\n"
        text += "Каждые 10 минут проходит розыгрыш.\n"
        text += "Зарегистрируйся и попробуй выиграть +12 кубков!"
        
        btn_reg = types.InlineKeyboardButton("📝 Зарегистрироваться", callback_data="sdplus_register")
        markup.add(btn_reg)
    
    btn_back = types.InlineKeyboardButton("◀️ Назад", callback_data="menu_play")
    markup.add(btn_back)
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "sdplus_register")
def sdplus_register(call):
    user_id = call.from_user.id
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO sd_plus_registrations (user_id, registered_at) VALUES (?, ?)",
                  (user_id, datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="game_sdplus"))
    
    bot.edit_message_text(
        "✅ Ты зарегистрирован на ШД+!\n\n"
        "Через 10 минут будет розыгрыш.\n"
        "Удачи!",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "sdplus_draw")
def sdplus_draw(call):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM sd_plus_registrations")
    registered = [row[0] for row in cursor.fetchall()]
    conn.close()
    
    if not registered:
        bot.answer_callback_query(call.id, "Никто не зарегистрирован!")
        return
    
    winner = random.choice(registered)
    update_user_cups(winner, 12)
    
    # Очищаем регистрацию
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM sd_plus_registrations")
    conn.commit()
    conn.close()
    
    text = f"🎉 *Розыгрыш ШД+ завершён!*\n\n"
    text += f"Победитель: {winner}\n"
    text += f"Получено: +12 кубков!"
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ В меню", callback_data="menu_play"))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

# --- БАСКЕТБОЛ ---
@bot.callback_query_handler(func=lambda call: call.data == "game_basketball")
def game_basketball(call):
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    btn_hit = types.InlineKeyboardButton("🏀 Попал", callback_data="basket_hit")
    btn_miss = types.InlineKeyboardButton("🏀 Мимо", callback_data="basket_miss")
    btn_back = types.InlineKeyboardButton("◀️ Назад", callback_data="menu_play")
    
    markup.add(btn_hit, btn_miss, btn_back)
    
    bot.edit_message_text(
        "🏀 *Баскетбол*\n\n"
        "Сделай ставку:\n"
        "Попал → +3 кубка\n"
        "Мимо → -2 кубка",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("basket_"))
def handle_basketball(call):
    user_id = call.from_user.id
    action = call.data.split("_")[1]
    
    # Симуляция броска
    bot.edit_message_text(
        "🏀 Бросок...",
        call.message.chat.id,
        call.message.message_id
    )
    
    time.sleep(1.5)
    
    # Решаем результат (можно сделать более честным)
    hit = random.choice([True, False])
    
    if action == "hit":
        if hit:
            update_user_cups(user_id, 3)
            result = "🏀 *ПОПАЛ!* Отличный бросок!\n+3 кубка"
        else:
            update_user_cups(user_id, -2)
            result = "🏀 *МИМО!* Не повезло...\n-2 кубка"
    else:
        if not hit:
            update_user_cups(user_id, 3)
            result = "🏀 *МИМО!* Угадал правильно!\n+3 кубка"
        else:
            update_user_cups(user_id, -2)
            result = "🏀 *ПОПАЛ!* Но ты поставил мимо...\n-2 кубка"
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔄 Играть снова", callback_data="game_basketball"))
    markup.add(types.InlineKeyboardButton("◀️ В меню", callback_data="menu_play"))
    
    bot.edit_message_text(
        result,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

# ==================== БОЙЦЫ ====================
BRAWLERS_PER_PAGE = 8

@bot.callback_query_handler(func=lambda call: call.data == "menu_brawlers")
def brawlers_menu(call, page=0):
    user_id = call.from_user.id
    owned = get_user_brawlers(user_id)
    
    start = page * BRAWLERS_PER_PAGE
    end = start + BRAWLERS_PER_PAGE
    page_brawlers = ALL_BRAWLERS[start:end]
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    for brawler in page_brawlers:
        if brawler in owned:
            emoji = "🟢"
            data = f"brawler_info_{brawler}"
        else:
            emoji = "🔴"
            data = f"brawler_buy_{brawler}"
        
        btn = types.InlineKeyboardButton(f"{emoji} {brawler}", callback_data=data)
        markup.add(btn)
    
    # Пагинация
    nav_buttons = []
    if page > 0:
        nav_buttons.append(types.InlineKeyboardButton("◀️", callback_data=f"brawlers_page_{page-1}"))
    if end < len(ALL_BRAWLERS):
        nav_buttons.append(types.InlineKeyboardButton("▶️", callback_data=f"brawlers_page_{page+1}"))
    
    if nav_buttons:
        markup.add(*nav_buttons)
    
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="main_menu"))
    
    total_pages = (len(ALL_BRAWLERS) + BRAWLERS_PER_PAGE - 1) // BRAWLERS_PER_PAGE
    
    bot.edit_message_text(
        f"🥷 *Бойцы* (Страница {page+1}/{total_pages})\n\n"
        f"🟢 — есть у тебя   🔴 — нет у тебя",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("brawlers_page_"))
def brawlers_page(call):
    page = int(call.data.split("_")[2])
    brawlers_menu(call, page)

@bot.callback_query_handler(func=lambda call: call.data.startswith("brawler_info_"))
def brawler_info(call):
    brawler_name = call.data.split("_", 2)[2]
    user_id = call.from_user.id
    owned = get_user_brawlers(user_id)
    
    data = owned.get(brawler_name, {"trophies": 0, "primes": 0})
    
    text = (
        f"🥷 *{brawler_name}*\n\n"
        f"🏆 Кубки: {data['trophies']}\n"
        f"⭐ Праймы: {data['primes']}\n\n"
    )
    
    # Система праймов
    if data['trophies'] >= 3000:
        text += "🔥 *3 Прайм* (Макс)"
    elif data['trophies'] >= 2000:
        text += "🔥 *2 Прайм*"
    elif data['trophies'] >= 1000:
        text += "🔥 *1 Прайм*"
    else:
        text += "Праймы: 0"
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ Назад к бойцам", callback_data="menu_brawlers"))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("brawler_buy_"))
def brawler_buy(call):
    brawler_name = call.data.split("_", 2)[2]
    user_id = call.from_user.id
    
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    price = random.randint(80, 250)  # Цена в гемах
    
    btn_buy = types.InlineKeyboardButton(f"💎 Купить за {price} гемов", callback_data=f"confirm_buy_{brawler_name}_{price}")
    btn_back = types.InlineKeyboardButton("◀️ Назад", callback_data="menu_brawlers")
    
    markup.add(btn_buy, btn_back)
    
    bot.edit_message_text(
        f"🥷 *{brawler_name}*\n\n"
        f"Цена: {price} гемов\n\n"
        f"Хочешь купить этого бойца?",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("confirm_buy_"))
def confirm_buy_brawler(call):
    parts = call.data.split("_")
    brawler_name = parts[2]
    price = int(parts[3])
    user_id = call.from_user.id
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT gems FROM users WHERE user_id = ?", (user_id,))
    gems = cursor.fetchone()[0]
    
    if gems >= price:
        cursor.execute("UPDATE users SET gems = gems - ? WHERE user_id = ?", (price, user_id))
        add_brawler(user_id, brawler_name, random.randint(100, 800))
        add_prize(user_id, "Боец", brawler_name)
        conn.commit()
        
        text = f"✅ Ты купил *{brawler_name}* за {price} гемов!"
    else:
        text = "❌ Недостаточно гемов!"
    
    conn.close()
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ К бойцам", callback_data="menu_brawlers"))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

# ==================== РЕЙТИНГ ====================
@bot.callback_query_handler(func=lambda call: call.data == "menu_rating")
def rating_menu(call):
    user_id = call.from_user.id
    top = get_top_users(10)
    rank = get_user_rank(user_id)
    
    text = "🏆 *Топ мира BrawlFi*\n\n"
    
    for i, (name, tag, cups) in enumerate(top, 1):
        text += f"{i}. {name} ({tag}) — {cups} кубков\n"
    
    text += f"\nТвоё место: {rank}"
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="main_menu"))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

# ==================== РЕФЕРАЛЬНАЯ СИСТЕМА ====================
@bot.callback_query_handler(func=lambda call: call.data == "menu_referral")
def referral_menu(call):
    user_id = call.from_user.id
    user = get_user(user_id)
    
    ref_link = f"https://t.me/{bot.get_me().username}?start=ref_{user_id}"
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM referrals WHERE referrer_id = ?", (user_id,))
    ref_count = cursor.fetchone()[0]
    conn.close()
    
    text = (
        f"👥 *Реферальная система*\n\n"
        f"За каждого приглашённого друга — +2 гема!\n\n"
        f"Твоя реферальная ссылка:\n`{ref_link}`\n\n"
        f"Приглашено друзей: {ref_count}"
    )
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("📤 Поделиться ссылкой", url=f"https://t.me/share/url?url={ref_link}"))
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="main_menu"))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

# ==================== МАГАЗИН ====================
@bot.callback_query_handler(func=lambda call: call.data == "menu_shop")
def shop_menu(call):
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    btn_boxes = types.InlineKeyboardButton("📦 Ящики", callback_data="shop_boxes")
    btn_gems = types.InlineKeyboardButton("💎 Купить гемы", callback_data="shop_gems")
    btn_exchange = types.InlineKeyboardButton("🔄 Обмен гемов", callback_data="shop_exchange")
    btn_promos = types.InlineKeyboardButton("🎁 Акции", callback_data="shop_promos")
    btn_back = types.InlineKeyboardButton("◀️ Назад", callback_data="main_menu")
    
    markup.add(btn_boxes, btn_gems, btn_exchange, btn_promos, btn_back)
    
    bot.edit_message_text(
        "🛒 *Магазин BrawlFi*",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

# --- ЯЩИКИ ---
@bot.callback_query_handler(func=lambda call: call.data == "shop_boxes")
def shop_boxes(call):
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    btn1 = types.InlineKeyboardButton("📦 Обычный ящик — 10 гемов", callback_data="buy_box_normal")
    btn2 = types.InlineKeyboardButton("📦 Большой ящик — 30 гемов", callback_data="buy_box_big")
    btn3 = types.InlineKeyboardButton("📦 Мегаящик — 50 гемов", callback_data="buy_box_mega")
    btn_back = types.InlineKeyboardButton("◀️ Назад", callback_data="menu_shop")
    
    markup.add(btn1, btn2, btn3, btn_back)
    
    bot.edit_message_text(
        "📦 *Ящики*\n\nВыбери ящик для покупки:",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("buy_box_"))
def buy_box(call):
    box_type = call.data.split("_")[2]
    user_id = call.from_user.id
    
    prices = {"normal": 10, "big": 30, "mega": 50}
    names = {"normal": "Обычный ящик", "big": "Большой ящик", "mega": "Мегаящик"}
    
    price = prices[box_type]
    name = names[box_type]
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT gems FROM users WHERE user_id = ?", (user_id,))
    gems = cursor.fetchone()[0]
    
    if gems >= price:
        cursor.execute("UPDATE users SET gems = gems - ? WHERE user_id = ?", (price, user_id))
        add_prize(user_id, "Ящик", name)
        
        # Случайный приз из ящика
        prize = random.choice(["Боец", "Гемы", "Монеты", "Прайм"])
        if prize == "Боец":
            brawler = random.choice(ALL_BRAWLERS)
            if not has_brawler(user_id, brawler):
                add_brawler(user_id, brawler, random.randint(200, 1200))
                add_prize(user_id, "Боец", brawler)
        
        conn.commit()
        text = f"✅ Куплен *{name}*!\n\nПолучен приз: {prize}"
    else:
        text = "❌ Недостаточно гемов!"
    
    conn.close()
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ В магазин", callback_data="menu_shop"))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

# --- КУПИТЬ ГЕМЫ ---
@bot.callback_query_handler(func=lambda call: call.data == "shop_gems")
def shop_gems(call):
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    btn1 = types.InlineKeyboardButton("💎 30 гемов — 15 ⭐", callback_data="buy_gems_30_15")
    btn_back = types.InlineKeyboardButton("◀️ Назад", callback_data="menu_shop")
    
    markup.add(btn1, btn_back)
    
    bot.edit_message_text(
        "💎 *Покупка гемов за звёзды*\n\n"
        "30 гемов — 15 ⭐",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("buy_gems_"))
def buy_gems(call):
    user_id = call.from_user.id
    parts = call.data.split("_")
    gems = int(parts[2])
    stars = int(parts[3])
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT stars FROM users WHERE user_id = ?", (user_id,))
    user_stars = cursor.fetchone()[0]
    
    if user_stars >= stars:
        cursor.execute("UPDATE users SET stars = stars - ?, gems = gems + ? WHERE user_id = ?", 
                      (stars, gems, user_id))
        conn.commit()
        text = f"✅ Куплено {gems} гемов за {stars} ⭐"
    else:
        text = "❌ Недостаточно звёзд!"
    
    conn.close()
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ В магазин", callback_data="menu_shop"))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup
    )

# --- ОБМЕН ГЕМОВ ---
@bot.callback_query_handler(func=lambda call: call.data == "shop_exchange")
def shop_exchange(call):
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    exchanges = [
        ("30 гемов → 300 монет", "exchange_30_300"),
        ("80 гемов → 880 монет", "exchange_80_880"),
        ("170 гемов → 2040 монет", "exchange_170_2040"),
        ("360 гемов → 4680 монет", "exchange_360_4680"),
    ]
    
    for text, data in exchanges:
        btn = types.InlineKeyboardButton(text, callback_data=data)
        markup.add(btn)
    
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="menu_shop"))
    
    bot.edit_message_text(
        "🔄 *Обмен гемов на монеты*",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("exchange_"))
def do_exchange(call):
    user_id = call.from_user.id
    parts = call.data.split("_")
    gems = int(parts[1])
    coins = int(parts[2])
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT gems FROM users WHERE user_id = ?", (user_id,))
    user_gems = cursor.fetchone()[0]
    
    if user_gems >= gems:
        cursor.execute("UPDATE users SET gems = gems - ?, coins = coins + ? WHERE user_id = ?", 
                      (gems, coins, user_id))
        conn.commit()
        text = f"✅ Обменено {gems} гемов на {coins} монет!"
    else:
        text = "❌ Недостаточно гемов!"
    
    conn.close()
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ В магазин", callback_data="menu_shop"))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup
    )

# --- АКЦИИ ---
@bot.callback_query_handler(func=lambda call: call.data == "shop_promos")
def shop_promos(call):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT title, description FROM shop_promotions WHERE active = 1")
    promos = cursor.fetchall()
    conn.close()
    
    text = "🎁 *Текущие акции*\n\n"
    
    if promos:
        for title, desc in promos:
            text += f"• {title}\n  {desc}\n\n"
    else:
        text += "Активных акций нет.\n"
        text += "Админы могут создавать акции в админ-панели."
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="menu_shop"))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

# ==================== ПРОФИЛЬ ====================
@bot.callback_query_handler(func=lambda call: call.data == "menu_profile")
def profile_menu(call):
    user_id = call.from_user.id
    user = get_user(user_id)
    
    owned_brawlers = get_user_brawlers(user_id)
    prizes = get_user_prizes(user_id)
    rank = get_user_rank(user_id)
    
    text = (
        f"👤 *Твой профиль*\n\n"
        f"Имя: {user[2]}\n"
        f"Тег: {user[7]}\n"
        f"Дата регистрации: {user[6]}\n\n"
        f"🏆 Кубки: {user[3]}\n"
        f"Место в топе: {rank}\n\n"
        f"💎 Гемы: {user[4]}\n"
        f"🪙 Монеты: {user[5]}\n"
        f"⭐ Звёзды: {user[8] if len(user) > 8 else 0}\n\n"
        f"🥷 Бойцов: {len(owned_brawlers)}\n"
    )
    
    if prizes:
        text += "\n📦 *Полученные призы:*\n"
        for p_type, p_name, date in prizes[:5]:
            text += f"• {p_name} ({p_type}) — {date}\n"
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="main_menu"))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=markup
    )

# ==================== АДМИН ПАНЕЛЬ ====================
def is_admin(user_id):
    return user_id in ADMINS

@bot.message_handler(commands=['admin'])
def admin_panel(message):
    if not is_admin(message.from_user.id):
        bot.reply_to(message, "❌ Доступ запрещён")
        return
    
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    btn1 = types.InlineKeyboardButton("➕ Выдать кубки", callback_data="admin_give_cups")
    btn2 = types.InlineKeyboardButton("🔄 Обнулить пользователя", callback_data="admin_reset_user")
    btn3 = types.InlineKeyboardButton("🎁 Создать акцию", callback_data="admin_create_promo")
    btn_back = types.InlineKeyboardButton("◀️ Выйти", callback_data="main_menu")
    
    markup.add(btn1, btn2, btn3, btn_back)
    
    bot.send_message(
        message.chat.id,
        "🛠 *Админ-панель BrawlFi*",
        parse_mode="Markdown",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("admin_"))
def admin_actions(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "Нет доступа")
        return
    
    if call.data == "admin_give_cups":
        msg = bot.send_message(call.message.chat.id, "Введите ID пользователя и количество кубков через пробел:")
        bot.register_next_step_handler(msg, process_give_cups)
    
    elif call.data == "admin_reset_user":
        msg = bot.send_message(call.message.chat.id, "Введите ID пользователя для обнуления:")
        bot.register_next_step_handler(msg, process_reset_user)
    
    elif call.data == "admin_create_promo":
        msg = bot.send_message(call.message.chat.id, "Введите название акции и описание через | :")
        bot.register_next_step_handler(msg, process_create_promo)

def process_give_cups(message):
    try:
        parts = message.text.split()
        user_id = int(parts[0])
        amount = int(parts[1])
        update_user_cups(user_id, amount)
        bot.send_message(message.chat.id, f"✅ Выдано {amount} кубков пользователю {user_id}")
    except:
        bot.send_message(message.chat.id, "❌ Ошибка формата")

def process_reset_user(message):
    try:
        user_id = int(message.text)
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
        cursor.execute("DELETE FROM user_brawlers WHERE user_id = ?", (user_id,))
        cursor.execute("DELETE FROM user_prizes WHERE user_id = ?", (user_id,))
        conn.commit()
        conn.close()
        bot.send_message(message.chat.id, f"✅ Пользователь {user_id} обнулён")
    except:
        bot.send_message(message.chat.id, "❌ Ошибка")

def process_create_promo(message):
    try:
        title, desc = message.text.split("|", 1)
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO shop_promotions (title, description) VALUES (?, ?)", (title.strip(), desc.strip()))
        conn.commit()
        conn.close()
        bot.send_message(message.chat.id, "✅ Акция создана!")
    except:
        bot.send_message(message.chat.id, "❌ Ошибка формата (название | описание)")

# ==================== ЗАПУСК БОТА (СТАБИЛЬНЫЙ) ====================
if __name__ == "__main__":
    print("🚀 BrawlFi бот запущен!")
    print("✅ Замени TOKEN и ADMINS в начале файла при необходимости\n")
    
    while True:
        try:
            bot.polling(
                none_stop=True, 
                timeout=60, 
                long_polling_timeout=60,
                skip_pending=True
            )
        except Exception as e:
            print(f"⚠️ Ошибка подключения: {e}")
            print("🔄 Переподключение через 5 секунд...")
            time.sleep(5)