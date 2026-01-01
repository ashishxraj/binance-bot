#!/usr/bin/env python3
"""
Binance Futures Trading Bot
Main bot class with core functionality
"""

import os
import sys
import time
from binance import Client
from binance.exceptions import BinanceAPIException
from datetime import datetime

from utils.logger import setup_logger
from utils.validator import validate_inputs
from utils.config import load_config  # This returns config dict directly

# Import order modules
from market_orders import MarketOrder
from limit_orders import LimitOrder
from advanced.stop_limit import StopLimitOrder
from advanced.oco_order import OCOOrder
from advanced.twap_strategy import TWAPStrategy
from advanced.grid_strategy import GridStrategy


class BasicBot:
    """Main trading bot class"""
    
    def __init__(self, api_key=None, api_secret=None, testnet=True):
        """Initialize the bot with API credentials"""
        self.logger = setup_logger('binance_bot')
        
        # Load config if credentials not provided
        if not api_key or not api_secret:
            config = load_config()  # This now returns a dict
            api_key = config.get('api_settings', {}).get('api_key')
            api_secret = config.get('api_settings', {}).get('api_secret')
        
        # Check if credentials are available
        if not api_key or not api_secret:
            self.logger.error("API credentials not found. Please set BINANCE_API_KEY and BINANCE_API_SECRET in .env file")
            raise ValueError("API credentials not found")
        
        # Initialize Binance client
        base_url = 'https://testnet.binancefuture.com'
        self.client = Client(
            api_key=api_key,
            api_secret=api_secret,
            testnet=testnet
        )
        self.client.FUTURES_URL = base_url
        
        self.logger.info("Binance Futures Bot initialized")
        self.logger.info(f"Using testnet: {testnet}")
        
        # Initialize order handlers
        self.market_handler = MarketOrder(self.client, self.logger)
        self.limit_handler = LimitOrder(self.client, self.logger)
        self.stop_limit_handler = StopLimitOrder(self.client, self.logger)
        self.oco_handler = OCOOrder(self.client, self.logger)
        self.twap_handler = TWAPStrategy(self.client, self.logger)
        self.grid_handler = GridStrategy(self.client, self.logger)
        
    def get_account_info(self):
        """Get account information"""
        try:
            account = self.client.futures_account()
            self.logger.info(f"Account info retrieved")
            return account
        except Exception as e:
            self.logger.error(f"Failed to get account info: {str(e)}")
            return None
    
    def get_symbol_info(self, symbol):
        """Get symbol information including price"""
        try:
            # Get current price
            ticker = self.client.futures_symbol_ticker(symbol=symbol)
            price = float(ticker['price'])
            
            # Get exchange info for lot size
            info = self.client.futures_exchange_info()
            symbol_info = next(
                (s for s in info['symbols'] if s['symbol'] == symbol), 
                None
            )
            
            return {
                'price': price,
                'symbol_info': symbol_info
            }
        except Exception as e:
            self.logger.error(f"Failed to get symbol info: {str(e)}")
            return None
    
    def validate_order(self, symbol, quantity, side, order_type, **kwargs):
        """Validate order parameters"""
        validation_result = validate_inputs(
            symbol=symbol,
            quantity=quantity,
            side=side,
            order_type=order_type,
            **kwargs
        )
        
        if not validation_result['valid']:
            self.logger.error(f"Validation failed: {validation_result['message']}")
            return False, validation_result['message']
        
        return True, "Validation successful"
    
    def place_market_order(self, symbol, side, quantity):
        """Place a market order"""
        valid, message = self.validate_order(
            symbol=symbol,
            quantity=quantity,
            side=side,
            order_type='MARKET'
        )
        
        if not valid:
            return {'success': False, 'error': message}
        
        return self.market_handler.place_order(symbol, side, quantity)
    
    def place_limit_order(self, symbol, side, quantity, price):
        """Place a limit order"""
        valid, message = self.validate_order(
            symbol=symbol,
            quantity=quantity,
            side=side,
            order_type='LIMIT',
            price=price
        )
        
        if not valid:
            return {'success': False, 'error': message}
        
        return self.limit_handler.place_order(symbol, side, quantity, price)
    
    def place_stop_limit_order(self, symbol, side, quantity, price, stop_price):
        """Place a stop-limit order"""
        return self.stop_limit_handler.place_order(
            symbol, side, quantity, price, stop_price
        )
    
    def place_oco_order(self, symbol, side, quantity, 
                       limit_price, stop_price, stop_limit_price):
        """Place an OCO order"""
        return self.oco_handler.place_order(
            symbol, side, quantity, limit_price, stop_price, stop_limit_price
        )
    
    def execute_twap(self, symbol, side, total_quantity, 
                    duration_minutes, slices=10):
        """Execute TWAP strategy"""
        return self.twap_handler.execute(
            symbol, side, total_quantity, duration_minutes, slices
        )
    
    def execute_grid(self, symbol, side, quantity, 
                    lower_price, upper_price, grids=5):
        """Execute grid strategy"""
        return self.grid_handler.execute(
            symbol, side, quantity, lower_price, upper_price, grids
        )
    
    def check_order_status(self, symbol, order_id):
        """Check status of an order"""
        try:
            order = self.client.futures_get_order(
                symbol=symbol,
                orderId=order_id
            )
            return order
        except Exception as e:
            self.logger.error(f"Failed to check order status: {str(e)}")
            return None
    
    def cancel_order(self, symbol, order_id):
        """Cancel an existing order"""
        try:
            result = self.client.futures_cancel_order(
                symbol=symbol,
                orderId=order_id
            )
            self.logger.info(f"Order cancelled: {order_id}")
            return result
        except Exception as e:
            self.logger.error(f"Failed to cancel order: {str(e)}")
            return None


if __name__ == "__main__":
    # For direct testing
    import argparse
    
    parser = argparse.ArgumentParser(description="Binance Futures Bot")
    parser.add_argument("symbol", help="Trading symbol (e.g., BTCUSDT)")
    parser.add_argument("side", help="Order side (BUY/SELL)")
    parser.add_argument("quantity", type=float, help="Order quantity")
    parser.add_argument("--type", default="MARKET", 
                       help="Order type (MARKET/LIMIT/STOP_LIMIT/OCO/TWAP/GRID)")
    parser.add_argument("--price", type=float, help="Price for limit orders")
    parser.add_argument("--stop-price", type=float, help="Stop price")
    
    args = parser.parse_args()
    
    # Initialize bot
    bot = BasicBot()
    
    # Place order based on type
    if args.type == "MARKET":
        result = bot.place_market_order(
            args.symbol, args.side, args.quantity
        )
    elif args.type == "LIMIT" and args.price:
        result = bot.place_limit_order(
            args.symbol, args.side, args.quantity, args.price
        )
    else:
        print("Invalid order type or missing parameters")
        sys.exit(1)
    
    print(f"Order Result: {result}")