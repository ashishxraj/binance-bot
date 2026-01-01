# test_bot.py
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

api_key = os.getenv('BINANCE_API_KEY')
api_secret = os.getenv('BINANCE_API_SECRET')

print(f"API Key: {'✓ Set' if api_key else '✗ Missing'}")
print(f"API Secret: {'✓ Set' if api_secret else '✗ Missing'}")

if api_key and api_secret:
    print("\nTesting bot initialization...")
    try:
        from src.bot import BasicBot
        bot = BasicBot()
        print("✓ Bot initialized successfully!")
        
        # Test account info
        info = bot.get_account_info()
        if info:
            print("✓ Account info retrieved successfully")
        else:
            print("✗ Failed to get account info")
            
    except Exception as e:
        print(f"✗ Bot initialization failed: {str(e)}")
else:
    print("\nPlease set your API credentials in the .env file")