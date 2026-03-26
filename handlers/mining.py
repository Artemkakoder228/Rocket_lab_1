import asyncio
from datetime import datetime, timedelta
from contextlib import suppress
from aiogram import Router, F, types
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.exceptions import TelegramBadRequest
from database import Database

router = Router()
# Використовуємо стандартну ініціалізацію для підключення до Neon
db = Database()

# --- КОНСТАНТИ (НОВИЙ БАЛАНС) ---
# 0.1 означає 1 ресурс за 10 хвилин на 1 рівні шахти (6 одиниць на годину)
MINING_RATE = 0.1  
# Максимальний час накопичення — 12 годин (після цього видобуток зупиняється до збору)
MAX_MINING_HOURS = 12 
SHIELD_PRICE = 1000 

# Словник з іконками для ресурсів
RES_ICONS = {
    "res_iron": "🔩",
    "res_fuel": "⛽",
    "res_regolith": "🌑",
    "res_he3": "⚛️",
    "res_silicon": "💾",
    "res_oxide": "🧪",
    "res_hydrogen": "🎈",
    "res_helium": "🌌"
}

# --- ФУНКЦІЯ РОЗРАХУНКУ ВАРТОСТІ ---
def get_upgrade_cost(current_lvl):
    next_lvl = current_lvl + 1
    coins = 500 * next_lvl
    minutes = 5 * next_lvl
    
    if current_lvl < 3:
        r_type, r_name, amt = "res_iron", "Залізо", 200 * next_lvl
    elif current_lvl < 6:
        r_type, r_name, amt = "res_fuel", "Паливо", 150 * next_lvl
    elif current_lvl < 9:
        r_type, r_name, amt = "res_regolith", "Реголіт", 100 * next_lvl
    else:
        r_type, r_name, amt = "res_he3", "Гелій-3", 50 * next_lvl
        
    return coins, minutes, r_type, r_name, amt

# --- ВІДОБРАЖЕННЯ МЕНЮ ---
async def render_infra_menu(target_msg: types.Message, user_id: int, is_edit: bool = False):
    fid = db.get_user_family(user_id)
    if not fid:
        if not is_edit: await target_msg.answer("Спочатку створіть сім'ю!")
        return

    data = db.get_family_resources(fid)
    timers = db.get_timers(fid)
    
    if not data: return

    mine_lvl = data[9]
    planet = data[11]
    upgrade_end = timers[3]
    
    is_upgrading = False
    status_text = "✅ **Штатний режим**"
    btn_text = ""

    if upgrade_end:
        now = datetime.now()
        if now < upgrade_end:
            is_upgrading = True
            diff = upgrade_end - now
            mm, ss = divmod(diff.seconds, 60)
            hh = diff.seconds // 3600
            time_str = f"{hh}:{mm:02d}:{ss:02d}" if hh > 0 else f"{mm:02d}:{ss:02d}"
            
            finish_time = upgrade_end.strftime("%H:%M")
            status_text = f"🚧 **Модернізація до {finish_time}**"
            btn_text = f"⏳ {time_str} (Оновити)"
        else:
            status_text = "🟢 **Покращення завершено!**"

    text = (
        f"🏭 **ІНФРАСТРУКТУРА**\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"📍 База: **{planet}**\n"
        f"⛏ Рівень шахти: **{mine_lvl}**\n"
        f"⚙️ Статус: {status_text}\n"
        f"━━━━━━━━━━━━━━━━\n"
    )

    kb = InlineKeyboardBuilder()

    if upgrade_end and datetime.now() > upgrade_end:
        kb.button(text="🎉 ЗАВЕРШИТИ БУДІВНИЦТВО", callback_data="upgrade_finish")
    elif is_upgrading:
        kb.button(text=btn_text, callback_data="refresh_timer")
        text += f"\n_Роботи завершаться через {time_str}_"
    else:
        c_coins, c_time, r_code, r_name, r_amt = get_upgrade_cost(mine_lvl)
        r_icon = RES_ICONS.get(r_code, "📦")

        kb.button(text="📥 Зібрати ресурси", callback_data="collect_resources")
        kb.button(
            text=f"⬆️ Lvl {mine_lvl+1} (💰{c_coins} {r_icon} {r_amt} ⏳{c_time}хв)", 
            callback_data="upgrade_start"
        )
        kb.button(text="🛡 Щит", callback_data="shield_menu")

    kb.adjust(1)

    if is_edit:
        with suppress(TelegramBadRequest):
            await target_msg.edit_text(text, reply_markup=kb.as_markup(), parse_mode="Markdown")
    else:
        await target_msg.answer(text, reply_markup=kb.as_markup(), parse_mode="Markdown")

# --- ХЕНДЛЕРИ ---

@router.message(F.text == "🏭 Інфраструктура")
async def infrastructure_cmd(message: types.Message):
    await render_infra_menu(message, message.from_user.id, is_edit=False)

