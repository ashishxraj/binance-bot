"""
Grid trading strategy implementation
"""

import time
import threading
import numpy as np
from datetime import datetime
from binance.enums import *


class GridStrategy:
    """Implements grid/martingale trading strategy"""
    
    def __init__(self, client, logger):
        self.client = client
        self.logger = logger
        self.active_grids = {}
        self.grid_history = []
    
    def execute(self, symbol, side, quantity, lower_price, upper_price, grids=5, 
                grid_type='arithmetic'):
        """
        Execute grid trading strategy
        
        Args:
            symbol: Trading symbol
            side: 'BUY' or 'SELL' (direction of first order)
            quantity: Quantity per grid level
            lower_price: Lower bound of grid
            upper_price: Upper bound of grid
            grids: Number of grid levels
            grid_type: 'arithmetic' (linear) or 'geometric' (logarithmic)
        """
        try:
            self.logger.info(
                f"Starting grid strategy: {side} {quantity} {symbol} "
                f"range [{lower_price}, {upper_price}] with {grids} {grid_type} grids"
            )
            
            # Calculate grid levels
            if grid_type == 'arithmetic':
                prices = np.linspace(lower_price, upper_price, grids)
            else:  # geometric
                prices = np.geomspace(lower_price, upper_price, grids)
            
            # Create grid ID
            grid_id = f"GRID_{symbol}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # Store grid info
            grid_info = {
                'grid_id': grid_id,
                'symbol': symbol,
                'side': side,
                'quantity': quantity,
                'lower_price': lower_price,
                'upper_price': upper_price,
                'grids': grids,
                'grid_type': grid_type,
                'price_levels': prices.tolist(),
                'orders': [],
                'status': 'ACTIVE',
                'start_time': datetime.now().isoformat(),
                'filled_levels': 0,
                'total_profit': 0.0
            }
            
            # Place initial orders based on side
            if side.upper() == 'BUY':
                # For buy grid: place limit buy orders at each level
                orders = self._place_buy_grid(symbol, quantity, prices)
            else:
                # For sell grid: place limit sell orders at each level
                orders = self._place_sell_grid(symbol, quantity, prices)
            
            grid_info['orders'] = orders
            self.active_grids[grid_id] = grid_info
            
            # Start monitoring thread
            monitor_thread = threading.Thread(
                target=self._monitor_grid,
                args=(grid_id,)
            )
            monitor_thread.daemon = True
            monitor_thread.start()
            
            self.logger.info(f"Grid strategy {grid_id} started with {len(orders)} orders")
            
            return {
                'success': True,
                'grid_id': grid_id,
                'price_levels': prices.tolist(),
                'orders_placed': len(orders),
                'total_investment': quantity * grids,
                'grid_type': grid_type
            }
            
        except Exception as e:
            self.logger.error(f"Grid strategy failed: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _place_buy_grid(self, symbol, quantity, prices):
        """Place buy orders at grid levels"""
        orders = []
        
        for i, price in enumerate(prices):
            try:
                order = self.client.futures_create_order(
                    symbol=symbol,
                    side=SIDE_BUY,
                    type=FUTURE_ORDER_TYPE_LIMIT,
                    timeInForce=TIME_IN_FORCE_GTC,
                    quantity=quantity,
                    price=round(price, 2),
                    newClientOrderId=f"GRID_BUY_{i+1}"
                )
                
                orders.append({
                    'order_id': order['orderId'],
                    'price': price,
                    'quantity': quantity,
                    'side': 'BUY',
                    'level': i + 1,
                    'status': 'NEW'
                })
                
                self.logger.info(f"Grid buy order placed at {price}: {order['orderId']}")
                
            except Exception as e:
                self.logger.error(f"Failed to place grid buy order at {price}: {str(e)}")
        
        return orders
    
    def _place_sell_grid(self, symbol, quantity, prices):
        """Place sell orders at grid levels"""
        orders = []
        
        for i, price in enumerate(prices):
            try:
                order = self.client.futures_create_order(
                    symbol=symbol,
                    side=SIDE_SELL,
                    type=FUTURE_ORDER_TYPE_LIMIT,
                    timeInForce=TIME_IN_FORCE_GTC,
                    quantity=quantity,
                    price=round(price, 2),
                    newClientOrderId=f"GRID_SELL_{i+1}"
                )
                
                orders.append({
                    'order_id': order['orderId'],
                    'price': price,
                    'quantity': quantity,
                    'side': 'SELL',
                    'level': i + 1,
                    'status': 'NEW'
                })
                
                self.logger.info(f"Grid sell order placed at {price}: {order['orderId']}")
                
            except Exception as e:
                self.logger.error(f"Failed to place grid sell order at {price}: {str(e)}")
        
        return orders
    
    def _monitor_grid(self, grid_id):
        """Monitor grid orders and manage fills"""
        while grid_id in self.active_grids:
            grid_info = self.active_grids[grid_id]
            
            try:
                # Check each order status
                for order in grid_info['orders']:
                    if order['status'] == 'NEW':
                        # Check if order was filled
                        order_status = self.client.futures_get_order(
                            symbol=grid_info['symbol'],
                            orderId=order['order_id']
                        )
                        
                        if order_status['status'] == 'FILLED':
                            order['status'] = 'FILLED'
                            order['fill_time'] = datetime.now().isoformat()
                            order['avg_price'] = float(order_status['avgPrice'])
                            
                            grid_info['filled_levels'] += 1
                            self.logger.info(
                                f"Grid order filled: {order['side']} {order['quantity']} "
                                f"at {order['avg_price']} (level {order['level']})"
                            )
                            
                            # Place opposite order for profit taking (if buy grid)
                            if grid_info['side'] == 'BUY' and order['side'] == 'BUY':
                                self._place_profit_order(grid_info, order)
                            
                            # Place opposite order for profit taking (if sell grid)
                            elif grid_info['side'] == 'SELL' and order['side'] == 'SELL':
                                self._place_profit_order(grid_info, order)
                
                # Check if all orders are done
                filled_orders = [o for o in grid_info['orders'] if o['status'] == 'FILLED']
                if len(filled_orders) == len(grid_info['orders']):
                    grid_info['status'] = 'COMPLETED'
                    self._calculate_grid_profit(grid_info)
                    break
                
                # Sleep before next check
                time.sleep(10)
                
            except Exception as e:
                self.logger.error(f"Grid monitoring error: {str(e)}")
                time.sleep(30)
        
        # Log grid completion
        if grid_id in self.active_grids:
            grid_info = self.active_grids[grid_id]
            self.grid_history.append(grid_info)
            self.logger.info(f"Grid strategy {grid_id} completed: {grid_info['status']}")
    
    def _place_profit_order(self, grid_info, filled_order):
        """Place opposite order for profit taking"""
        try:
            # Calculate profit target (1% above fill price for buys, 1% below for sells)
            if filled_order['side'] == 'BUY':
                profit_price = filled_order['avg_price'] * 1.01
                profit_side = SIDE_SELL
                client_order_id = f"GRID_PROFIT_SELL_{filled_order['level']}"
            else:
                profit_price = filled_order['avg_price'] * 0.99
                profit_side = SIDE_BUY
                client_order_id = f"GRID_PROFIT_BUY_{filled_order['level']}"
            
            profit_order = self.client.futures_create_order(
                symbol=grid_info['symbol'],
                side=profit_side,
                type=FUTURE_ORDER_TYPE_LIMIT,
                timeInForce=TIME_IN_FORCE_GTC,
                quantity=filled_order['quantity'],
                price=round(profit_price, 2),
                newClientOrderId=client_order_id
            )
            
            # Store profit order info
            if 'profit_orders' not in grid_info:
                grid_info['profit_orders'] = []
            
            grid_info['profit_orders'].append({
                'order_id': profit_order['orderId'],
                'price': profit_price,
                'quantity': filled_order['quantity'],
                'side': 'SELL' if profit_side == SIDE_SELL else 'BUY',
                'original_level': filled_order['level'],
                'status': 'NEW'
            })
            
            self.logger.info(
                f"Profit order placed: {profit_side} {filled_order['quantity']} "
                f"at {profit_price} (level {filled_order['level']})"
            )
            
        except Exception as e:
            self.logger.error(f"Failed to place profit order: {str(e)}")
    
    def _calculate_grid_profit(self, grid_info):
        """Calculate total profit/loss for completed grid"""
        total_investment = 0
        total_return = 0
        
        # Calculate from filled orders
        for order in grid_info['orders']:
            if order['status'] == 'FILLED' and 'avg_price' in order:
                if order['side'] == 'BUY':
                    total_investment += order['quantity'] * order['avg_price']
                else:
                    total_return += order['quantity'] * order['avg_price']
        
        # Calculate from profit orders
        if 'profit_orders' in grid_info:
            for order in grid_info['profit_orders']:
                if 'avg_price' in order:
                    if order['side'] == 'SELL':
                        total_return += order['quantity'] * order['avg_price']
                    else:
                        total_investment += order['quantity'] * order['avg_price']
        
        if total_investment > 0:
            profit = total_return - total_investment
            profit_percent = (profit / total_investment) * 100
            grid_info['total_profit'] = profit
            grid_info['profit_percent'] = profit_percent
            
            self.logger.info(
                f"Grid {grid_info['grid_id']} profit: ${profit:.2f} ({profit_percent:.2f}%)"
            )
    
    def get_grid_status(self, grid_id):
        """Get current status of a grid strategy"""
        if grid_id in self.active_grids:
            grid_info = self.active_grids[grid_id].copy()
            
            # Add current prices
            try:
                ticker = self.client.futures_symbol_ticker(symbol=grid_info['symbol'])
                grid_info['current_price'] = float(ticker['price'])
            except:
                grid_info['current_price'] = None
            
            return grid_info
        
        # Check history
        for grid in self.grid_history:
            if grid['grid_id'] == grid_id:
                return grid
        
        return None
    
    def stop_grid(self, grid_id, cancel_orders=True):
        """Stop a grid strategy"""
        if grid_id not in self.active_grids:
            return {'success': False, 'error': 'Grid not found'}
        
        grid_info = self.active_grids[grid_id]
        grid_info['status'] = 'STOPPED'
        
        cancelled_count = 0
        
        if cancel_orders:
            # Cancel all open orders
            for order in grid_info['orders']:
                if order['status'] == 'NEW':
                    try:
                        self.client.futures_cancel_order(
                            symbol=grid_info['symbol'],
                            orderId=order['order_id']
                        )
                        order['status'] = 'CANCELLED'
                        cancelled_count += 1
                    except Exception as e:
                        self.logger.error(f"Failed to cancel order {order['order_id']}: {str(e)}")
        
        self.logger.info(f"Grid {grid_id} stopped. Cancelled {cancelled_count} orders.")
        
        return {
            'success': True,
            'grid_id': grid_id,
            'status': 'STOPPED',
            'orders_cancelled': cancelled_count
        }
    
    def get_all_grids(self):
        """Get all active and historical grids"""
        return {
            'active': list(self.active_grids.keys()),
            'history': [grid['grid_id'] for grid in self.grid_history]
        }
    
    def martingale_strategy(self, symbol, side, initial_quantity, initial_price, 
                           multiplier=2.0, max_levels=5, price_move_percent=1.0):
        """
        Execute martingale (averaging down) strategy
        
        Args:
            symbol: Trading symbol
            side: 'BUY' or 'SELL'
            initial_quantity: Initial order quantity
            initial_price: Initial order price
            multiplier: Quantity multiplier for each level
            max_levels: Maximum number of levels
            price_move_percent: Price move percentage to trigger next level
        """
        try:
            strategy_id = f"MARTINGALE_{symbol}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            self.logger.info(
                f"Starting martingale strategy: {side} {symbol} "
                f"starting at {initial_price} with {max_levels} levels"
            )
            
            # Place initial order
            if side.upper() == 'BUY':
                order_side = SIDE_BUY
                next_trigger_price = initial_price * (1 - price_move_percent / 100)
            else:
                order_side = SIDE_SELL
                next_trigger_price = initial_price * (1 + price_move_percent / 100)
            
            # Start monitoring in background thread
            thread = threading.Thread(
                target=self._execute_martingale,
                args=(strategy_id, symbol, order_side, initial_quantity, 
                     initial_price, multiplier, max_levels, price_move_percent)
            )
            thread.daemon = True
            thread.start()
            
            return {
                'success': True,
                'strategy_id': strategy_id,
                'initial_price': initial_price,
                'next_trigger': next_trigger_price,
                'max_levels': max_levels
            }
            
        except Exception as e:
            self.logger.error(f"Martingale strategy failed: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _execute_martingale(self, strategy_id, symbol, side, quantity, 
                           price, multiplier, max_levels, price_move_percent):
        """Execute martingale strategy"""
        levels_placed = 0
        total_quantity = 0
        total_cost = 0
        
        while levels_placed < max_levels:
            try:
                # Place order at current level
                order = self.client.futures_create_order(
                    symbol=symbol,
                    side=side,
                    type=FUTURE_ORDER_TYPE_LIMIT,
                    timeInForce=TIME_IN_FORCE_GTC,
                    quantity=quantity,
                    price=round(price, 2)
                )
                
                self.logger.info(
                    f"Martingale level {levels_placed + 1}: {side} {quantity} "
                    f"at {price} (order: {order['orderId']})"
                )
                
                levels_placed += 1
                total_quantity += quantity
                total_cost += quantity * price
                
                # Calculate average price
                avg_price = total_cost / total_quantity
                
                # Wait for price to move
                while True:
                    time.sleep(30)  # Check every 30 seconds
                    
                    # Get current price
                    ticker = self.client.futures_symbol_ticker(symbol=symbol)
                    current_price = float(ticker['price'])
                    
                    # Check if we should place next level
                    if side == SIDE_BUY:
                        price_move = (current_price - avg_price) / avg_price * 100
                        if price_move <= -price_move_percent:
                            # Price dropped enough, place next level
                            quantity *= multiplier
                            price = current_price * 0.995  # Slightly below current
                            break
                    else:  # SELL
                        price_move = (current_price - avg_price) / avg_price * 100
                        if price_move >= price_move_percent:
                            # Price rose enough, place next level
                            quantity *= multiplier
                            price = current_price * 1.005  # Slightly above current
                            break
                    
                    # Check if we should exit (price moved favorably)
                    favorable_move = abs(price_move) >= price_move_percent * 2
                    if favorable_move:
                        self.logger.info(
                            f"Martingale exit: Price moved {price_move:.2f}% "
                            f"from average {avg_price}"
                        )
                        return
                
            except Exception as e:
                self.logger.error(f"Martingale level {levels_placed + 1} failed: {str(e)}")
                break
        
        self.logger.info(
            f"Martingale strategy {strategy_id} completed: "
            f"{levels_placed} levels, {total_quantity} total quantity, "
            f"average price: {avg_price if total_quantity > 0 else 0}"
        )