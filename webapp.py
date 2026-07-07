# webapp.py
import os
import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from broker_adapter import PocketOptionAdapter
from dotenv import load_dotenv

load_dotenv()
app = FastAPI()

POCKET_SESSION_TOKEN = os.getenv("POCKET_SESSION_TOKEN")
adapter = PocketOptionAdapter(session_token=POCKET_SESSION_TOKEN, demo=True)

@app.get("/api/user/{telegram_id}/linked")
async def check_linked(telegram_id: int):
    # With shared-demo we allow all users if the server has a session token.
    return {"linked": bool(POCKET_SESSION_TOKEN)}

class ExecuteRequest(BaseModel):
    telegram_id: int

@app.post("/api/execute/{signal_id}")
async def execute_signal(signal_id: str, req: ExecuteRequest):
    if not POCKET_SESSION_TOKEN:
        raise HTTPException(400, "Server not configured with a POCKET_SESSION_TOKEN (demo session)")

    # Load signal from DB or use demo; here we generate a demo signal for the example
    demo_signal = {
        "id": signal_id,
        "symbol": "EURUSD",
        "legs": [
            {"type": "call", "expiry_seconds": 60}
        ],
        "size": 1
    }

    order_payload = {
        "signal_id": signal_id,
        "symbol": demo_signal["symbol"],
        "legs": demo_signal["legs"],
        "size": demo_signal["size"],
        "mode": "paper"
    }

    try:
        result = await adapter.place_order(order_payload)
    except Exception as e:
        raise HTTPException(500, f"Adapter error: {e}")

    return {"status": result.get("status"), "detail": result.get("detail"), "raw": result.get("raw")}

@app.get("/signals/{signal_id}")
async def view_signal(signal_id: str):
    return {"signal_id": signal_id, "note": "Implement a nicer UI; this is a placeholder."}
