# test_system.py
import config as cfg
# เพิ่ม src. นำหน้า เพื่อให้ Python วิ่งเข้าไปหาในโฟลเดอร์ src
from src.core.iq_manager import IQManager 
from src.agents.ai_agents import TradingAgent
from src.agents.economic_calendar import EconomicCalendar

import os
from dotenv import load_dotenv
load_dotenv(override=True)
print(f"DEBUG: Gemini Key ที่ระบบเห็นคือ -> {os.getenv('GEMINI_API_KEY')[:10]}...")
print(f"DEBUG: Finnhub Key ที่ระบบเห็นคือ -> {os.getenv('FINNHUB_API_KEY')[:10]}...")

def run_test():
    print("🧪 [TEST] เริ่มตรวจสอบความพร้อมของระบบ...")
    
    # 1. เช็ค IQ Option
    iq = IQManager(cfg.IDENTIFIER, cfg.PASSWORD, cfg.MODE)
    if iq.connect():
        print("✅ IQ Option: Connected!")
    
    # 2. เช็ค Gemini AI & News API
    try:
        ai = TradingAgent()
        sentiment = ai.get_market_sentiment("EURUSD")
        print(f"✅ AI Agents: Connected! (Test Sentiment: {sentiment})")
    except Exception as e:
        print(f"❌ AI Agents: Error! ({e})")
        
    # 3. เช็ค Economic Calendar
    try:
        cal = EconomicCalendar()
        safe = cal.is_safe_to_trade()
        print(f"✅ Economic Calendar: Working! (Safe Status: {safe})")
    except Exception as e:
        print(f"❌ Calendar: Error! ({e})")

if __name__ == "__main__":
    run_test()