@router.callback_query(F.data == "refresh_timer")
async def refresh_timer_handler(call: types.CallbackQuery):
    await render_infra_menu(call.message, call.from_user.id, is_edit=True)
    await call.answer() 

@router.callback_query(F.data == "upgrade_start")
async def upgrade_start_handler(call: types.CallbackQuery):
    fid = db.get_user_family(call.from_user.id)
    data = db.get_family_resources(fid)
    mine_lvl = data[9]

    coins, time_min, r_type, r_name, r_amt = get_upgrade_cost(mine_lvl)
    
    cur_coins = data[0]
    # Відображення індексів ресурсів згідно з БД
    res_indices = {"res_iron": 1, "res_fuel": 2, "res_regolith": 3, "res_he3": 4}
    cur_res = data[res_indices.get(r_type, 1)]

    if cur_coins < coins or cur_res < r_amt:
        return await call.answer(f"❌ Недостатньо ресурсів! Треба: 💰{coins} та {r_name} x{r_amt}", show_alert=True)

    db.deduct_resources(fid, coins, r_type, r_amt)
    db.set_upgrade_timer(fid, time_min)

    await call.answer(f"✅ Модернізацію розпочато! ({time_min} хв)")
    await render_infra_menu(call.message, call.from_user.id, is_edit=True)

@router.callback_query(F.data == "upgrade_finish")
async def upgrade_finish_handler(call: types.CallbackQuery):
    fid = db.get_user_family(call.from_user.id)
    db.finish_upgrade(fid)
    await call.answer("🎉 Шахту успішно покращено!")
    await render_infra_menu(call.message, call.from_user.id, is_edit=True)

@router.callback_query(F.data == "collect_resources")
async def collect_res_handler(call: types.CallbackQuery):
    fid = db.get_user_family(call.from_user.id)
    data = db.get_family_resources(fid)
    
    last_col = data[10] or datetime.now()
    mine_lvl = data[9]
    planet = data[11]

    now = datetime.now()
    diff_minutes = (now - last_col).total_seconds() / 60
    
    # Обмеження пасивного накопичення
    if diff_minutes > MAX_MINING_HOURS * 60:
        diff_minutes = MAX_MINING_HOURS * 60

    if diff_minutes < 5:
        return await call.answer("⏳ Склади ще порожні. Зачекайте хоча б 5 хвилин.", show_alert=True)

    # Нова формула: видобуток став значно меншим
    amount = int(diff_minutes * mine_lvl * MINING_RATE)
    
    if amount <= 0:
        return await call.answer("Склади ще не накопичили мінімальну одиницю ресурсу.", show_alert=True)

    # Визначення ресурсів залежно від планети
    planet_res = {
        "Moon": ("res_regolith", "res_he3", "Реголіт", "Гелій-3", "🌑", "⚛️"),
        "Mars": ("res_silicon", "res_oxide", "Кремній", "Оксид", "💾", "🧪"),
        "Jupiter": ("res_hydrogen", "res_helium", "Водень", "Гелій", "🎈", "🌌"),
        "Earth": ("res_iron", "res_fuel", "Залізо", "Паливо", "🔩", "⛽")
    }
    
    r1, r2, n1, n2, i1, i2 = planet_res.get(planet, planet_res["Earth"])

    db.collect_resources(fid, r1, amount, r2, amount)
    
    await call.answer(
        f"✅ Зібрано пасивний видобуток:\n"
        f"+{amount} {i1} {n1}\n"
        f"+{amount} {i2} {n2}", 
        show_alert=True
    )
    await render_infra_menu(call.message, call.from_user.id, is_edit=True)

@router.callback_query(F.data == "shield_menu")
async def shield_menu_handler(call: types.CallbackQuery):
    kb = InlineKeyboardBuilder()
    kb.button(text=f"🛡 Купити (24г) - {SHIELD_PRICE}💰", callback_data="buy_shield")
    kb.button(text="🔙 Назад", callback_data="back_infra")
    kb.adjust(1)
    await call.message.edit_text("🛡 **Система захисту**\nАктивація щита захистить ваші ресурси від рейдів на 24 години.", 
                                reply_markup=kb.as_markup(), parse_mode="Markdown")

@router.callback_query(F.data == "buy_shield")
async def buy_shield_handler(call: types.CallbackQuery):
    fid = db.get_user_family(call.from_user.id)
    res = db.get_family_resources(fid)
    if res[0] < SHIELD_PRICE: 
        return await call.answer("❌ Недостатньо коштів на балансі сім'ї!", show_alert=True)

    db.deduct_resources(fid, SHIELD_PRICE)
    db.set_shield(fid, 1440) 
    await call.answer("✅ Енергощит активовано на 24 години!", show_alert=True)
    await render_infra_menu(call.message, call.from_user.id, is_edit=True)