"""Local-only live feed. Run: python -m app.live
PRIVATE use only (Coinbase terms). Prints trades with INR conversion."""
import asyncio
from decimal import Decimal
import httpx
from app.feed import run, fetch_usd_inr

async def main():
    async with httpx.AsyncClient() as c:
        rate, rate_date = await fetch_usd_inr(c)
    print(f"USDINR {rate} on {rate_date} (Frankfurter) — SIMULATED ledger, private live feed")
    def on_trade(t):
        inr = (t["price"] * rate).quantize(Decimal("0.01"))
        print(t["product_id"], t["trade_id"], t["side"], t["price"], "USD ~", inr, "INR")
    await run(on_trade)

if __name__ == "__main__":
    asyncio.run(main())
