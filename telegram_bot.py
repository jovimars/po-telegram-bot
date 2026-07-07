import os
import json
import logging
import requests
from aiogram import Bot, Dispatcher, types
from aiogram.utils import executor
from dotenv import load_dotenv

load_dotenv()
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
WEBAPP_BASE = os.getenv("WEBAPP_BASE", "http://web:8000")  # inside docker-compose, web service name
KILL_SWITCH = os.getenv("KILL_SWITCH", "false").lower() == "true"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(bot)
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

async def send_signal_to_chat(chat_id: int, signal: dict):
    if KILL_SWITCH:
        logger.warning("KILL SWITCH ENABLED: blocking send_signal_to_chat")
        return

    text = (
        f"📢 Options Signal\n\n"
        f"Symbol: {signal['symbol']}\n"
        f"Strategy: {signal['strategy']}\n"
        f"Action: {signal['action']}\n"
        f"Legs:\n"
    )
    for leg in signal["legs"]:
        text += f" - {leg['side'].upper()} {leg['type'].upper()} {leg.get('strike', '')} {leg.get('expiry', '')}\n"
    text += f"\nPrice: {signal.get('price')}\nSize: {signal.get('size')}\nRisk: {signal.get('risk')}\n"

    payload = {"signal_id": signal.get("id", "demo")}
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(
        types.InlineKeyboardButton("Place Trade", callback_data=json.dumps({"action": "place", "signal_id": payload["signal_id"]})),
        types.InlineKeyboardButton("View Details", url=f"{WEBAPP_BASE}/signals/{payload['signal_id']}")
    )

    await bot.send_message(chat_id, text, reply_markup=keyboard)

@dp.callback_query_handler(lambda c: True)
async def handle_callback(callback_query: types.CallbackQuery):
    try:
        data = json.loads(callback_query.data)
    except Exception:
        await bot.answer_callback_query(callback_query.id, "Invalid callback data.")
        return

    user_id = callback_query.from_user.id
    action = data.get("action")
    signal_id = data.get("signal_id")

    if action == "place":
        resp = requests.get(f"{WEBAPP_BASE}/api/user/{user_id}/linked")
        if resp.status_code != 200 or not resp.json().get("linked"):
            link_url = f"{WEBAPP_BASE}/link?telegram_id={user_id}"
            await bot.answer_callback_query(callback_query.id, "You must be allowed first.")
            await bot.send_message(user_id, f"Permission page: {link_url}")
            return

        keyboard = types.InlineKeyboardMarkup()
        keyboard.add(
            types.InlineKeyboardButton("Confirm Place Trade", callback_data=json.dumps({"action":"confirm_place","signal_id":signal_id})),
            types.InlineKeyboardButton("Cancel", callback_data=json.dumps({"action":"cancel","signal_id":signal_id}))
        )
        await bot.send_message(user_id, "Confirm placing this trade? (Paper/demo account will be used.)", reply_markup=keyboard)
        await bot.answer_callback_query(callback_query.id)

    elif action == "confirm_place":
        if KILL_SWITCH:
            await bot.send_message(user_id, "Execution disabled (kill switch).")
            await bot.answer_callback_query(callback_query.id)
            return

        exec_resp = requests.post(f"{WEBAPP_BASE}/api/execute/{signal_id}", json={"telegram_id": user_id})
        if exec_resp.ok:
            rj = exec_resp.json()
            await bot.send_message(user_id, f"Order submitted: status={rj.get('status')}\nDetails: {rj.get('detail')}")
        else:
            await bot.send_message(user_id, f"Order failed: {exec_resp.text}")
        await bot.answer_callback_query(callback_query.id)

    elif action == "cancel":
        await bot.send_message(user_id, "Order cancelled.")
        await bot.answer_callback_query(callback_query.id, text="Cancelled.")
    else:
        await bot.answer_callback_query(callback_query.id, "Unknown action.")

if __name__ == "__main__":
    # local testing will run long-polling
    executor.start_polling(dp, skip_updates=True)
