"""
Defines the interface and helpers for TradingView signal processing.
Each broker (crypto/equity) implements its own converter.
"""

class TradingViewSignalProcessor:
    """Base interface for all TradingView signal processors."""

    def process(self, alert_json: dict) -> dict:
        """Convert TradingView alert into broker-specific order payload."""
        raise NotImplementedError("Subclasses must implement process()")

    @staticmethod
    def _validate_required_fields(alert_json: dict, required_fields: list):
        """Ensure required TradingView fields are present."""
        missing = [f for f in required_fields if f not in alert_json or alert_json[f] in (None, "")]
        if missing:
            raise ValueError(f"Missing required fields in TradingView alert: {', '.join(missing)}")
