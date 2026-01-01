"""
Configuration management for the trading bot
"""

import os
import json
from dotenv import load_dotenv
from pathlib import Path


class Config:
    """Configuration manager for the trading bot"""
    
    DEFAULT_CONFIG = {
        'api_settings': {
            'testnet': True,
            'base_url': 'https://testnet.binancefuture.com',
            'timeout': 30,
            'recv_window': 5000
        },
        'trading_settings': {
            'default_symbol': 'BTCUSDT',
            'default_quantity': 0.001,
            'max_position_size': 0.1,
            'max_open_orders': 10
        },
        'risk_settings': {
            'max_daily_loss_percent': 2.0,
            'max_position_percent': 10.0,
            'stop_loss_percent': 2.0,
            'take_profit_percent': 3.0
        },
        'logging_settings': {
            'log_level': 'INFO',
            'log_file': 'bot.log',
            'max_log_size_mb': 10,
            'backup_count': 5
        },
        'strategy_settings': {
            'twap_default_slices': 10,
            'grid_default_levels': 5,
            'oco_default_spread_percent': 1.0
        }
    }
    
    def __init__(self, config_path=None):
        """Initialize configuration"""
        self.config_path = config_path or 'config.json'
        self.env_loaded = False
        self.config = self.DEFAULT_CONFIG.copy()
        
        # Load environment variables
        self.load_environment()
        
        # Load config file if exists
        self.load_config_file()
    
    def load_environment(self):
        """Load configuration from environment variables"""
        load_dotenv()  # Load .env file if exists
        
        # API credentials
        api_key = os.getenv('BINANCE_API_KEY')
        api_secret = os.getenv('BINANCE_API_SECRET')
        
        if api_key and api_secret:
            self.config['api_settings']['api_key'] = api_key
            self.config['api_settings']['api_secret'] = api_secret
            self.env_loaded = True
        
        # Override other settings from environment
        testnet = os.getenv('USE_TESTNET')
        if testnet is not None:
            self.config['api_settings']['testnet'] = testnet.lower() == 'true'
        
        log_level = os.getenv('LOG_LEVEL')
        if log_level:
            self.config['logging_settings']['log_level'] = log_level
        
        default_symbol = os.getenv('DEFAULT_SYMBOL')
        if default_symbol:
            self.config['trading_settings']['default_symbol'] = default_symbol
    
    def load_config_file(self):
        """Load configuration from JSON file"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    file_config = json.load(f)
                
                # Deep merge with default config
                self._merge_configs(self.config, file_config)
                print(f"Loaded configuration from {self.config_path}")
        except Exception as e:
            print(f"Warning: Could not load config file: {str(e)}")
    
    def _merge_configs(self, base, update):
        """Recursively merge update config into base config"""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_configs(base[key], value)
            else:
                base[key] = value
    
    def save_config(self):
        """Save current configuration to file"""
        try:
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
            print(f"Configuration saved to {self.config_path}")
        except Exception as e:
            print(f"Error saving config: {str(e)}")
    
    def get_api_credentials(self):
        """Get API credentials"""
        api_settings = self.config['api_settings']
        return {
            'api_key': api_settings.get('api_key'),
            'api_secret': api_settings.get('api_secret'),
            'testnet': api_settings.get('testnet', True),
            'base_url': api_settings.get('base_url')
        }
    
    def get_trading_settings(self):
        """Get trading settings"""
        return self.config['trading_settings']
    
    def get_risk_settings(self):
        """Get risk management settings"""
        return self.config['risk_settings']
    
    def get_logging_settings(self):
        """Get logging settings"""
        return self.config['logging_settings']
    
    def get_strategy_settings(self):
        """Get strategy-specific settings"""
        return self.config['strategy_settings']
    
    def get_setting(self, path, default=None):
        """Get a specific setting using dot notation path"""
        keys = path.split('.')
        value = self.config
        
        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default
    
    def update_setting(self, path, value):
        """Update a specific setting using dot notation path"""
        keys = path.split('.')
        config = self.config
        
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        
        config[keys[-1]] = value
    
    def validate_config(self):
        """Validate configuration"""
        errors = []
        
        # Check API credentials
        api_creds = self.get_api_credentials()
        if not api_creds['api_key'] or not api_creds['api_secret']:
            errors.append("API key and secret are required")
        
        # Check trading settings
        trading = self.get_trading_settings()
        if trading['max_position_size'] <= 0:
            errors.append("Max position size must be positive")
        
        # Check risk settings
        risk = self.get_risk_settings()
        if risk['max_daily_loss_percent'] <= 0:
            errors.append("Max daily loss must be positive")
        
        return errors
    
    def create_sample_env_file(self):
        """Create a sample .env file for user"""
        sample_env = """# Binance API Configuration
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here
USE_TESTNET=true

# Trading Configuration
DEFAULT_SYMBOL=BTCUSDT
LOG_LEVEL=INFO

# Risk Management
MAX_DAILY_LOSS_PERCENT=2.0
MAX_POSITION_PERCENT=10.0
"""
        
        env_path = '.env.sample'
        with open(env_path, 'w') as f:
            f.write(sample_env)
        
        print(f"Sample environment file created: {env_path}")
        return env_path
    
    def get(self, key, default=None):
        """Get a value from config using dot notation"""
        return self.get_setting(key, default)


def load_config():
    """Load and return configuration"""
    config = Config()
    
    # Validate configuration
    errors = config.validate_config()
    if errors:
        print("Configuration errors:")
        for error in errors:
            print(f"  - {error}")
        
        if not config.env_loaded:
            print("\nPlease create a .env file with your API credentials:")
            config.create_sample_env_file()
    
    return config.config  # Return the config dict, not the Config object


# Create alias function for backward compatibility
get_config = load_config


if __name__ == "__main__":
    # Test configuration
    config_data = load_config()
    
    print("Current Configuration:")
    print(json.dumps(config_data, indent=2))