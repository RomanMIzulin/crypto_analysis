"""Example of using Binance trade stream with Pydantic schemas."""

import asyncio
import json
from datetime import datetime

from websockets.asyncio.client import connect

from src.schemas import BinanceTradeMessage


async def subscribe_to_trades(symbol: str = "btcusdt") -> None:
    """
    Subscribe to Binance trade stream for a given symbol.

    Args:
        symbol: Trading pair symbol (e.g., btcusdt, ethusdt, bnbbtc)
    """
    # Binance WebSocket endpoint
    url = f"wss://stream.binance.com:9443/ws/{symbol.lower()}@trade"

    print(f"Connecting to {url}...")

    async with connect(url) as websocket:
        print(f"Connected! Listening for {symbol.upper()} trades...\n")

        async for message in websocket:
            try:
                # Parse raw JSON message
                raw_data = json.loads(message)

                # Validate and parse with Pydantic
                trade = BinanceTradeMessage.model_validate(raw_data)

                # Format timestamp
                trade_dt = datetime.fromtimestamp(trade.trade_time / 1000)

                # Determine order side
                side = "SELL" if trade.is_sell_order else "BUY "

                # Display trade information
                print(
                    f"[{trade_dt.strftime('%H:%M:%S.%f')[:-3]}] "
                    f"{trade.symbol:8} | "
                    f"{side} | "
                    f"Price: {trade.price:>12} | "
                    f"Qty: {trade.quantity:>10} | "
                    f"Value: {trade.total_value:>12.2f}"
                )

            except Exception as e:
                print(f"Error processing message: {e}")
                print(f"Raw message: {message}")


async def subscribe_to_multiple_symbols(symbols: list[str]) -> None:
    """
    Subscribe to multiple symbols concurrently.

    Args:
        symbols: List of trading pair symbols (e.g., ["btcusdt", "ethusdt"])
    """
    tasks = [subscribe_to_trades(symbol) for symbol in symbols]
    await asyncio.gather(*tasks)


if __name__ == "__main__":
    # Example 1: Single symbol
    # asyncio.run(subscribe_to_trades("btcusdt"))

    # Example 2: Multiple symbols
    symbols = ["btcusdt", "ethusdt", "bnbusdt"]
    asyncio.run(subscribe_to_multiple_symbols(symbols))
