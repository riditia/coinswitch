from app.shared.tradingview_signals import TradingViewSignalProcessor


class CoinSwitchSignalProcessor(TradingViewSignalProcessor):
    """Transforms TradingView alert JSON into CoinSwitch-compatible order payload."""

    def process(self, alert_json: dict) -> dict:
        required_fields = ["symbol", "side", "order_type", "quantity", "price"]
        self._validate_required_fields(alert_json, required_fields)

        # Map TradingView alert fields to CoinSwitch API payload
        return {
            "symbol": alert_json["symbol"],                 # e.g., "BTCUSDT"
            "exchange": alert_json.get("exchange", "EXCHANGE_2"),
            "price": float(alert_json["price"]),
            "side": alert_json["side"].upper(),             # BUY / SELL
            "order_type": alert_json["order_type"].upper(), # LIMIT / MARKET
            "quantity": float(alert_json["quantity"]),
            "trigger_price": float(alert_json.get("trigger_price", alert_json["price"])),
            "reduce_only": bool(alert_json.get("reduce_only", False)),
        }
