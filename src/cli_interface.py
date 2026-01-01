#!/usr/bin/env python3
"""
Enhanced CLI interface for the trading bot
"""

import argparse
import sys
import json
from tabulate import tabulate
from colorama import init, Fore, Style

from bot import BasicBot


init(autoreset=True)  # Initialize colorama


class TradingCLI:
    """Enhanced CLI interface for trading bot"""
    
    def __init__(self):
        self.bot = None
        self.running = True
    
    def initialize_bot(self):
        """Initialize the trading bot"""
        try:
            print(Fore.CYAN + "Initializing Binance Futures Bot...")
            self.bot = BasicBot()
            print(Fore.GREEN + "✓ Bot initialized successfully")
            return True
        except Exception as e:
            print(Fore.RED + f"✗ Failed to initialize bot: {str(e)}")
            return False
    
    def display_menu(self):
        """Display main menu"""
        print(Fore.YELLOW + "\n" + "="*50)
        print(Fore.YELLOW + "BINANCE FUTURES TRADING BOT")
        print(Fore.YELLOW + "="*50)
        print(Fore.CYAN + "\nAvailable Commands:")
        print(Fore.GREEN + "  1. Market Order")
        print(Fore.GREEN + "  2. Limit Order")
        print(Fore.GREEN + "  3. Stop-Limit Order")
        print(Fore.GREEN + "  4. OCO Order (Take Profit + Stop Loss)")
        print(Fore.GREEN + "  5. TWAP Strategy")
        print(Fore.GREEN + "  6. Grid Trading")
        print(Fore.GREEN + "  7. Account Info")
        print(Fore.GREEN + "  8. Symbol Info")
        print(Fore.GREEN + "  9. Order Status")
        print(Fore.RED + "  0. Exit")
        print(Fore.YELLOW + "-"*50)
    
    def get_user_input(self, prompt, input_type=str):
        """Get user input with validation"""
        try:
            value = input(Fore.WHITE + prompt + ": ")
            return input_type(value.strip())
        except ValueError:
            print(Fore.RED + "Invalid input format")
            return None
    
    def execute_market_order(self):
        """Execute market order"""
        print(Fore.CYAN + "\n--- Market Order ---")
        
        symbol = self.get_user_input("Symbol (e.g., BTCUSDT)")
        side = self.get_user_input("Side (BUY/SELL)").upper()
        quantity = self.get_user_input("Quantity", float)
        
        if not all([symbol, side in ['BUY', 'SELL'], quantity]):
            print(Fore.RED + "Invalid inputs")
            return
        
        result = self.bot.place_market_order(symbol, side, quantity)
        self.display_result(result)
    
    def execute_limit_order(self):
        """Execute limit order"""
        print(Fore.CYAN + "\n--- Limit Order ---")
        
        symbol = self.get_user_input("Symbol (e.g., BTCUSDT)")
        side = self.get_user_input("Side (BUY/SELL)").upper()
        quantity = self.get_user_input("Quantity", float)
        price = self.get_user_input("Price", float)
        
        if not all([symbol, side in ['BUY', 'SELL'], quantity, price]):
            print(Fore.RED + "Invalid inputs")
            return
        
        result = self.bot.place_limit_order(symbol, side, quantity, price)
        self.display_result(result)
    
    def execute_stop_limit_order(self):
        """Execute stop-limit order"""
        print(Fore.CYAN + "\n--- Stop-Limit Order ---")
        
        symbol = self.get_user_input("Symbol (e.g., BTCUSDT)")
        side = self.get_user_input("Side (BUY/SELL)").upper()
        quantity = self.get_user_input("Quantity", float)
        price = self.get_user_input("Limit Price", float)
        stop_price = self.get_user_input("Stop Price", float)
        
        if not all([symbol, side in ['BUY', 'SELL'], quantity, price, stop_price]):
            print(Fore.RED + "Invalid inputs")
            return
        
        result = self.bot.place_stop_limit_order(
            symbol, side, quantity, price, stop_price
        )
        self.display_result(result)
    
    def execute_oco_order(self):
        """Execute OCO order"""
        print(Fore.CYAN + "\n--- OCO Order ---")
        
        symbol = self.get_user_input("Symbol (e.g., BTCUSDT)")
        side = self.get_user_input("Side (BUY/SELL)").upper()
        quantity = self.get_user_input("Quantity", float)
        limit_price = self.get_user_input("Take Profit Price", float)
        stop_price = self.get_user_input("Stop Loss Trigger Price", float)
        stop_limit_price = self.get_user_input("Stop Loss Limit Price", float)
        
        if not all([symbol, side in ['BUY', 'SELL'], quantity, 
                   limit_price, stop_price, stop_limit_price]):
            print(Fore.RED + "Invalid inputs")
            return
        
        result = self.bot.place_oco_order(
            symbol, side, quantity, limit_price, stop_price, stop_limit_price
        )
        self.display_result(result)
    
    def execute_twap(self):
        """Execute TWAP strategy"""
        print(Fore.CYAN + "\n--- TWAP Strategy ---")
        
        symbol = self.get_user_input("Symbol (e.g., BTCUSDT)")
        side = self.get_user_input("Side (BUY/SELL)").upper()
        total_quantity = self.get_user_input("Total Quantity", float)
        duration = self.get_user_input("Duration (minutes)", int)
        slices = self.get_user_input("Number of slices", int)
        
        if not all([symbol, side in ['BUY', 'SELL'], total_quantity, duration, slices]):
            print(Fore.RED + "Invalid inputs")
            return
        
        result = self.bot.execute_twap(symbol, side, total_quantity, duration, slices)
        self.display_result(result)
    
    def show_account_info(self):
        """Display account information"""
        info = self.bot.get_account_info()
        if info:
            # Format and display account info
            print(Fore.CYAN + "\n--- Account Information ---")
            
            # Display balances
            balances = info.get('assets', [])
            table_data = []
            for balance in balances[:10]:  # Show first 10
                if float(balance.get('walletBalance', 0)) > 0:
                    table_data.append([
                        balance['asset'],
                        balance['walletBalance'],
                        balance.get('availableBalance', '0'),
                        balance.get('unrealizedProfit', '0')
                    ])
            
            headers = ['Asset', 'Balance', 'Available', 'Unrealized PnL']
            print(tabulate(table_data, headers=headers, tablefmt='grid'))
    
    def show_symbol_info(self):
        """Display symbol information"""
        symbol = self.get_user_input("Symbol (e.g., BTCUSDT)")
        if not symbol:
            return
        
        info = self.bot.get_symbol_info(symbol)
        if info:
            print(Fore.CYAN + f"\n--- {symbol} Information ---")
            print(f"Current Price: {info['price']}")
            
            if info['symbol_info']:
                filters = info['symbol_info'].get('filters', [])
                for filter in filters:
                    if filter['filterType'] == 'LOT_SIZE':
                        print(f"Min Qty: {filter['minQty']}")
                        print(f"Step Size: {filter['stepSize']}")
    
    def display_result(self, result):
        """Display operation result"""
        print(Fore.YELLOW + "\n" + "-"*40)
        if result.get('success'):
            print(Fore.GREEN + "✓ Operation Successful")
            for key, value in result.items():
                if key not in ['success', 'error']:
                    print(f"  {key}: {value}")
        else:
            print(Fore.RED + "✗ Operation Failed")
            print(f"  Error: {result.get('error', 'Unknown error')}")
        print(Fore.YELLOW + "-"*40)
    
    def run(self):
        """Main CLI loop"""
        print(Fore.CYAN + "Starting Binance Futures Trading Bot CLI...")
        
        if not self.initialize_bot():
            return
        
        while self.running:
            self.display_menu()
            choice = self.get_user_input("\nSelect option (0-9)")
            
            if choice == '0':
                print(Fore.YELLOW + "Exiting... Goodbye!")
                self.running = False
            elif choice == '1':
                self.execute_market_order()
            elif choice == '2':
                self.execute_limit_order()
            elif choice == '3':
                self.execute_stop_limit_order()
            elif choice == '4':
                self.execute_oco_order()
            elif choice == '5':
                self.execute_twap()
            elif choice == '6':
                print(Fore.YELLOW + "Grid trading coming soon...")
            elif choice == '7':
                self.show_account_info()
            elif choice == '8':
                self.show_symbol_info()
            elif choice == '9':
                symbol = self.get_user_input("Symbol")
                order_id = self.get_user_input("Order ID")
                if symbol and order_id:
                    status = self.bot.check_order_status(symbol, order_id)
                    print(json.dumps(status, indent=2))
            else:
                print(Fore.RED + "Invalid choice")
            
            input(Fore.CYAN + "\nPress Enter to continue...")


def main():
    """Main entry point for CLI"""
    parser = argparse.ArgumentParser(description="Binance Futures Trading Bot CLI")
    parser.add_argument("--symbol", help="Trading symbol")
    parser.add_argument("--side", help="Order side (BUY/SELL)")
    parser.add_argument("--quantity", type=float, help="Order quantity")
    parser.add_argument("--type", default="MARKET", help="Order type")
    parser.add_argument("--price", type=float, help="Price for limit orders")
    parser.add_argument("--cli", action="store_true", help="Launch interactive CLI")
    
    args = parser.parse_args()
    
    if args.cli:
        # Launch interactive CLI
        cli = TradingCLI()
        cli.run()
    else:
        # Direct command execution
        bot = BasicBot()
        
        if args.type == "MARKET" and args.symbol and args.side and args.quantity:
            result = bot.place_market_order(args.symbol, args.side, args.quantity)
            print(json.dumps(result, indent=2))
        elif args.type == "LIMIT" and all([args.symbol, args.side, args.quantity, args.price]):
            result = bot.place_limit_order(args.symbol, args.side, args.quantity, args.price)
            print(json.dumps(result, indent=2))
        else:
            print("Invalid arguments. Use --help for usage information.")


if __name__ == "__main__":
    main()