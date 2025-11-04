#!/usr/bin/env python

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests
import time
import logging
from datetime import datetime
import pytz
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from rich.layout import Layout
from rich.live import Live
import threading

from app import create_app
from app.crypto.models import CryptoOrderLog
from app.crypto.brokers.coinswitch import CryptoBroker
from app.crypto.services.coinswitch_websocket import initialize_websocket, get_websocket_instance

tz = pytz.timezone("Asia/Kolkata")
console = Console()

app = create_app('prod')
app.app_context().push()
broker = CryptoBroker()

API_URL = "http://localhost:8080/api/health/crypto"

# Initialize WebSocket in background
def init_ws():
    try:
        api_key = os.getenv('COINSWITCH_API_KEY')
        if api_key:
            initialize_websocket(api_key)
    except:
        pass

ws_thread = threading.Thread(target=init_ws, daemon=True)
ws_thread.start()
time.sleep(2)


def get_crypto_status():
    """Get strategy status from Flask API"""
    try:
        response = requests.get(API_URL, timeout=5)
        return response.json() if response.status_code == 200 else {'status': 'error', 'is_running': False}
    except:
        return {'status': 'error', 'is_running': False}


def get_inr_balance():
    """Get INR balance from WebSocket (preferred) or REST API"""
    
    # Try WebSocket first (real-time)
    ws = get_websocket_instance()
    if ws and ws.is_connected:
        inr = ws.get_balance('inr')
        if inr and inr > 0:
            return inr, "WebSocket"
    
    # Fallback to REST API
    try:
        balance = broker.get_account_balance()
        
        if balance:
            # Check if REST API has INR data
            if 'inr' in balance:
                inr = float(balance['inr'].get('free_balance', 0))
                if inr > 0:
                    return inr, "REST API"
            
            # Otherwise try base_asset_balances
            if 'base_asset_balances' in balance and len(balance['base_asset_balances']) > 0:
                base = balance['base_asset_balances'][0]
                if base.get('base_asset') == 'INR':
                    inr = float(base['balances'].get('total_available_balance', 0))
                    if inr > 0:
                        return inr, "REST API"
    except:
        pass
    
    return None, "N/A"


def get_trades_table() -> Table:
    """Recent trades"""
    table = Table(title="[TRADES] Recent Trades", expand=True, show_header=True)
    table.add_column("Time", style="dim", ratio=1)
    table.add_column("Symbol", style="cyan", ratio=1)
    table.add_column("Side", style="magenta", ratio=1)
    table.add_column("Qty", justify="right", ratio=1)
    table.add_column("Price", justify="right", ratio=1)
    
    try:
        trades = CryptoOrderLog.query.order_by(CryptoOrderLog.created_at.desc()).limit(10).all()
        if not trades:
            table.add_row("[dim]No trades[/dim]", "-", "-", "-", "-")
        else:
            for trade in trades:
                side_color = "[green]BUY[/green]" if trade.transaction_type == "BUY" else "[red]SELL[/red]"
                table.add_row(
                    trade.created_at.strftime("%H:%M:%S") if trade.created_at else "N/A",
                    trade.symbol or "N/A",
                    side_color,
                    f"{trade.quantity:.6f}" if trade.quantity else "N/A",
                    f"${trade.price:.2f}" if trade.price else "N/A"
                )
    except:
        pass
    
    return table


def get_strategy_panel() -> Panel:
    """Strategy status"""
    data = get_crypto_status()
    
    if data['status'] == 'error':
        return Panel("[red]Cannot reach trading service[/red]", title="[CONFIG] Strategy", border_style="red")
    
    stats = data.get('statistics', {})
    uptime = data.get('uptime_seconds', 0)
    hours, mins = uptime // 3600, (uptime % 3600) // 60
    
    status = "[green]RUNNING[/green]" if data['is_running'] else "[yellow]IDLE[/yellow]"
    market = "[green]OPEN[/green]" if data['market_hours'] else "[red]CLOSED[/red]"
    
    text = f"""
[bold]Symbol:[/bold] {data.get('symbol', 'N/A')}
[bold]Status:[/bold] {status}
[bold]Market:[/bold] {market}
[bold]Uptime:[/bold] {hours}h {mins}m

[bold]Statistics:[/bold]
  Signals: {stats.get('signals_detected', 0)}
  Trades: {stats.get('trades_executed', 0)}
  Position: {stats.get('current_position', 'NONE')}

[bold]Strategy (Case 1):[/bold]
  SMA: 26 | ADX: 20 | Capital: 25%
"""
    
    return Panel(text, title="[CONFIG] Strategy", border_style="green", padding=(1, 2))


def get_broker_panel() -> Panel:
    """Broker status with INR balance"""
    inr, source = get_inr_balance()
    
    if inr is None:
        balance_str = "[yellow]Fetching...[/yellow]"
    elif inr > 0:
        balance_str = f"[green]₹{inr:,.2f}[/green]"
    else:
        balance_str = "[red]₹0.00[/red]"
    
    ws = get_websocket_instance()
    ws_status = "[green]CONNECTED[/green]" if (ws and ws.is_connected) else "[yellow]CONNECTING[/yellow]"
    
    text = f"""
[bold]Broker:[/bold] CoinSwitch
[bold]Connection:[/bold] [green]CONNECTED[/green]
[bold]WebSocket:[/bold] {ws_status}
[bold]Data Source:[/bold] {source}

[bold]Account Balance (INR):[/bold]
  Available: {balance_str}

[bold]Trading:[/bold]
  Mode: Live Trading
  Exchange: EXCHANGE_2
  Margin: ISOLATED
"""
    
    return Panel(text, title="[BROKER] Broker Status", border_style="green", padding=(1, 2))


def generate_dashboard() -> Layout:
    """Generate dashboard"""
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="main", ratio=5),
        Layout(name="footer", size=2)
    )
    
    now_ist = datetime.now(tz).strftime("%H:%M:%S IST")
    title = Text.assemble("[MONITOR] ", ("CRYPTO LIVE MONITOR", "bold cyan"), f" - {now_ist}")
    layout["header"].update(Panel(Align.center(title), border_style="cyan"))
    
    layout["main"].split_row(
        Layout(name="left", ratio=1),
        Layout(name="right", ratio=1)
    )
    
    layout["main"]["left"].split_column(
        Layout(name="trades"),
        Layout(name="strategy")
    )
    
    layout["main"]["left"]["trades"].update(get_trades_table())
    layout["main"]["left"]["strategy"].update(get_strategy_panel())
    layout["main"]["right"].update(get_broker_panel())
    
    footer_text = f"Last Update: {datetime.now(tz).strftime('%Y-%m-%d %H:%M:%S')} | Ctrl+C to exit"
    layout["footer"].update(Panel(Align.center(footer_text), border_style="dim"))
    
    return layout


def main():
    """Main loop"""
    print("\n" + "="*70)
    print("[START] CRYPTO LIVE MONITOR (INR Account)")
    print("="*70)
    print("Data Source: WebSocket (Real-time) + REST API (Fallback)")
    print("Currency: INR")
    print("="*70 + "\n")
    
    try:
        with Live(generate_dashboard(), console=console, refresh_per_second=1, screen=True) as live:
            while True:
                try:
                    time.sleep(2)
                    live.update(generate_dashboard())
                except KeyboardInterrupt:
                    print("\n[STOP] Monitor stopped")
                    break
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
