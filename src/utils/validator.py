"""
Input validation for trading operations
"""

import re


def validate_inputs(symbol, quantity, side, order_type, **kwargs):
    """Validate all order inputs"""
    errors = []
    
    # Validate symbol
    if not validate_symbol(symbol):
        errors.append(f"Invalid symbol format: {symbol}")
    
    # Validate quantity
    quantity_result = validate_quantity(quantity, symbol)
    if not quantity_result['valid']:
        errors.append(quantity_result['message'])
    
    # Validate side
    if side.upper() not in ['BUY', 'SELL']:
        errors.append(f"Invalid side: {side}. Must be BUY or SELL")
    
    # Validate order type
    valid_order_types = ['MARKET', 'LIMIT', 'STOP_LIMIT', 'STOP_MARKET', 
                        'TAKE_PROFIT', 'TAKE_PROFIT_MARKET']
    if order_type.upper() not in valid_order_types:
        errors.append(f"Invalid order type: {order_type}")
    
    # Type-specific validations
    if order_type.upper() in ['LIMIT', 'STOP_LIMIT', 'TAKE_PROFIT']:
        price = kwargs.get('price')
        if not price or price <= 0:
            errors.append(f"Price required and must be > 0 for {order_type}")
    
    if order_type.upper() in ['STOP_LIMIT', 'STOP_MARKET', 
                              'TAKE_PROFIT', 'TAKE_PROFIT_MARKET']:
        stop_price = kwargs.get('stop_price')
        if not stop_price or stop_price <= 0:
            errors.append(f"Stop price required for {order_type}")
    
    if len(errors) > 0:
        return {
            'valid': False,
            'message': ', '.join(errors)
        }
    
    return {'valid': True, 'message': 'All inputs valid'}


def validate_symbol(symbol):
    """Validate symbol format (e.g., BTCUSDT)"""
    pattern = r'^[A-Z]{3,10}[A-Z]{3,10}$'
    return bool(re.match(pattern, symbol))


def validate_quantity(quantity, symbol):
    """Validate quantity against symbol's lot size"""
    try:
        qty = float(quantity)
        if qty <= 0:
            return {'valid': False, 'message': 'Quantity must be > 0'}
        
        # In real implementation, check against symbol's minQty, stepSize
        # For now, basic validation
        if qty < 0.001:  # Example minimum
            return {'valid': False, 'message': 'Quantity too small'}
        
        return {'valid': True, 'message': 'Quantity valid'}
    except ValueError:
        return {'valid': False, 'message': 'Quantity must be a number'}


def validate_price(price, current_price=None):
    """Validate price input"""
    try:
        p = float(price)
        if p <= 0:
            return {'valid': False, 'message': 'Price must be > 0'}
        
        if current_price:
            # Check if price is reasonable (within 50% of current price)
            if p < current_price * 0.5 or p > current_price * 1.5:
                return {
                    'valid': False, 
                    'message': f'Price {p} is far from current price {current_price}'
                }
        
        return {'valid': True, 'message': 'Price valid'}
    except ValueError:
        return {'valid': False, 'message': 'Price must be a number'}