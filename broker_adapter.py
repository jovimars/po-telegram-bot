import os
import logging
from typing import Dict, Any, Optional
import asyncio

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

HAS_CLIENT = False
AsyncClientClass = None
try:
    # expected package from PyPI: pocketoptionapi-async
    from pocketoptionapi_async.client import AsyncPocketOptionClient  # type: ignore
    AsyncClientClass = AsyncPocketOptionClient
    HAS_CLIENT = True
except Exception as e:
    logger.warning("pocketoptionapi-async not importable: %s", e)
    HAS_CLIENT = False

class PocketOptionAdapter:
    """
    Async adapter for Pocket Option using pocketoptionapi-async.
    Use POCKET_SESSION_TOKEN env var (or pass token into constructor).
    """

    def __init__(self, session_token: Optional[str] = None, demo: bool = True):
        self.session_token = session_token or os.getenv("POCKET_SESSION_TOKEN")
        self.demo = True  # force demo/paper mode
        self.client = None
        self._connected = False

        if HAS_CLIENT and self.session_token:
            try:
                # Construct the client. Quickstart usually does: AsyncPocketOptionClient(ssid, is_demo=True)
                try:
                    self.client = AsyncClientClass(self.session_token, is_demo=True)
                except TypeError:
                    # alternate constructor shapes
                    try:
                        self.client = AsyncClientClass(ssid=self.session_token, is_demo=True)
                    except Exception:
                        self.client = AsyncClientClass(self.session_token)
            except Exception as e:
                logger.exception("Failed to instantiate AsyncPocketOptionClient: %s", e)
                self.client = None

    async def ensure_connected(self) -> bool:
        if not HAS_CLIENT or not self.client:
            return False
        if self._connected:
            return True
        # try common async connect methods
        for meth in ("connect", "start", "open", "run"):
            fn = getattr(self.client, meth, None)
            if fn:
                try:
                    if asyncio.iscoroutinefunction(fn):
                        await fn()
                    else:
                        fn()
                    self._connected = True
                    logger.info("Connected to Pocket Option via %s()", meth)
                    return True
                except Exception as e:
                    logger.exception("Client connect method %s failed: %s", meth, e)
        logger.warning("Could not connect with available methods.")
        return False

    async def place_order(self, order_payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Async method to place a demo binary trade via the unofficial client.
        order_payload:
          {
            "signal_id": "abc",
            "symbol": "EURUSD",
            "legs": [ {"type":"call"/"put", "expiry_seconds":60} ],
            "size": 1
          }
        """
        if not HAS_CLIENT or self.client is None:
            logger.info("Adapter running in SIMULATOR mode (client not installed)")
            return self._simulated_response(order_payload)

        ok = await self.ensure_connected()
        if not ok:
            logger.warning("Unable to connect to Pocket Option client; returning error.")
            return {"status": "error", "detail": "client_connect_failed"}

        # Map payload to binary trade params
        asset = order_payload.get("symbol") or order_payload.get("asset") or "EURUSD"
        size = float(order_payload.get("size", 1))
        legs = order_payload.get("legs") or []
        direction = None
        expiry = int(order_payload.get("expiry_seconds", 60))
        if legs:
            first = legs[0]
            direction = first.get("type") or first.get("direction") or first.get("action") or first.get("side")
            expiry = int(first.get("expiry_seconds") or first.get("expiry") or expiry)

        if not direction:
            direction = order_payload.get("direction") or order_payload.get("action") or "call"

        direction_norm = str(direction).lower()
        call_like = {"call", "c", "up", "buy", "long"}
        put_like = {"put", "p", "down", "sell", "short"}
        dir_for_api = "call" if direction_norm in call_like else "put"

        # Try candidate method names on client
        candidate_methods = [
            "place_option_trade",
            "place_trade",
            "place_order",
            "open_trade",
            "buy",
            "trade"
        ]

        last_exc = None
        for meth in candidate_methods:
            fn = getattr(self.client, meth, None)
            if not fn:
                continue
            try:
                # Prefer signatures: (asset, direction, amount, expiration_seconds)
                if asyncio.iscoroutinefunction(fn):
                    resp = await fn(asset, dir_for_api, size, expiry)
                else:
                    resp = fn(asset, dir_for_api, size, expiry)
                return self._normalize_response(resp, order_payload)
            except TypeError:
                # try keyword form
                try:
                    if asyncio.iscoroutinefunction(fn):
                        resp = await fn(asset=asset, direction=dir_for_api, amount=size, expiration=expiry)
                    else:
                        resp = fn(asset=asset, direction=dir_for_api, amount=size, expiration=expiry)
                    return self._normalize_response(resp, order_payload)
                except Exception as e:
                    last_exc = e
                    logger.exception("client.%s call variant failed: %s", meth, e)
            except Exception as e:
                last_exc = e
                logger.exception("client.%s failed: %s", meth, e)

        logger.warning("No supported trade method found on client. Last exc: %s", last_exc)
        return {"status": "error", "detail": "no_supported_trade_method", "raw": str(last_exc)}

    def _normalize_response(self, resp: Any, order_payload: Dict[str, Any]) -> Dict[str, Any]:
        order_id = None
        status = "paper_submitted"
        detail = "Submitted via pocketoption client"
        if isinstance(resp, dict):
            order_id = resp.get("id") or resp.get("order_id") or resp.get("trade_id")
            status = resp.get("status", status)
            detail = resp.get("detail", resp.get("message", detail))
        else:
            order_id = getattr(resp, "id", None) or getattr(resp, "order_id", None)
            detail = getattr(resp, "message", detail) or detail

        return {"status": status, "order_id": order_id or f"po-{order_payload.get('signal_id','x')}", "detail": detail, "raw": resp}

    def _simulated_response(self, order_payload: Dict[str, Any]) -> Dict[str, Any]:
        fake_order_id = f"sim-{order_payload.get('signal_id','x')}-{os.getpid()}"
        return {
            "status": "paper_submitted_simulator",
            "order_id": fake_order_id,
            "detail": "Simulated paper order (client not installed or session missing).",
            "raw": order_payload
        }

    async def close(self):
        if HAS_CLIENT and self.client:
            for meth in ("close", "disconnect", "stop"):
                fn = getattr(self.client, meth, None)
                if fn:
                    if asyncio.iscoroutinefunction(fn):
                        await fn()
                    else:
                        fn()
            self._connected = False
