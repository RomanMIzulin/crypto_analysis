import marimo

__generated_with = "0.16.5"
app = marimo.App(width="medium")


@app.cell
async def _():
    from binance.async_client import AsyncClient
    import marimo as mo

    client = await AsyncClient.create()

    trades = await client.get_historical_trades(symbol="BNBBTC", limit=1000)
    mo.ui.text("Historical Trades for BNBBTC:")
    print(trades)
    print(len(trades))
    print(trades[0]['id'], trades[-1]['id'])
    return


if __name__ == "__main__":
    app.run()
