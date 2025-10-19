# Binance WebSocket Schemas

This project includes Pydantic v2 schemas for validating Binance WebSocket trade stream messages.

## Schema: `BinanceTradeMessage`

Validates messages from Binance individual symbol trade streams.

### Stream Format
- **Stream name**: `<symbol>@trade`
- **Example**: `btcusdt@trade`, `ethusdt@trade`
- **Endpoint**: `wss://stream.binance.com:9443/ws/<symbol>@trade`

### Fields

| Field | Type | Alias | Description |
|-------|------|-------|-------------|
| `event_type` | `Literal["trade"]` | `e` | Event type, always "trade" |
| `event_time` | `int` | `E` | Event timestamp (milliseconds) |
| `symbol` | `str` | `s` | Trading pair symbol |
| `trade_id` | `int` | `t` | Unique trade identifier |
| `price` | `Decimal` | `p` | Price per unit (high precision) |
| `quantity` | `Decimal` | `q` | Quantity traded (high precision) |
| `trade_time` | `int` | `T` | Trade execution timestamp (ms) |
| `is_buyer_market_maker` | `bool` | `m` | True if buyer is market maker |
| `ignore` | `bool` | `M` | Reserved field |

### Properties

- `is_sell_order`: Returns `True` if this was a sell order (buyer is market maker)
- `is_buy_order`: Returns `True` if this was a buy order (seller is market maker)
- `total_value`: Calculates total value (price × quantity)

### Usage

```python
import json
from src.schemas import BinanceTradeMessage

# Raw WebSocket message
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

# Validate and parse
trade = BinanceTradeMessage.model_validate(raw_message)

# Access fields
print(f"Symbol: {trade.symbol}")           # BTCUSDT
print(f"Price: {trade.price}")             # 42500.50
print(f"Quantity: {trade.quantity}")       # 0.025
print(f"Total Value: {trade.total_value}") # 1062.51250
print(f"Side: {'SELL' if trade.is_sell_order else 'BUY'}")
```

### WebSocket Example

See [`examples/binance_trade_stream.py`](examples/binance_trade_stream.py) for a complete working example of:
- Connecting to Binance WebSocket
- Receiving and validating trade messages
- Processing multiple symbols concurrently

Run the example:
```bash
uv run python examples/binance_trade_stream.py
```

### Features

- **Type Safety**: Full Pydantic v2 validation with type hints
- **Decimal Precision**: Uses `Decimal` for price/quantity to avoid floating-point errors
- **Field Aliases**: Supports both short API names (`e`, `E`, `s`) and descriptive names
- **Validation**: Automatic validation of field types, ranges, and formats
- **Helper Methods**: Convenient properties for common calculations

### Why Decimal?

Binance returns prices and quantities as strings to preserve precision. The schema automatically converts these to Python's `Decimal` type, which is essential for:
- Accurate financial calculations
- Avoiding floating-point rounding errors
- Maintaining precision for cryptocurrencies with many decimal places

### Notes

- File naming: Avoid naming files `types.py` or `socket.py` as they conflict with Python built-in modules
- The `is_buyer_market_maker` field indicates trade direction:
  - `True` (buyer is market maker) = **SELL** order (taker sold)
  - `False` (seller is market maker) = **BUY** order (taker bought)
