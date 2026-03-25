# src/core/money_management.py
import pandas as pd
import os
import config as cfg

class MoneyManagement:
    def __init__(self, csv_file="trade_history.csv"):
        self.csv_file = csv_file

    def get_next_amount(self):
        # 1. โหมดคงที่ (Fixed)
        if cfg.MM_MODE == "FIXED":
            return float(cfg.TRADE_AMOUNT)

        # 2. กรณีไม่มีไฟล์ประวัติ ให้เริ่มที่ฐานเงินทุน
        if not os.path.exists(self.csv_file):
            return float(cfg.TRADE_AMOUNT)

        try:
            df = pd.read_csv(self.csv_file)
            if df.empty: 
                return float(cfg.TRADE_AMOUNT)
            
            # ดึงข้อมูลไม้ล่าสุด
            last_trade = df.iloc[-1]
            last_result = str(last_trade['Result']).upper() # ป้องกันเรื่องพิมพ์เล็ก/ใหญ่
            last_amount = float(last_trade['Amount'])

            # --- โหมด MARTINGALE (Semi-Martingale Style) ---
            if cfg.MM_MODE == "MARTINGALE":
                
                if last_result == "LOSS":
                    # นับจำนวนครั้งที่แพ้ติดกันล่าสุด
                    consecutive_losses = 0
                    results_list = df['Result'].tolist()
                    for res in reversed(results_list):
                        if str(res).upper() == "LOSS": 
                            consecutive_losses += 1
                        elif str(res).upper() == "DRAW": 
                            continue # ถ้าเสมอ ให้ข้ามไปนับไม้ก่อนหน้า (ไม่ล้างค่า)
                        else: 
                            break # ถ้าชนะ ให้หยุดนับ
                    
                    # คำนวณยอดทบ
                    calculated_amount = last_amount * cfg.MARTINGALE_MULTIPLIER
                    
                    # เช็คเพดานความเสี่ยง (Ceiling)
                    if consecutive_losses >= cfg.MARTINGALE_STEPS:
                        print(f"⚠️ [MM] Risk Ceiling Hit! Holding at: ${last_amount}")
                        return last_amount 
                    
                    return calculated_amount
                
                elif last_result == "DRAW":
                    # ถ้าเสมอ ให้ใช้จำนวนเงินเดิมยิงซ้ำ (ไม่ทบและไม่รีเซ็ต)
                    print(f"⚖️ [MM] Result was DRAW. Re-trading with: ${last_amount}")
                    return last_amount

                else:
                    # ถ้าชนะ (WIN) กลับไปเริ่มที่ยอดเริ่มต้น
                    return float(cfg.TRADE_AMOUNT)

        except Exception as e:
            print(f"⚠️ [MM ERROR] Critical Failure: {e}")
            return float(cfg.TRADE_AMOUNT)
        
        return float(cfg.TRADE_AMOUNT)