"""Coinbase live feed — PRIVATE/LOCAL ONLY.
Market Data Terms: personal/research, no redistribution/display to third
parties. Public demo must use replay/synthetic. SIMULATED ledger."""
import asyncio, json, logging
from datetime import datetime, timezone
from decimal import Decimal
log = logging.getLogger("ledgerlens.feed")
WS_URL = "wss://ws-feed.exchange.coinbase.com"
REST = "https://api.exchange.coinbase.com"
PRODUCTS = ["BTC-USD", "ETH-USD"]

class GapTracker:
    def __init__(self): self.last = {}; self.gaps = 0; self.seen=set()
    def observe(self, product, trade_id):
        prev = self.last.get(product)
        missing = []
        if prev is not None and trade_id > prev + 1:
            missing = list(range(prev + 1, trade_id)); self.gaps += 1
        if prev is None or trade_id > prev: self.last[product] = trade_id
        self.seen.add((product,trade_id))
        return missing

    def observe_heartbeat(self, product, last_trade_id):
        prev = self.last.get(product)
        if prev is None:
            self.last[product]=last_trade_id; return []
        missing=[i for i in range(prev+1,last_trade_id+1) if (product,i) not in self.seen]
        if missing: self.gaps+=1
        self.last[product]=max(prev,last_trade_id)
        return missing

def parse_match(msg):
    if msg.get("type") not in ("match", "last_match"): return None
    return dict(source="coinbase", product_id=msg["product_id"],
        trade_id=int(msg["trade_id"]), side=msg["side"],
        price=Decimal(msg["price"]), size=Decimal(msg["size"]),
        trade_time=datetime.fromisoformat(msg["time"].replace("Z", "+00:00")))

def parse_rest_trade(t, product):
    return dict(source="coinbase", product_id=product,
        trade_id=int(t["trade_id"]), side=t["side"],
        price=Decimal(str(t["price"])), size=Decimal(str(t["size"])),
        trade_time=datetime.fromisoformat(str(t["time"]).replace("Z","+00:00")))

async def backfill(product, missing_ids, client):
    """Fetch recent trades via REST, return those in missing_ids."""
    r = await client.get(f"{REST}/products/{product}/trades", timeout=10)
    r.raise_for_status()
    want = set(missing_ids)
    return [parse_rest_trade(t, product) for t in r.json() if t.get("trade_id") in want]

async def run(on_trade, reconnect_delay=1):
    import websockets, httpx
    tracker = GapTracker()
    async with httpx.AsyncClient() as client:
        while True:
            try:
                async with websockets.connect(WS_URL) as ws:
                    await ws.send(json.dumps({"type": "subscribe",
                        "product_ids": PRODUCTS,
                        "channels": ["matches", "heartbeat"]}))
                    reconnect_delay = 1
                    async for raw in ws:
                        msg = json.loads(raw)
                        if msg.get("type") == "heartbeat":
                            missing = tracker.observe_heartbeat(msg["product_id"], int(msg["last_trade_id"]))
                            if missing:
                                log.warning("gap %s %s", msg["product_id"], missing[:5])
                                for t in await backfill(msg["product_id"], missing, client):
                                    on_trade(t)
                            continue
                        trade = parse_match(msg)
                        if trade:
                            tracker.observe(trade["product_id"], trade["trade_id"])
                            on_trade(trade)  # idempotent upsert downstream
            except Exception as e:
                log.warning("feed reconnect in %ss: %s", reconnect_delay, e)
                await asyncio.sleep(reconnect_delay)
                reconnect_delay = min(reconnect_delay * 2, 30)

async def fetch_usd_inr(client):
    """Frankfurter reference rate; returns (Decimal rate, rate_date str)."""
    r = await client.get("https://api.frankfurter.dev/v2/rates",
                         params={"base": "USD", "quotes": "INR"}, timeout=10)
    r.raise_for_status(); data = r.json()
    row = data[0] if isinstance(data, list) else data
    return Decimal(str(row["rate"])), row.get("date")
