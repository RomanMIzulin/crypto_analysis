import asyncio
import logging
from enum import Enum
import logging

from binance import BinanceAPIException
from binance.async_client import AsyncClient
import duckdb
import polars as pl
from pydantic import BaseModel
from returns.io import IOResult


class HistoricalTrade(BaseModel):
    """
    [
        {
            "id": 28457,
            "price": "4.00000100",
            "qty": "12.00000000",
            "time": 1499865549590,
            "isBuyerMaker": true,
            "isBestMatch": true
        }
    ]
    """
    id: int
    price: str
    qty: str
    time: int
    isBuyerMaker: bool
    isBestMatch: bool


class Errors(Enum):
    RateLimitedError = "RateLimitedError"

async def get_historical_trades(
    client: AsyncClient, *, symbol: str, limit: int = 1000,
    last_id: int | None = None
) -> IOResult[list[HistoricalTrade], Errors] :
    # getting and validating data
    try:
        trades_data = await client.get_historical_trades(symbol=symbol, limit=limit, id=last_id)
    except BinanceAPIException as e:
        if e.status_code == 429:
            return IOResult.from_failure(Errors.RateLimitedError)
        raise e # real fuckup

    trades = [HistoricalTrade.model_validate_json(trade) for trade in trades_data]
    return IOResult.from_value(trades)


def trades_to_df(trades: list[HistoricalTrade]) -> pl.DataFrame:
    # converting to polars dataframe
    df = pl.DataFrame([trade.model_dump() for trade in trades])
    return df


def save_batch(con: duckdb.DuckDBPyConnection, df: pl.DataFrame, table_name: str) -> None:
    # saving to duckdb
    con.execute(
        f"CREATE TABLE IF NOT EXISTS {table_name} AS SELECT * FROM df WHERE FALSE;"
    ).execute(f"INSERT INTO {table_name} SELECT * FROM df;")

async def main():
    logger = logging.getLogger()
    client = await AsyncClient.create()
    con = duckdb.connect(database='trades.duckdb')

    symbol = "BTCUSDT"
    limit = 1000
    last_id = None
    newest_id = None
    processed_records = 0
    try:
        # check if table exist to get last and newest ids
        check_table = con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='historical_trades';"
        ).fetchall()
        if check_table:
            last_row = con.execute(
                "SELECT id FROM historical_trades ORDER BY id DESC LIMIT 1;"
            ).fetchone()
            if last_row:
                last_id = last_row[0] + 1
            now_row = con.execute(
                "SELECT id FROM historical_trades ORDER BY id ASC LIMIT 1;"
            ).fetchone()
            if now_row:
                newest_id = now_row[0]


        while True:
            # get first result to get last_id
            result = await get_historical_trades(client, symbol=symbol, limit=limit, last_id=last_id)

            if newest_id is not None and last_id is not None and last_id >= newest_id:
                print("All historical trades have been fetched.")
                break
            if newest_id is not None:
                # get the most recent
                result = await get_historical_trades(client, symbol=symbol, limit=limit,)
            

    except Exception:
        logger.exception("Error in main loop")
        logger.info(f"processed records:{processed_records}, last_id: {last_id}, newest_id: {newest_id}")

        await client.close_connection()
