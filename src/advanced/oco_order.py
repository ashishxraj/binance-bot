"""
OCO (One-Cancels-the-Other) order implementation
"""

from binance.enums import *
import time


class OCOOrder:
    """Handles OCO order placement"""
    
    def __init__(self, client, logger):
        self.client = client
        self.logger = logger
    
    def place_order(self, symbol, side, quantity, limit_price, 
                   stop_price, stop_limit_price):
        """Place OCO order (take-profit and stop-loss simultaneously)"""
        try:
            self.logger.info(
                f"Placing OCO order: {side} {quantity} {symbol} "
                f"limit: {limit_price}, stop: {stop_price}"
            )
            
            # Determine side
            side_enum = SIDE_BUY if side.upper() == 'BUY' else SIDE_SELL
            
            # For OCO, we need to place two orders and manage them
            # Binance Futures doesn't have native OCO, so we simulate it
            
            # Place take-profit limit order
            tp_order = self.client.futures_create_order(
                symbol=symbol,
                side=SIDE_SELL if side_enum == SIDE_BUY else SIDE_BUY,
                type=FUTURE_ORDER_TYPE_LIMIT,
                timeInForce=TIME_IN_FORCE_GTC,
                quantity=quantity,
                price=limit_price
            )
            
            # Place stop-loss order
            sl_order = self.client.futures_create_order(
                symbol=symbol,
                side=SIDE_SELL if side_enum == SIDE_BUY else SIDE_BUY,
                type=FUTURE_ORDER_TYPE_STOP_MARKET,
                quantity=quantity,
                stopPrice=stop_price
            )
            
            self.logger.info(f"OCO orders placed - TP: {tp_order['orderId']}, SL: {sl_order['orderId']}")
            
            return {
                'success': True,
                'tp_order_id': tp_order['orderId'],
                'sl_order_id': sl_order['orderId'],
                'symbol': symbol,
                'side': side,
                'quantity': quantity,
                'limit_price': limit_price,
                'stop_price': stop_price
            }
            
        except Exception as e:
            self.logger.error(f"OCO order failed: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }