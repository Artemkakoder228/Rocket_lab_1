from aiogram import Router, types, F
from aiogram.filters import Command
from database import Database
from keyboards import get_main_kb_no_family, get_main_kb_with_family

router = Router()
db = Database('space.db')


@router.message(Command("start"))
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.username or "SpaceTraveller"

    # Додаємо користувача в базу, якщо його там немає
    db.add_user(user_id, username)
    family_id = db.get_user_family(user_id)

    if family_id:
        # Отримуємо повну інформацію про сім'ю
        info = db.get_family_info(family_id)
        # У вашій структурі БД: 0=назва, 1=код, 2=баланс, 3=двигун, 4=корпус, 5=планета
        current_planet = info[5] 

        text = (
            f"🟢 **СИСТЕМА ІДЕНТИФІКАЦІЇ: УСПІХ**\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 Пілот: **{username}**\n"
            f"🚀 Екіпаж: **{info[0]}**\n"
            f"📍 Поточна база: **{current_planet}**\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"Очікую ваших вказівок через бортовий комп'ютер 👇"
        )
        # ПЕРЕДАЄМО ПЛАНЕТУ В КЛАВІАТУРУ:
        # Це дозволить кнопці "Ангар (Веб)" відкрити правильну сторінку (Earth, Moon тощо)
        await message.answer(
            text, 
            parse_mode="Markdown", 
            reply_markup=get_main_kb_with_family(current_planet)
        )
    else:
        # Логіка для гравців без сім'ї
        text = (
            f"🌌 **ЛАСКАВО ПРОСИМО ДО ROCKET LAB** 🌌\n\n"
            f"Ви — новий учасник космічної програми. Ваша мета — підкорити Сонячну систему, від Землі до Юпітера.\n\n"
            f"⚠️ **ВАЖЛИВО:** Одинакам тут не вижити. Вам потрібно:\n"
            f"1️⃣ Створити власну космічну сім'ю (екіпаж).\n"
            f"2️⃣ Або приєднатися до друзів за кодом.\n\n"
            f"👇 **Оберіть дію для початку:**"
        )
        await message.answer(
            text, 
            parse_mode="Markdown", 
            reply_markup=get_main_kb_no_family()
        )


@router.message(Command("help"))
@router.message(F.text == "ℹ️ Допомога")
async def cmd_help(message: types.Message):
    text = (
        "📘 **БОРТОВИЙ ЖУРНАЛ: ІНСТРУКЦІЯ**\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🚀 **МІСІЇ**\n"
        "Відправляйте ракети за ресурсами. Увага на **Ризик** (☠️)! Якщо ризик високий, на вас можуть напасти пірати. Качайте **Корпус**, щоб захиститись.\n\n"
        "🏭 **ІНФРАСТРУКТУРА**\n"
        "Будуйте шахти для пасивного видобутку. Ресурси потрібні для крафту та польотів.\n\n"
        "⚔️ **ВІЙНА (PvP)**\n"
        "На Марсі та Юпітері немає законів. Ви можете атакувати інші сім'ї та грабувати їхні склади. Використовуйте тактику!\n\n"
        "🛸 **АНГАР (WEB)**\n"
        "Натисніть кнопку «Ангар», щоб відкрити візуальний термінал керування.\n\n"
        "🛒 **МАГАЗИН**\n"
        "Тут можна покращити двигун (швидкість/атака) та корпус (захист)."
    )
    # Тут використовуємо answer, бо це довідка, яку користувач хоче бачити окремо
    await message.answer(text, parse_mode="Markdown")