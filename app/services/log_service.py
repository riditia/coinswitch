from datetime import date

def get_today_log_summary():
    # Replace below with real queries to your DB or CSV counts
    return {
        "webhooks": 42,  # e.g., count of today's webhook entries
        "telegram": 17   # e.g., count of Telegram messages sent today
    }
