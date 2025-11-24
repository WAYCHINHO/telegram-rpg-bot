from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)
import asyncio
import sys
import os
import random

# ВСТАВЬ СВОЙ ТОКЕН СЮДА
BOT_TOKEN = BOT_TOKEN = "8284038639:AAEgC-k04oWCg_nCl7KF9hoDuGL6iiXqcJo"


# ---------- КОНФИГ ЗВУКОВ ----------

SOUNDS = {
    "start": "beg.mp3",
    "rustle": "shelest.mp3",
    "monster": "monster.mp3",
    "attack": "udar.mp3",
    "def": "zashita.mp3",
    "win": "pobeda.mp3",
    "death": "smert.mp3",
}

# ---------- СПРАВОЧНИКИ ----------

NATIONS = {
    "Русский": "🇷🇺",
    "Казах": "🇰🇿",
    "Турок": "🇹🇷",
    "Кыргыз": "🇰🇬",
    "Узбек": "🇺🇿",
    "Азербайджанец": "🇦🇿",
    "Араб": "🇦🇪",
    "Белорус": "🇧🇾",
    "Грузин": "🇬🇪",
    "Таджик": "🇹🇯",
    "Армянин": "🇦🇲",
    "Ингуш": "⚪",
    "Чеченец": "⚪",
}

WEAPONS = {
    "Кинжал ассасина": {"emoji": "🗡", "attack": 14, "crit_bonus": 0.05},
    "Меч героя": {"emoji": "⚔️", "attack": 18, "crit_bonus": 0.0},
    "Боевой топор варвара": {"emoji": "🪓", "attack": 22, "crit_bonus": -0.05},
    "Лук охотника": {"emoji": "🏹", "attack": 16, "crit_bonus": 0.1},
    "Магический посох": {"emoji": "🔥", "attack": 15, "crit_bonus": 0.15},
}

CLASSES = {
    "Разведчик": {"emoji": "🐺", "hp_bonus": 0, "evade": 0.1, "def_bonus": 0},
    "Паладин": {"emoji": "🛡", "hp_bonus": 20, "evade": 0.0, "def_bonus": 3},
    "Ассасин теней": {"emoji": "👤", "hp_bonus": -5, "evade": 0.15, "crit_bonus": 0.1},
    "Воин": {"emoji": "⚔️", "hp_bonus": 10, "evade": 0.05, "def_bonus": 1},
}

# Локации и монстры
LOCATIONS = {
    "🌲 Лес духов": {
        "desc": "Туман стелется по земле, деревья шепчут…",
        "monster": {
            "name": "Волк Тени",
            "emoji": "🐺",
            "hp": 50,
            "attack_min": 8,
            "attack_max": 14,
        },
    },
    "⚰ Катакомбы": {
        "desc": "Сырость и запах древних костей вокруг…",
        "monster": {
            "name": "Костяной Страж",
            "emoji": "💀",
            "hp": 60,
            "attack_min": 9,
            "attack_max": 15,
        },
    },
    "🔥 Пепельная пустыня": {
        "desc": "Песок обжигает ноги, воздух мерцает от жары…",
        "monster": {
            "name": "Огненный Элементаль",
            "emoji": "🔥",
            "hp": 65,
            "attack_min": 10,
            "attack_max": 17,
        },
    },
    "⛰ Горный перевал": {
        "desc": "Холодный ветер воет, над головой кружат птицы…",
        "monster": {
            "name": "Каменная Гарпия",
            "emoji": "🦅",
            "hp": 55,
            "attack_min": 9,
            "attack_max": 16,
        },
    },
}

# БОСС
BOSS = {
    "name": "Песчаный Скорпион",
    "emoji": "🦂",
    "hp": 110,
    "attack_min": 12,
    "attack_max": 20,
    "poison_chance": 0.3,  # шанс наложить яд
    "double_attack_chance": 0.3,
    "poison_damage": 10,
}

# ---------- ХРАНЕНИЕ СОСТОЯНИЙ ----------

# user_state[user_id] = {
#     "hero": {...},
#     "enemy": {...},
#     "stage": str,
#     "poison": bool,
# }

user_state = {}


# ---------- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ----------

async def play_sound(message, sound_name: str):
    """Отправка звука по ключу из SOUNDS."""
    filename = SOUNDS.get(sound_name)
    if not filename:
        return
    if not os.path.exists(filename):
        print(f"Файл звука не найден: {filename}")
        return
    try:
        with open(filename, "rb") as f:
            await message.reply_audio(audio=f)
    except Exception as e:
        print(f"Ошибка отправки звука {filename}: {e}")


def create_hero(nation: str, weapon_name: str, class_name: str):
    """Создание героя на основе выбора."""
    base_hp = 80
    base_attack = WEAPONS[weapon_name]["attack"]
    base_def = 0

    # бонусы от класса
    cls = CLASSES[class_name]
    hp_bonus = cls.get("hp_bonus", 0)
    def_bonus = cls.get("def_bonus", 0)
    crit_bonus_class = cls.get("crit_bonus", 0.0)

    max_hp = base_hp + hp_bonus
    hero = {
        "nation": nation,
        "weapon": weapon_name,
        "class": class_name,
        "hp": max_hp,
        "max_hp": max_hp,
        "base_attack": base_attack,
        "defense": base_def + def_bonus,
        "level": 1,
        "xp": 0,
        "crit_bonus": WEAPONS[weapon_name]["crit_bonus"] + crit_bonus_class,
        "evade": cls.get("evade", 0.0),
    }
    return hero


def create_enemy_from_location(location_name: str):
    loc = LOCATIONS[location_name]
    m = loc["monster"]
    return {
        "name": m["name"],
        "emoji": m["emoji"],
        "hp": m["hp"],
        "max_hp": m["hp"],
        "attack_min": m["attack_min"],
        "attack_max": m["attack_max"],
        "type": "normal",
    }


def create_boss():
    return {
        "name": BOSS["name"],
        "emoji": BOSS["emoji"],
        "hp": BOSS["hp"],
        "max_hp": BOSS["hp"],
        "attack_min": BOSS["attack_min"],
        "attack_max": BOSS["attack_max"],
        "type": "boss",
    }


def hero_attack_damage(hero: dict):
    """Считаем урон героя (с шансом крита/промаха)."""
    base = hero["base_attack"]
    miss_chance = 0.1
    crit_chance = 0.2 + hero.get("crit_bonus", 0.0)

    r = random.random()
    if r < miss_chance:
        return 0, False, False  # (dmg, crit, miss)
    if r > 1 - crit_chance:
        dmg = int(base * random.uniform(1.8, 2.2))
        return dmg, True, False
    # обычный удар
    dmg = int(base * random.uniform(0.8, 1.2))
    return dmg, False, False


def enemy_attack_damage(hero: dict, enemy: dict):
    """Урон врага с учётом уклонения героя."""
    evade = hero.get("evade", 0.0)
    if random.random() < evade:
        return 0, True  # уклонение

    dmg = random.randint(enemy["attack_min"], enemy["attack_max"])
    # учёт защиты
    dmg = max(0, dmg - hero.get("defense", 0))
    return dmg, False


def add_xp(hero: dict, amount: int):
    hero["xp"] += amount
    # простая система уровней: каждые 50 XP новый уровень
    while hero["xp"] >= hero["level"] * 50:
        hero["xp"] -= hero["level"] * 50
        hero["level"] += 1
        hero["max_hp"] += 10
        hero["hp"] = hero["max_hp"]
        hero["base_attack"] += 2


def hero_stats_text(hero: dict):
    return (
        f"👤 <b>Герой</b>\n"
        f"🌍 {NATIONS[hero['nation']]} {hero['nation']}\n"
        f"🛡 Класс: {CLASSES[hero['class']]['emoji']} {hero['class']}\n"
        f"🗡 Оружие: {WEAPONS[hero['weapon']]['emoji']} {hero['weapon']}\n"
        f"❤️ HP: {hero['hp']}/{hero['max_hp']}\n"
        f"⭐ LVL: {hero['level']}  ✨ XP: {hero['xp']}\n"
    )


def enemy_stats_text(enemy: dict):
    return (
        f"{enemy['emoji']} <b>{enemy['name']}</b>\n"
        f"💚 HP врага: {enemy['hp']}/{enemy['max_hp']}\n"
    )


# ---------- ОБРАБОТЧИКИ ----------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Старт: выбор национальности."""
    user_id = update.effective_user.id
    user_state[user_id] = {"stage": "choose_nation"}

    text = (
        "🌈✨⚔️ <b>Добро пожаловать, странник!</b>\n\n"
        "Ты стоишь у входа в древний храм…\n"
        "Ветер шепчет твоё имя.\n"
        "Тьма смотрит на тебя из глубины…\n\n"
        "👇 <b>Сначала выбери свою национальность:</b>"
    )

    keyboard = [
        [InlineKeyboardButton(f"{flag} {nation}", callback_data=f"nation:{nation}")]
        for nation, flag in NATIONS.items()
    ]

    msg = await update.message.reply_text(
        text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard)
    )
    await play_sound(msg, "start")


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data.split(":")

    user_id = query.from_user.id
    st = user_state.get(user_id, {})
    stage = st.get("stage")

    # ---------- ВЫБОР НАЦИИ ----------
    if data[0] == "nation":
        nation = data[1]
        st["nation"] = nation
        st["stage"] = "choose_weapon"
        user_state[user_id] = st

        kb = [
            [
                InlineKeyboardButton(
                    f"{info['emoji']} {weapon}", callback_data=f"weapon:{weapon}"
                )
            ]
            for weapon, info in WEAPONS.items()
        ]

        await query.edit_message_text(
            f"🌍 Ты выбрал: {NATIONS[nation]} <b>{nation}</b>\n\n"
            "⚔️ Теперь выбери своё <b>оружие</b>:",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(kb),
        )
        await play_sound(query.message, "rustle")
        return

    # ---------- ВЫБОР ОРУЖИЯ ----------
    if data[0] == "weapon" and stage == "choose_weapon":
        weapon = data[1]
        st["weapon"] = weapon
        st["stage"] = "choose_class"
        user_state[user_id] = st

        kb = [
            [
                InlineKeyboardButton(
                    f"{info['emoji']} {cls_name}", callback_data=f"class:{cls_name}"
                )
            ]
            for cls_name, info in CLASSES.items()
        ]

        await query.edit_message_text(
            f"🗡 Оружие выбрано: {WEAPONS[weapon]['emoji']} <b>{weapon}</b>\n\n"
            "🛡 Теперь выбери свой <b>класс</b>:",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(kb),
        )
        await play_sound(query.message, "rustle")
        return

    # ---------- ВЫБОР КЛАССА ----------
    if data[0] == "class" and stage == "choose_class":
        cls_name = data[1]
        st["class"] = cls_name
        # создаём героя
        hero = create_hero(st["nation"], st["weapon"], cls_name)
        st["hero"] = hero
        st["stage"] = "choose_location"
        st["boss_unlocked"] = False
        st["poisoned"] = False
        user_state[user_id] = st

        kb = [
            [InlineKeyboardButton(loc_name, callback_data=f"loc:{loc_name}")]
            for loc_name in LOCATIONS.keys()
        ]

        await query.edit_message_text(
            "✨ <b>Герой создан!</b>\n\n"
            + hero_stats_text(hero)
            + "\n🏞 Теперь выбери <b>локацию</b>, куда отправишься:",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(kb),
        )
        await play_sound(query.message, "rustle")
        return

    # ---------- ВЫБОР ЛОКАЦИИ ----------
    if data[0] == "loc" and stage == "choose_location":
        loc_name = ":".join(data[1:])  # на всякий случай
        if loc_name not in LOCATIONS:
            return

        enemy = create_enemy_from_location(loc_name)
        st["enemy"] = enemy
        st["stage"] = "fight_normal"
        user_state[user_id] = st

        loc_desc = LOCATIONS[loc_name]["desc"]

        kb = [
            [
                InlineKeyboardButton("⚔️ Атаковать", callback_data="fight:attack"),
                InlineKeyboardButton("🛡 Защититься", callback_data="fight:def"),
            ],
            [InlineKeyboardButton("🏃‍♂️ Убежать", callback_data="fight:run")],
        ]

        text = (
            f"🏞 <b>{loc_name}</b>\n"
            f"{loc_desc}\n\n"
            f"{enemy_stats_text(enemy)}\n"
            "👀 Из тени выступает монстр…\n\n"
            "💥 <b>Твои действия?</b>"
        )

        await query.edit_message_text(
            text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb)
        )
        await play_sound(query.message, "monster")
        return

    # ---------- БОЙ С Обычным МОНСТРОМ ----------
    if data[0] == "fight" and stage == "fight_normal":
        action = data[1]
        hero = st["hero"]
        enemy = st["enemy"]

        log_lines = []

        # каждый ход — возможно действие яда (если когда-то добавим для обычных)
        # пока яд только у босса, у нормального монстра не используется

        if action == "attack":
            dmg, is_crit, is_miss = hero_attack_damage(hero)
            if is_miss or dmg == 0:
                log_lines.append("😵‍💫 Ты промахнулся!")
            elif is_crit:
                log_lines.append(f"💥 <b>Критический удар!</b> Ты наносишь {dmg} урона!")
            else:
                log_lines.append(f"⚔️ Ты наносишь {dmg} урона.")
            enemy["hp"] = max(0, enemy["hp"] - dmg)
            await play_sound(query.message, "attack")

        elif action == "def":
            log_lines.append("🛡 Ты готовишься к удару и концентрируешься.")
            hero["defense"] += 2
            await play_sound(query.message, "def")

        elif action == "run":
            # побег из боя
            st["stage"] = "choose_location"
            user_state[user_id] = st
            kb = [
                [InlineKeyboardButton(loc_name, callback_data=f"loc:{loc_name}")]
                for loc_name in LOCATIONS.keys()
            ]
            await query.edit_message_text(
                "🏃‍♂️ Ты отступаешь, сохраняя жизнь.\n\n"
                + hero_stats_text(hero)
                + "\nВыбери новую локацию:",
                parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup(kb),
            )
            await play_sound(query.message, "rustle")
            return
        else:
            return

        # проверяем, жив ли монстр
        if enemy["hp"] <= 0:
            log_lines.append("✨ Монстр рухнул на землю. Ты победил!")
            await play_sound(query.message, "win")

            # даём опыт и шанс на сундук
            add_xp(hero, 40)
            st["hero"] = hero
            st["stage"] = "after_normal"
            user_state[user_id] = st

            # шанс сундука
            chest_chance = 0.5
            if random.random() < chest_chance:
                kb = [
                    [
                        InlineKeyboardButton(
                            "🎁 Открыть сундук", callback_data="chest:open"
                        )
                    ],
                    [
                        InlineKeyboardButton(
                            "➡ Пройти дальше", callback_data="chest:skip"
                        )
                    ],
                ]
                text = (
                    "\n".join(log_lines)
                    + "\n\n🎁 Рядом появляется странный сундук.\n"
                    "Что сделаешь?"
                    "\n\n"
                    + hero_stats_text(hero)
                )
                await query.edit_message_text(
                    text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb)
                )
            else:
                # без сундука — сразу переход
                kb = [[InlineKeyboardButton("➡ Дальше", callback_data="after:next")]]
                text = (
                    "\n".join(log_lines)
                    + "\n\n"
                    "Путь вперёд открыт.\n"
                    + hero_stats_text(hero)
                )
                await query.edit_message_text(
                    text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb)
                )
            return

        # если монстр жив — он атакует
        dmg_enemy, evaded = enemy_attack_damage(hero, enemy)
        if evaded or dmg_enemy == 0:
            log_lines.append("💨 Ты уклоняешься от удара!")
        else:
            hero["hp"] = max(0, hero["hp"] - dmg_enemy)
            log_lines.append(
                f"{enemy['emoji']} {enemy['name']} наносит тебе {dmg_enemy} урона!"
            )

        # сбрасываем временный бонус защиты после хода
        hero["defense"] = max(0, hero.get("defense", 0) - 1)
        st["hero"] = hero
        st["enemy"] = enemy
        user_state[user_id] = st

        # проверяем смерть героя
        if hero["hp"] <= 0:
            await play_sound(query.message, "death")
            await query.edit_message_text(
                "\n".join(log_lines)
                + "\n\n💀 <b>Ты пал в бою.</b>\n"
                "Но храм будет ждать тебя снова…",
                parse_mode="HTML",
            )
            return

        # продолжаем бой
        kb = [
            [
                InlineKeyboardButton("⚔️ Атаковать", callback_data="fight:attack"),
                InlineKeyboardButton("🛡 Защититься", callback_data="fight:def"),
            ],
            [InlineKeyboardButton("🏃‍♂️ Убежать", callback_data="fight:run")],
        ]

        text = (
            "\n".join(log_lines)
            + "\n\n"
            + hero_stats_text(hero)
            + "\n"
            + enemy_stats_text(enemy)
            + "\n💥 Бой продолжается!"
        )

        await query.edit_message_text(
            text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb)
        )
        return

    # ---------- СУНДУК ----------
    if data[0] == "chest" and st.get("stage") == "after_normal":
        hero = st["hero"]
        if data[1] == "open":
            # даём рандомный бонус
            bonus = random.choice(["hp", "attack", "crit"])
            if bonus == "hp":
                hero["max_hp"] += 10
                hero["hp"] = hero["max_hp"]
                bonus_text = "💖 Ты находишь эликсир жизни! HP увеличено."
            elif bonus == "attack":
                hero["base_attack"] += 3
                bonus_text = "💥 Ты находишь древний клинок! Урон увеличен."
            else:
                hero["crit_bonus"] += 0.05
                bonus_text = "✨ Ты находишь амулет удачи! Шанс крита увеличен."

            st["hero"] = hero
            user_state[user_id] = st
            await play_sound(query.message, "win")
            extra = bonus_text
        else:
            extra = "Ты оставляешь сундук нетронутым."

        # после сундука — проверяем, можно ли идти к боссу
        st["stage"] = "after_chest"
        user_state[user_id] = st
        kb = [
            [InlineKeyboardButton("⚔️ К боссу", callback_data="boss:go")],
            [
                InlineKeyboardButton(
                    "🏞 Ещё походить по локациям", callback_data="after:explore"
                )
            ],
        ]

        await query.edit_message_text(
            f"{extra}\n\n"
            "Ты чувствуешь, как силы растут внутри…\n"
            "Где-то впереди скрывается <b>Песчаный Скорпион</b>.\n\n"
            "Что дальше?",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(kb),
        )
        return

    # ---------- ПОСЛЕ БОЯ (без сундука) ----------
    if data[0] == "after":
        hero = st["hero"]
        if data[1] == "next":
            # выбор: босс или ещё локации
            st["stage"] = "after_chest"
            user_state[user_id] = st
            kb = [
                [InlineKeyboardButton("⚔️ К боссу", callback_data="boss:go")],
                [
                    InlineKeyboardButton(
                        "🏞 Ещё походить по локациям", callback_data="after:explore"
                    )
                ],
            ]
            await query.edit_message_text(
                "Ты чувствуешь, что стал сильнее.\n"
                "Где-то впереди чувствуется ярость Песчаного Скорпиона…\n\n"
                "Что дальше?",
                parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup(kb),
            )
            return

        if data[1] == "explore" and st.get("stage") in ("after_chest", "after_normal"):
            st["stage"] = "choose_location"
            user_state[user_id] = st
            kb = [
                [InlineKeyboardButton(loc_name, callback_data=f"loc:{loc_name}")]
                for loc_name in LOCATIONS.keys()
            ]
            await query.edit_message_text(
                "Ты решаешь ещё исследовать храм.\n\n"
                + hero_stats_text(hero)
                + "\nВыбери новую локацию:",
                parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup(kb),
            )
            return

    # ---------- ПЕРЕХОД К БОССУ ----------
    if data[0] == "boss" and data[1] == "go":
        hero = st["hero"]
        enemy = create_boss()
        st["enemy"] = enemy
        st["stage"] = "fight_boss"
        st["poisoned"] = False
        user_state[user_id] = st

        kb = [
            [
                InlineKeyboardButton("⚔️ Атаковать", callback_data="bossfight:attack"),
                InlineKeyboardButton("🛡 Защититься", callback_data="bossfight:def"),
            ],
            [InlineKeyboardButton("🏃‍♂️ Убежать", callback_data="bossfight:run")],
        ]

        await query.edit_message_text(
            "🌪 Песок поднимается столбом…\n"
            "Из глубины пустыни вылезает огромный силуэт.\n\n"
            f"{enemy_stats_text(enemy)}\n"
            "🦂 <b>Песчаный Скорпион</b> стоит перед тобой.\n\n"
            "Твой ход.",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(kb),
        )
        await play_sound(query.message, "monster")
        return

    # ---------- БОЙ С БОССОМ ----------
    if data[0] == "bossfight" and st.get("stage") == "fight_boss":
        action = data[1]
        hero = st["hero"]
        enemy = st["enemy"]
        poisoned = st.get("poisoned", False)

        log_lines = []

        # яд с прошлых ходов
        if poisoned:
            hero["hp"] = max(0, hero["hp"] - BOSS["poison_damage"])
            log_lines.append(
                f"☠️ Яд скорпиона жжёт тебя изнутри: -{BOSS['poison_damage']} HP."
            )
            if hero["hp"] <= 0:
                await play_sound(query.message, "death")
                await query.edit_message_text(
                    "\n".join(log_lines)
                    + "\n\n💀 <b>Яд оказался сильнее.</b>\n"
                    "Ты пал от яда Песчаного Скорпиона.",
                    parse_mode="HTML",
                )
                return

        if action == "attack":
            dmg, is_crit, is_miss = hero_attack_damage(hero)
            if is_miss or dmg == 0:
                log_lines.append("😵‍💫 Ты промахнулся по скорпиону!")
            elif is_crit:
                log_lines.append(
                    f"💥 <b>Критический удар!</b> Ты рвёшь хитин скорпиона на {dmg} урона!"
                )
            else:
                log_lines.append(f"⚔️ Ты ранишь скорпиона на {dmg} урона.")
            enemy["hp"] = max(0, enemy["hp"] - dmg)
            await play_sound(query.message, "attack")

        elif action == "def":
            hero["defense"] += 3
            log_lines.append(
                "🛡 Ты собираешь всю волю в кулак и готовишься принять удар."
            )
            await play_sound(query.message, "def")

        elif action == "run":
            await play_sound(query.message, "death")
            await query.edit_message_text(
                "🏃‍♂️ Ты пытаешься бежать, но песок засасывает ноги…\n"
                "🦂 Скорпион добивает тебя ударом жала.\n\n"
                "💀 <b>Босс не даёт сбежать.</b>",
                parse_mode="HTML",
            )
            return
        else:
            return

        # Проверяем, жив ли босс
        if enemy["hp"] <= 0:
            log_lines.append(
                "🦂 Песчаный Скорпион падает, разрывая землю под собой.\n"
                "✨ <b>ТЫ ПОБЕДИЛ БОССА!</b>"
            )
            await play_sound(query.message, "win")
            await query.edit_message_text(
                "\n".join(log_lines)
                + "\n\n"
                "🔥 Легенда храма будет говорить о тебе ещё долгие годы…",
                parse_mode="HTML",
            )
            return

        # Ход босса
        # шанс двойной атаки
        double = random.random() < BOSS["double_attack_chance"]

        # первая атака
        dmg1, evaded1 = enemy_attack_damage(hero, enemy)
        if evaded1 or dmg1 == 0:
            log_lines.append("💨 Ты уклоняешься от жала скорпиона!")
        else:
            hero["hp"] = max(0, hero["hp"] - dmg1)
            log_lines.append(f"🦂 Скорпион жалит тебя и наносит {dmg1} урона!")

        # возможная вторая атака
        if hero["hp"] > 0 and double:
            dmg2, evaded2 = enemy_attack_damage(hero, enemy)
            if evaded2 or dmg2 == 0:
                log_lines.append("💨 Ты уходишь от второй атаки!")
            else:
                hero["hp"] = max(0, hero["hp"] - dmg2)
                log_lines.append(
                    f"⚡ Скорпион наносит <b>второй удар</b> на {dmg2} урона!"
                )

        # шанс отравить
        if hero["hp"] > 0 and random.random() < BOSS["poison_chance"]:
            poisoned = True
            log_lines.append("☠️ ЯД! Жало скорпиона впилось в тебя — ты отравлен.")

        st["hero"] = hero
        st["enemy"] = enemy
        st["poisoned"] = poisoned
        user_state[user_id] = st

        if hero["hp"] <= 0:
            await play_sound(query.message, "death")
            await query.edit_message_text(
                "\n".join(log_lines)
                + "\n\n💀 <b>Ты пал в бою с Песчаным Скорпионом.</b>",
                parse_mode="HTML",
            )
            return

        # продолжаем бой с боссом
        kb = [
            [
                InlineKeyboardButton(
                    "⚔️ Атаковать", callback_data="bossfight:attack"
                ),
                InlineKeyboardButton("🛡 Защититься", callback_data="bossfight:def"),
            ],
            [InlineKeyboardButton("🏃‍♂️ Убежать", callback_data="bossfight:run")],
        ]

        text = (
            "\n".join(log_lines)
            + "\n\n"
            + hero_stats_text(hero)
            + "\n"
            + enemy_stats_text(enemy)
            + "\n🔥 Бой с боссом продолжается!"
        )

        await query.edit_message_text(
            text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb)
        )
        return


# ---------- ЗАПУСК ----------

if __name__ == "__main__":
    if sys.platform.startswith("win"):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(handle_callback))

    print("Бот запущен...")
    app.run_polling()
