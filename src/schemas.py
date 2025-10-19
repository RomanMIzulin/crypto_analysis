"""Pydantic v2 schemas for Binance WebSocket trade streams."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class BinanceTradeMessage(BaseModel):
    """
    Schema for Binance individual symbol trade stream messages.

    Stream: <symbol>@trade
    Example: btcusdt@trade

    Real-time updates for each trade on the symbol.
    """

    event_type: Literal["trade"] = Field(
        alias="e",
        description="Event type identifier, always 'trade' for trade streams"
    )

    event_time: int = Field(
        alias="E",
        description="Event time in milliseconds (Unix timestamp)",
        gt=0
    )

    symbol: str = Field(
        alias="s",
        description="Trading pair symbol (e.g., BNBBTC, BTCUSDT)",
        min_length=1
    )

    trade_id: int = Field(
        alias="t",
        description="Unique trade identifier",
        gt=0
    )

    price: Decimal = Field(
        alias="p",
        description="Price per unit (as string in API, converted to Decimal)"
    )

    quantity: Decimal = Field(
        alias="q",
        description="Quantity traded (as string in API, converted to Decimal)"
    )

    trade_time: int = Field(
        alias="T",
        description="Trade execution time in milliseconds (Unix timestamp)",
        gt=0
    )

    is_buyer_market_maker: bool = Field(
        alias="m",
        description="True if the buyer is the market maker (seller initiated the trade)"
    )

    ignore: bool = Field(
        alias="M",
        description="Ignore field - can be used for future compatibility"
    )

    model_config = {
        "populate_by_name": True,  # Allows using both alias and field name
        "str_strip_whitespace": True,
        "json_schema_extra": {
            "examples": [
                {
                    "e": "trade",
                    "E": 1672515782136,
                    "s": "BNBBTC",
                    "t": 12345,
                    "p": "0.001",
                    "q": "100",
                    "T": 1672515782136,
                    "m": True,
                    "M": True
                },
                {
                    "e": "trade",
                    "E": 1672515782136,
                    "s": "BTCUSDT",
                    "t": 67890,
                    "p": "42500.50",
                    "q": "0.025",
                    "T": 1672515782136,
                    "m": False,
                    "M": True
                }
            ]
        }
    }

    @field_validator("price", "quantity", mode="before")
    @classmethod
    def convert_string_to_decimal(cls, v: str | Decimal) -> Decimal:
        """Convert string price/quantity to Decimal for precision."""
        if isinstance(v, str):
            return Decimal(v)
        return v

    @property
    def is_sell_order(self) -> bool:
        """True if this was a sell order (buyer is market maker)."""
        return self.is_buyer_market_maker

    @property
    def is_buy_order(self) -> bool:
        """True if this was a buy order (seller is market maker)."""
        return not self.is_buyer_market_maker

    @property
    def total_value(self) -> Decimal:
        """Calculate total value of the trade (price * quantity)."""
        return self.price * self.quantity


# Example usage and validation
if __name__ == "__main__":
    # Example raw message from Binance WebSocket
    raw_message = {
        "e": "trade",
        "E": 1672515782136,
        "s": "BTCUSDT",
        "t": 12345,
        "p": "42500.50",
        "q": "0.025",
        "T": 1672515782136,
        "m": True,
        "M": True
    }

    # Parse and validate
    trade = BinanceTradeMessage.model_validate(raw_message)

    # Access fields
    print(f"Symbol: {trade.symbol}")
    print(f"Price: {trade.price}")
    print(f"Quantity: {trade.quantity}")
    print(f"Total Value: {trade.total_value}")
    print(f"Order Type: {'SELL' if trade.is_sell_order else 'BUY'}")
    print(f"\nFull model:\n{trade.model_dump_json(indent=2)}")
