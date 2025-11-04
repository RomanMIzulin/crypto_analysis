import time
import asyncio
from typing import MutableSequence
import logging
from datetime import datetime

from collections import deque

from dash import Dash, dcc, html, callback, Output, Input
import plotly.express as px
from pydantic import ValidationError

from websockets.asyncio.client import connect
from schemas import BinanceTradeMessage

import polars as pl

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),  # Output to console
    ],
)
logger = logging.getLogger(__name__)


async def subscribe_to_trades(
    stream: MutableSequence[BinanceTradeMessage],
    code: str = "btcusdt",
) -> None:
    "Take data from wss stream, parse, write to stream"

    url = url = f"wss://stream.binance.com:9443/ws/{code.lower()}@trade"

    async with connect(url) as ws:
        logger.info("connected to ws")

        cnt = 0
        t0 = time.time()
        async for msg in ws:
            try:
                stream.append(BinanceTradeMessage.model_validate_json(msg))
                cnt += 1
            except ValidationError as e:
                logger.error(f"failed to parse {msg} {e}")
            t1 = time.time()
            if t1 - t0 > 5:
                logger.info(f"received {cnt} messages in {t1 - t0:.2f} seconds")
                t0 = t1
                cnt = 0


async def main():
    app = Dash()
    buffer: deque[BinanceTradeMessage] = deque(maxlen=1000)
    app.layout = [
        dcc.Graph(id="graph"),
        dcc.Markdown(id="markdown"),
        dcc.Interval(id="interval-component", interval=3000, n_intervals=0),
    ]

    @callback(
        Output("markdown", "children"), Input("interval-component", "n_intervals")
    )
    def update_markdown(n):
        # Convert Pydantic models to dicts, then to Polars DataFrame
        if not buffer:
            # Return empty figure if no data yet
            return "No data yet"
        return f"len(buffer): {len(buffer)}"

        # Plotly express works with both pandas and polars DataFrames

    @callback(Output("graph", "figure"), Input("interval-component", "n_intervals"))
    def update_graph_live(n):
        # Convert Pydantic models to dicts, then to Polars DataFrame
        if not buffer:
            # Return empty figure if no data yet
            return px.line(title="Real-Time BTC/USDT Trades")

        df = pl.DataFrame([msg.model_dump() for msg in buffer])

        # Plotly express works with both pandas and polars DataFrames
        fig = px.line(df, x="trade_time", y="price", title="Real-Time BTC/USDT Trades")
        return fig

    # Start WebSocket subscription
    t = asyncio.create_task(subscribe_to_trades(buffer))

    # Run Dash in a separate thread to avoid blocking the event loop
    import threading

    dash_thread = threading.Thread(
        target=lambda: app.run(debug=True, use_reloader=False)
    )
    dash_thread.daemon = True
    dash_thread.start()

    # Keep the async loop running
    try:
        await t
    except KeyboardInterrupt:
        logger.info("Shutting down...")


if __name__ == "__main__":
    asyncio.run(main())
