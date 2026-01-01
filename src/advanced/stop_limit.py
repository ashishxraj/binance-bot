"""
Stop-Limit order implementation
"""

from binance.enums import *


class StopLimitOrder:
    """Handles stop-limit order placement"""
    
    def __init__(self, client, logger):
        self.client = client
        self.logger = logger
    
    def place_order(self, symbol, side, quantity, price, stop_price, 
                   time_in_force=TIME_IN_FORCE_GTC):
        """Place a stop-limit order"""
        try:
            self.logger.info(
                f"Placing stop-limit order: {side} {quantity} {symbol} "
                f"@ {price} (stop: {stop_price})"
            )
            
            # Determine side
            side_enum = SIDE_BUY if side.upper() == 'BUY' else SIDE_SELL
            
            # Determine stop limit side (opposite for stop orders)
            # For BUY stop-limit: stop price > current price
            # For SELL stop-limit: stop price < current price
            
            # Place stop-limit order
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side_enum,
                type=FUTURE_ORDER_TYPE_STOP,
                timeInForce=time_in_force,
                quantity=quantity,
                price=price,
                stopPrice=stop_price
            )
            
            self.logger.info(f"Stop-limit order placed: {order}")
            return {
                'success': True,
                'order_id': order['orderId'],
                'status': order['status'],
                'symbol': symbol,
                'side': side,
                'type': 'STOP_LIMIT',
                'quantity': quantity,
                'price': price,
                'stop_price': stop_price
            }
            
        except Exception as e:
            self.logger.error(f"Stop-limit order failed: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }