# config.py
import os
from dotenv import load_dotenv

# สั่งให้โหลดความลับจากไฟล์ .env
load_dotenv(override=True)

# ==========================================
# 1. ส่วนของ API Keys (ดึงจาก .env ปลอดภัย 100%)
# ==========================================
IDENTIFIER = os.getenv("IQ_EMAIL")
PASSWORD = os.getenv("IQ_PASS")
FINNHUB_KEY = os.getenv("FINNHUB_API_KEY") 


# ==========================================
# 2. ส่วนของการเทรด 
# ==========================================
ACTIVE_ASSET = "EURUSD"  
PAYOUT_MIN = 80          
TRADE_AMOUNT = 5         
MODE = "PRACTICE"        

# ==========================================
# 3. Auto-Stop Settings 
# ==========================================
DAILY_PROFIT_TARGET = 50.0  
DAILY_LOSS_LIMIT = -20.0    

# ==========================================
# 4. Money Management Settings 
# ==========================================
MM_MODE = "MARTINGALE" 
MARTINGALE_MULTIPLIER = 2.5  
MARTINGALE_STEPS = 3         
COMPOUND_PERCENT = 0.8

# ==========================================
# 5. Telegram Alert Settings
# ==========================================
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")