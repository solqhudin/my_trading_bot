# src/main.py
import sys
import os
import datetime
import time
import random
import threading
import requests  
import pandas as pd
import mplfinance as mpf

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config as cfg
import core.strategy as stg
from core.iq_manager import IQManager
from utils.logger import TradeLogger
from agents.economic_calendar import EconomicCalendar
from core.market_analyzer import MarketAnalyzer
from core.money_management import MoneyManagement 

# --- Global Variables ---
bot_state = "RUNNING"  
trade_count = 0
win_count = 0
loss_count = 0

# ==========================================
# 📱 TELEGRAM SYSTEM
# ==========================================
def send_telegram(message):
    try:
        url = f"https://api.telegram.org/bot{cfg.TELEGRAM_TOKEN}/sendMessage"
        payload = {"chat_id": cfg.TELEGRAM_CHAT_ID, "text": message}
        requests.post(url, json=payload, timeout=5)
    except: pass

def send_chart_snapshot(df, pair, signal):
    try:
        df_plot = df.tail(40).copy() 
        df_plot['Timestamp'] = pd.to_datetime(df_plot['from'], unit='s')
        df_plot.set_index('Timestamp', inplace=True)
        df_plot.rename(columns={'open':'Open', 'max':'High', 'min':'Low', 'close':'Close', 'volume':'Volume'}, inplace=True)
        
        chart_file = "snapshot.png"
        mpf.plot(df_plot, type='candle', style='charles', title=f"[{pair}] Signal: {signal.upper()}", savefig=chart_file)
        
        url = f"https://api.telegram.org/bot{cfg.TELEGRAM_TOKEN}/sendPhoto"
        with open(chart_file, 'rb') as f:
            requests.post(url, data={"chat_id": cfg.TELEGRAM_CHAT_ID}, files={"photo": f}, timeout=10)
    except Exception as e:
        print(f"⚠️ [CHART ERROR] วาดกราฟไม่สำเร็จ: {e}")

def telegram_command_listener():
    global bot_state
    last_update_id = 0
    while True:
        try:
            url = f"https://api.telegram.org/bot{cfg.TELEGRAM_TOKEN}/getUpdates?offset={last_update_id+1}&timeout=5"
            res = requests.get(url, timeout=10).json()
            
            for item in res.get("result", []):
                last_update_id = item["update_id"]
                msg = item.get("message", {}).get("text", "").lower()
                
                if msg == "/status":
                    send_telegram(f"📊 [STATUS] ตอนนี้บอท: {bot_state}\nสถิติวันนี้: เทรด {trade_count} ไม้ (W:{win_count} / L:{loss_count})")
                elif msg == "/pause":
                    bot_state = "PAUSED"
                    send_telegram("⏸️ [COMMAND] รับทราบ! บอทหยุดเทรดชั่วคราว นั่งทับมือแล้วครับพี่!")
                elif msg == "/resume":
                    bot_state = "RUNNING"
                    send_telegram("▶️ [COMMAND] ลุยต่อ! บอทกลับมาเฝ้ากราฟแล้วครับ!")
                elif msg == "/stop":
                    bot_state = "STOPPED"
                    send_telegram("🛑 [COMMAND] สั่งปิดระบบฉุกเฉิน! ลาก่อนครับพี่!")
                    os._exit(0) 
        except:
            pass
        time.sleep(2)

# ==========================================
# 🧠 CORE SYSTEM
# ==========================================
def check_win_loss(iq_api, order_id):
    print(f"⏳ [SYSTEM] กำลังรอผลลัพธ์ของ Order ID: {order_id}...")
    for _ in range(12): 
        time.sleep(10)
        status, result = iq_api.check_win_v3(order_id)
        if status:
            if result > 0: return "WIN"
            elif result < 0: return "LOSS"
            else: return "DRAW"
    return "UNKNOWN"

def check_auto_stop(last_check_time):
    if time.time() - last_check_time < 60: return last_check_time
    if not os.path.exists("trade_history.csv"): return time.time()
    try:
        df = pd.read_csv("trade_history.csv")
        df['Timestamp'] = pd.to_datetime(df['Timestamp'])
        today = datetime.datetime.now().date()
        df_today = df[df['Timestamp'].dt.date == today]
        if df_today.empty: return time.time()
        
        payout_rate = 0.8
        def calc_pnl(row):
            res = str(row['Result']).upper()
            if res == 'WIN': return float(row['Amount']) * payout_rate
            elif res == 'LOSS': return -float(row['Amount'])
            return 0.0
        
        today_pnl = df_today.apply(calc_pnl, axis=1).sum()
        
        if today_pnl >= cfg.DAILY_PROFIT_TARGET:
            msg = f"🎉 [GOAL] ทะลุเป้า ${today_pnl:.2f}! ปิดบอทไปฉลองกันพี่!"
            send_telegram(msg)
            print(msg)
            os._exit(0)
        elif today_pnl <= cfg.DAILY_LOSS_LIMIT:
            msg = f"🛑 [STOP] ติดลบ ${today_pnl:.2f}! ตัดไฟฉุกเฉินเซฟเงินพี่!"
            send_telegram(msg)
            print(msg)
            os._exit(0)
        return time.time()
    except: return time.time()

