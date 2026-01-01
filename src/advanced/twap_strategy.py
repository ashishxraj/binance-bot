"""
TWAP (Time-Weighted Average Price) strategy implementation
"""

import time
import threading
from datetime import datetime, timedelta
from binance.enums import *


class TWAPStrategy:
    """Implements TWAP order execution"""
    
    def __init__(self, client, logger):
        self.client = client
        self.logger = logger
        self.active_strategies = {}
    
    def execute(self, symbol, side, total_quantity, duration_minutes, slices=10):
        """Execute TWAP strategy"""
        try:
            self.logger.info(
                f"Starting TWAP: {side} {total_quantity} {symbol} "
                f"over {duration_minutes} minutes in {slices} slices"
            )
            
            # Calculate slice quantity
            slice_quantity = total_quantity / slices
            interval_seconds = (duration_minutes * 60) / slices
            
            # Get current price for reference
            ticker = self.client.futures_symbol_ticker(symbol=symbol)
            current_price = float(ticker['price'])
            
            # Store strategy info
            strategy_id = f"TWAP_{symbol}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            self.active_strategies[strategy_id] = {
                'symbol': symbol,
                'side': side,
                'total_quantity': total_quantity,
                'slices': slices,
                'completed': 0,
                'order_ids': [],
                'status': 'RUNNING'
            }
            
            # Start execution in background thread
            thread = threading.Thread(
                target=self._execute_slices,
                args=(strategy_id, symbol, side, slice_quantity, 
                     slices, interval_seconds, current_price)
            )
            thread.daemon = True
            thread.start()
            
            return {
                'success': True,
                'strategy_id': strategy_id,
                'slice_quantity': slice_quantity,
                'interval_seconds': interval_seconds,
                'total_slices': slices
            }
            
        except Exception as e:
            self.logger.error(f"TWAP strategy failed: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _execute_slices(self, strategy_id, symbol, side, slice_quantity, 
                       slices, interval_seconds, reference_price):
        """Execute TWAP slices"""
        side_enum = SIDE_BUY if side.upper() == 'BUY' else SIDE_SELL
        
        for i in range(slices):
            try:
                # Place market order for this slice
                order = self.client.futures_create_order(
                    symbol=symbol,
                    side=side_enum,
                    type=FUTURE_ORDER_TYPE_MARKET,
                    quantity=slice_quantity
                )
                
                self.active_strategies[strategy_id]['order_ids'].append(order['orderId'])
                self.active_strategies[strategy_id]['completed'] = i + 1
                
                self.logger.info(
                    f"TWAP slice {i+1}/{slices} executed: "
                    f"Order {order['orderId']} for {slice_quantity} {symbol}"
                )
                
                # Wait for next slice (except after last one)
                if i < slices - 1:
                    time.sleep(interval_seconds)
                    
            except Exception as e:
                self.logger.error(f"TWAP slice {i+1} failed: {str(e)}")
        
        # Mark strategy as completed
        self.active_strategies[strategy_id]['status'] = 'COMPLETED'
        self.logger.info(f"TWAP strategy {strategy_id} completed")
    
    def get_strategy_status(self, strategy_id):
        """Get status of a TWAP strategy"""
        return self.active_strategies.get(strategy_id, {})