from aiogram import Router, F, types
from aiogram.utils.keyboard import InlineKeyboardBuilder
from database import Database
# Імпортуємо нашу нову динамічну клавіатуру
from keyboards import get_main_kb_with_family 

router = Router()
# Використовуємо єдине підключення до Neon
db = Database()

# Список доступних планет та їхні вимоги/опис
PLANETS_DATA = {
    "Earth": {"name": "Земля", "icon": "🌍"},
    "Moon": {"name": "Місяць", "icon": "🌑"},
    "Mars": {"name": "Марс", "icon": "🔴"},
    "Jupiter": {"name": "Юпітер", "icon": "🪐"}
}

@router.message(F.text == "🚀 Навігація")
async def navigation_menu(message: types.Message):
    fid = db.get_user_family(message.from_user.id)
    if not fid:
        return await message.answer("Спочатку створіть сім'ю!")

    # Отримуємо дані сім'ї, щоб знати, де ми зараз
    family_info = db.get_family_info(fid)
    current_planet = family_info[5]
    
    # Отримуємо список розблокованих планет
    unlocked = db.get_unlocked_planets(fid)

    kb = InlineKeyboardBuilder()
    for code, info in PLANETS_DATA.items():
        status = "📍" if code == current_planet else ("✅" if code in unlocked else "🔒")
        kb.button(
            text=f"{status} {info['icon']} {info['name']}", 
            callback_data=f"travel_to:{code}"
        )
    
    kb.adjust(1)
    await message.answer(
        f"🌌 **БОРТОВИЙ НАВІГАТОР**\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"Поточна дислокація: **{PLANETS_DATA.get(current_planet, {}).get('name', current_planet)}**\n"
        f"Оберіть пункт призначення для гіперстрибка:",
        reply_markup=kb.as_markup(),
        parse_mode="Markdown"
    )

@router.callback_query(F.data.startswith("travel_to:"))
async def travel_handler(call: types.CallbackQuery):
    new_planet = call.data.split(":")[1]
    user_id = call.from_user.id
    fid = db.get_user_family(user_id)

    family_info = db.get_family_info(fid)
    current_planet = family_info[5]

    if new_planet == current_planet:
        return await call.answer("Ви вже на цій планеті!", show_alert=True)

    # Перевірка, чи розблокована планета
    unlocked = db.get_unlocked_planets(fid)
    if new_planet not in unlocked:
        return await call.answer("❌ Ця локація ще не розблокована!", show_alert=True)

    # 1. Виконуємо переліт у БД
    # Наша оновлена функція travel_to_planet скине mine_lvl до 1
    db.travel_to_planet(fid, new_planet)

    # 2. Повідомляємо про успіх
    planet_name = PLANETS_DATA[new_planet]['name']
    await call.message.edit_text(
        f"🚀 **ГІПЕРСТРИБОК ЗАВЕРШЕНО**\n"
        f"Ви приземлилися на планету: **{planet_name}**\n\n"
        f"⚠️ _Інфраструктура була скинута. Потрібно розгорнути нову шахту 1-го рівня._",
        parse_mode="Markdown"
    )

    # 3. КРИТИЧНО: Надсилаємо нову головну клавіатуру!
    # Тепер кнопка "Ангар (Веб)" буде вести на правильну HTML сторінку цієї планети
    await call.message.answer(
        "Комп'ютер оновлено. Оберіть наступну дію 👇",
        reply_markup=get_main_kb_with_family(new_planet)
    )
    
    await call.answer()