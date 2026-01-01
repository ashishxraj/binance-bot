"""
Market order implementation
"""

from binance.enums import *


class MarketOrder:
    """Handles market order placement"""
    
    def __init__(self, client, logger):
        self.client = client
        self.logger = logger
    
    def place_order(self, symbol, side, quantity):
        """Place a market order"""
        try:
            self.logger.info(f"Placing market order: {side} {quantity} {symbol}")
            
            # Determine side
            side_enum = SIDE_BUY if side.upper() == 'BUY' else SIDE_SELL
            
            # Place order
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side_enum,
                type=FUTURE_ORDER_TYPE_MARKET,
                quantity=quantity
            )
            
            self.logger.info(f"Market order placed: {order}")
            return {
                'success': True,
                'order_id': order['orderId'],
                'status': order['status'],
                'symbol': symbol,
                'side': side,
                'type': 'MARKET',
                'quantity': quantity
            }
            
        except Exception as e:
            self.logger.error(f"Market order failed: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }