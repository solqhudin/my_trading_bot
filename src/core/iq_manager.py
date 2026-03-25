# src/core/iq_manager.py
from iqoptionapi.stable_api import IQ_Option
import time
import logging

# ปิด Logging ที่น่ารำคาญจาก Library
logging.disable(logging.CRITICAL)

class IQManager:
    def __init__(self, email, password, mode="PRACTICE"):
        self.email = email
        self.password = password
        self.mode = mode.upper()
        self.api = IQ_Option(self.email, self.password)

    def connect(self):
        """
        เชื่อมต่อกับ IQ Option และตั้งค่าโหมดพอร์ต (REAL/PRACTICE)
        """
        print(f"🔄 [CONNECTING] กำลังเชื่อมต่อกับ IQ Option...")
        check, reason = self.api.connect()
        
        if not check:
            print(f"❌ [FAILED] การเชื่อมต่อล้มเหลว: {reason}")
            return False
        
        # ตั้งค่าโหมดเงินจริงหรือเงินปลอม
        self.api.change_balance(self.mode)
        
        # เช็คชื่อผู้ใช้เพื่อให้มั่นใจว่าต่อถูกบัญชี
        profile = self.api.get_profile_ansyc()
        name = profile.get('name', 'Unknown User')
        
        print(f"✅ [CONNECTED] บัญชีคุณ: {name}")
        print(f"💰 [BALANCE] โหมด: {self.mode} | ยอดเงินปัจจุบัน: {self.api.get_balance()}$")
        return True

    def check_connection(self):
        """
        ระบบตรวจสอบว่าการเชื่อมต้อยังคงอยู่ไหม ถ้าหลุดให้พยายามต่อใหม่
        """
        if not self.api.check_connect():
            print("\n📶 [RECONNECT] สัญญาณขาดหาย กำลังพยายามเชื่อมต่อใหม่...")
            return self.connect()
        return True

    def get_data(self, asset, period=60, count=100):
        """
        ดึงข้อมูลแท่งเทียนย้อนหลัง
        """
        try:
            if not self.check_connection():
                return None
                
            candles = self.api.get_candles(asset, period, count, int(time.time()))
            if candles:
                return candles
            return None
        except Exception as e:
            print(f"⚠️ [DATA ERROR] ไม่สามารถดึงข้อมูล {asset} ได้: {e}")
            return None

    def get_payout(self, asset):
        """
        เช็คเปอร์เซ็นต์กำไร (Payout) ของคู่เงินนั้นๆ
        """
        try:
            all_profit = self.api.get_all_profit()
            # 🔴 แก้บั๊กตัว s ออกให้แล้ว! บอทจะมองเห็น Payout จริงๆ สักที
            payout = all_profit.get(asset, {}).get("turbo", 0)
            return payout
        except:
            return 0

    def place_order(self, amount, asset, direction, duration=1):
        """
        ฟังก์ชันส่งคำสั่งซื้อ (Buy/Sell) และคืนค่า Order ID
        """
        try:
            if not self.check_connection():
                return False, None
            
            # แปลงทิศทางให้เป็น lowercase ตามที่ API ต้องการ (call/put)
            direction = direction.lower()
            
            print(f"🔔 [ORDER] กำลังส่งคำสั่ง {direction.upper()} | {asset} | {amount}$")
            
            check, id = self.api.buy(amount, asset, direction, duration)
            
            if check:
                return True, id
            else:
                print(f"❌ [REJECTED] โบรกเกอร์ปฏิเสธคำสั่งซื้อ")
                return False, None
        except Exception as e:
            print(f"⚠️ [ORDER ERROR] เกิดข้อผิดพลาดขณะส่งคำสั่ง: {e}")
            return False, None

    def get_order_result(self, order_id):
        """
        ตรวจสอบผลลัพธ์ของออเดอร์ (WIN/LOSS/DRAW)
        """
        try:
            # วนลูปเช็คผลจนกว่าจะได้ (ปกติไม้ 1 นาที จะได้ผลหลังจบแท่ง)
            for _ in range(10):  # พยายามเช็ค 10 ครั้ง
                status, result = self.api.check_win_v3(order_id)
                if status:
                    if result > 0: return "WIN"
                    elif result < 0: return "LOSS"
                    else: return "DRAW"
                time.sleep(2)
            return "UNKNOWN"
        except:
            return "UNKNOWN"