# ==========================================
# 🚀 MAIN LOOP
# ==========================================
def start_bot():
    global bot_state, trade_count, win_count, loss_count
    print("🚀 [SYSTEM] Venom Ultimate is starting (Pure Technical Mode)...")
    send_telegram("🐍 [SYSTEM START] บอทเริ่มทำงาน!\n👉 พิมพ์ /status เพื่อดูสถิติ\n👉 พิมพ์ /pause เพื่อหยุดชั่วคราว\n👉 พิมพ์ /resume เพื่อลุยต่อ\n👉 พิมพ์ /stop เพื่อปิดบอท")
    
    iq = IQManager(cfg.IDENTIFIER, cfg.PASSWORD, cfg.MODE)
    logger = TradeLogger()
    calendar = EconomicCalendar()
    mm = MoneyManagement()

    threading.Thread(target=telegram_command_listener, daemon=True).start() 

    if not iq.connect():
        print("❌ [ERROR] Could not connect to IQ Option. Please check config.py")
        send_telegram("❌ [ERROR] เชื่อมต่อ IQ Option ไม่ได้!")
        return

    scanner = MarketAnalyzer(iq.api)
    best_pair, all_reports = scanner.find_best_asset()
    if best_pair: 
        print(f"\n🚀 [RECOMMEND] บอทเลือกเทรดคู่: {best_pair}")
        cfg.ACTIVE_ASSET = best_pair 
    
    last_heartbeat = time.time()
    last_csv_check = 0 
    
    print(f"📡 [MONITOR] กำลังเฝ้าระวังตลาด {cfg.ACTIVE_ASSET} พอร์ต {cfg.MODE}...")

    while True:
        try:
            if bot_state == "PAUSED":
                time.sleep(5)
                continue
            elif bot_state == "STOPPED":
                sys.exit(0)

            if time.time() - last_heartbeat > 3600:
                send_telegram(f"📡 [HOURLY REPORT]\nบอทยังทำงานปกติ\nเทรดไปแล้ว: {trade_count} ไม้\nสถิติ: W:{win_count} | L:{loss_count}")
                last_heartbeat = time.time()

            if not iq.api.check_connect(): 
                print("📶 [RECONNECT] สัญญาณขาดหาย กำลังเชื่อมต่อใหม่...")
                iq.connect()
                
            last_csv_check = check_auto_stop(last_csv_check)

            if not calendar.is_safe_to_trade():
                time.sleep(10)
                continue

            candles = iq.get_data(cfg.ACTIVE_ASSET, period=60, count=1000)
            if candles:
                df = pd.DataFrame(candles)
                tech_signal = stg.get_signal(df)
                
                if tech_signal:
                    print(f"\n🎯 [TECH SIGNAL] ตรวจพบสัญญาณ {tech_signal.upper()} บน {cfg.ACTIVE_ASSET}!")
                    
                    current_payout = iq.get_payout(cfg.ACTIVE_ASSET)
                    if current_payout >= (cfg.PAYOUT_MIN / 100):
                        current_trade_amount = mm.get_next_amount()
                        
                        send_telegram(f"🎯 สัญญาณมา! {tech_signal.upper()} กำลังยิงออเดอร์ ${current_trade_amount}...")
                        
                        check, order_id = iq.place_order(current_trade_amount, cfg.ACTIVE_ASSET, tech_signal, 1)
                        
                        if check:
                            threading.Thread(target=send_chart_snapshot, args=(df.copy(), cfg.ACTIVE_ASSET, tech_signal), daemon=True).start()
                            
                            trade_count += 1
                            trade_result = check_win_loss(iq.api, order_id)
                            print(f"📊 [RESULT] ออเดอร์ {order_id}: {trade_result}")
                            logger.log_trade(cfg.ACTIVE_ASSET, tech_signal, current_trade_amount, "SUCCESS", trade_result)
                            
                            if trade_result == "WIN": win_count += 1
                            elif trade_result == "LOSS": loss_count += 1
                            
                            emoji = "💰" if trade_result == "WIN" else "💀"
                            send_telegram(f"{emoji} จบไม้ที่ {trade_count}: {trade_result} | รอคำนวณ MM ไม้ถัดไป...")
                            last_csv_check = 0 
                            time.sleep(5) 
                        else:
                            print("❌ [FAILED] ไม่สามารถส่งคำสั่งซื้อได้")
                    else:
                        print(f"⚠️ [SKIP] กำไรน้อยเกินไป ({current_payout*100}%)")
            
            time.sleep(random.uniform(1.2, 2.8))

        except Exception as e:
            print(f"\n❗ [CRITICAL ERROR] {e}")
            send_telegram(f"⚠️ [CRITICAL] บอทหลุด: {str(e)}")
            time.sleep(10)

if __name__ == "__main__":
    start_bot()