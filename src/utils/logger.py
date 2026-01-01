"""
Logging setup and configuration
"""

import logging
import os
from datetime import datetime


def setup_logger(name='binance_bot', log_file='bot.log', level=logging.INFO):
    """Setup and return a logger instance"""
    
    # Create logs directory if it doesn't exist
    os.makedirs('logs', exist_ok=True)
    
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Remove existing handlers to avoid duplicates
    logger.handlers.clear()
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    simple_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    
    # File handler (detailed)
    file_handler = logging.FileHandler(f'logs/{log_file}')
    file_handler.setLevel(level)
    file_handler.setFormatter(detailed_formatter)
    
    # Console handler (simple)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(simple_formatter)
    
    # Add handlers
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger


class TradeLogger:
    """Custom logger for trading activities"""
    
    def __init__(self, logger):
        self.logger = logger
    
    def log_order_placed(self, order_type, symbol, side, quantity, price=None):
        """Log order placement"""
        message = f"{order_type} order placed: {side} {quantity} {symbol}"
        if price:
            message += f" @ {price}"
        self.logger.info(message)
    
    def log_order_filled(self, order_id, symbol, quantity, price):
        """Log order fill"""
        self.logger.info(
            f"Order {order_id} filled: {symbol} {quantity} @ {price}"
        )
    
    def log_error(self, error_type, error_message, details=None):
        """Log error with details"""
        error_log = f"{error_type}: {error_message}"
        if details:
            error_log += f" | Details: {details}"
        self.logger.error(error_log)
    
    def log_api_call(self, endpoint, params, response_time):
        """Log API call details"""
        self.logger.debug(
            f"API Call: {endpoint} | Params: {params} | "
            f"Response time: {response_time:.3f}s"
        )