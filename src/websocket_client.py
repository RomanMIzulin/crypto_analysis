import time
import asyncio
from typing import MutableSequence
import logging
from datetime import datetime

from collections import deque

from dash import Dash, doc, html
from pydantic import ValidationError

from websockets.asyncio.client import connect
from schemas import BinanceTradeMessage

import pandas as pd

logger = logging.getLogger()

async def subscribe_to_trades(
    stream: MutableSequence,
    code: str = "btcusdt",
) -> None:
    "Take data from wss stream, parse, write to stream"

    url = url = f"wss://stream.binance.com:9443/ws/{code.lower()}@trade"

    async with connect(url) as ws: 
        logger.info('connected to ws')

        async for msg in ws:
            try:
                stream.append(
                    BinanceTradeMessage.model_validate_json(
                        msg
                    )
                )
            except ValidationError as e:   
                logger.error(f"failed to parse {msg} {e}")


async def main():
    app = Dash()
    app.layout = [
            doc.Graph(id='graph')
            ]
    @callback(
        Output('graph', 'figure'),
        Input('interval-component', 'n_intervals')
    )
    def update_graph_live(n):
        df = pd.DataFrame(buffer)
        fig = px.line(df, x='trade_time', y='price', title='Real-Time BTC/USDT Trades')
        return fig

    buffer = deque(maxlen=1000)
    
    t = asyncio.create_task(subscribe_to_trades(buffer))
    
    app.run(debug=True)
    while True:
        await asyncio.sleep(2)

if __name__ == "__main__":
    asyncio.run(main())
