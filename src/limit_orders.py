"""
Limit order implementation
"""

from binance.enums import *


class LimitOrder:
    """Handles limit order placement"""
    
    def __init__(self, client, logger):
        self.client = client
        self.logger = logger
    
    def place_order(self, symbol, side, quantity, price, time_in_force=TIME_IN_FORCE_GTC):
        """Place a limit order"""
        try:
            self.logger.info(f"Placing limit order: {side} {quantity} {symbol} @ {price}")
            
            # Determine side
            side_enum = SIDE_BUY if side.upper() == 'BUY' else SIDE_SELL
            
            # Place order
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side_enum,
                type=FUTURE_ORDER_TYPE_LIMIT,
                timeInForce=time_in_force,
                quantity=quantity,
                price=price
            )
            
            self.logger.info(f"Limit order placed: {order}")
            return {
                'success': True,
                'order_id': order['orderId'],
                'status': order['status'],
                'symbol': symbol,
                'side': side,
                'type': 'LIMIT',
                'quantity': quantity,
                'price': price
            }
            
        except Exception as e:
            self.logger.error(f"Limit order failed: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }