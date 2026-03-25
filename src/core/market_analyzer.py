# src/core/market_analyzer.py
import pandas_ta as ta
import pandas as pd
import time
from datetime import datetime

class MarketAnalyzer:
    def __init__(self, iq_api):
        self.api = iq_api
        # รายชื่อคู่เงินและสินทรัพย์ที่มีสภาพคล่องสูง 
        # เพิ่มคู่เงินที่ผันผวนดีในช่วงเวลาต่างๆ เพื่อให้ AI มีตัวเลือกที่หลากหลาย
        self.assets = [
            "EURUSD", "GBPUSD", "USDJPY", "EURJPY", 
            "AUDUSD", "USDCAD", "EURGBP", "BTCUSD"
        ]

    def find_best_asset(self):
        """
        วิเคราะห์ตลาดแบบองค์รวม เพื่อแนะนำคู่เงินที่ 'ทำเงินได้จริง' ณ วินาทีนั้น
        """
        best_asset = None
        high_score = -1
        report = []

        print(f"\n🔎 [AI SCANNER] เริ่มสแกนตลาดมหาภาค ({datetime.now().strftime('%H:%M:%S')})")
        
        # 1. ดึงค่า Payout ล่าสุด (สำคัญมาก: ถ้าจ่ายต่ำกว่า 75% เราจะไม่มองเด็ดขาด)
        all_profits = self.api.get_all_profit()

        for asset_name in self.assets:
            # ตรวจสอบตลาดปกติ และ OTC อัตโนมัติ
            asset = asset_name + "-OTC" if (asset_name + "-OTC") in all_profits else asset_name
            
            payout = all_profits.get(asset, {}).get("turbo", 0)
            if payout < 0.75: # กรองขั้นต่ำ 75% เพื่อความคุ้มค่าของ Risk/Reward
                continue

            try:
                # 2. ดึงข้อมูลแท่งเทียน (ใช้ 100 แท่งเพื่อความแม่นยำของ Indicator)
                # ใช้ time.time() เพื่อให้ได้ข้อมูลวินาทีล่าสุดจริงๆ
                candles = self.api.get_candles(asset, 60, 100, time.time())
                
                if not candles or len(candles) < 50:
                    continue
                
                df = pd.DataFrame(candles)
                
                # 3. คำนวณ Technical Indicators แบบ Advance
                # ADX: เช็คความแรงของเทรนด์ (Trend Strength)
                adx_df = ta.adx(df['high'], df['low'], df['close'], length=14)
                if adx_df is None or adx_df.empty:
                    continue
                
                current_adx = adx_df['ADX_14'].iloc[-1]
                
                # RSI: เช็คภาวะซื้อมาก/ขายมากเกินไป (Overbought/Oversold)
                rsi_series = ta.rsi(df['close'], length=14)
                current_rsi = rsi_series.iloc[-1] if not rsi_series.empty else 50
                
                # ATR: เช็คความผันผวน (Volatility) เพื่อดูว่ากราฟขยับไหม
                atr_series = ta.atr(df['high'], df['low'], df['close'], length=14)
                current_atr = atr_series.iloc[-1] if not atr_series.empty else 0

                # 4. Scoring Logic (สูตรคำนวณคะแนนอัจฉริยะ)
                # เราชอบ: Payout สูง + เทรนด์แรง (ADX สูง) + กราฟไม่นิ่ง (ATR มีค่า)
                # เราเลี่ยง: กราฟนิ่งเกินไป หรือ Payout ต่ำ
                
                # คะแนนฐานจาก ADX (Trend) และ Payout (Profit)
                score = (current_adx * 0.5) + (payout * 100 * 0.5)
                
                # --- กฎการปรับจูนคะแนน (Fine-tuning) ---
                # กฎที่ 1: ถ้า ADX > 25 (เทรนด์ชัดเจนมาก) ให้โบนัสพิเศษ
                if current_adx > 25:
                    score += 10
                
                # กฎที่ 2: ถ้า RSI อยู่ในโซนอันตราย (Extreme OB/OS) ให้ลดคะแนน (ความเสี่ยงกราฟย้อนกลับ)
                if current_rsi > 75 or current_rsi < 25:
                    score -= 15
                
                # กฎที่ 3: กรองกราฟตาย (Low Volatility)
                if current_atr <= 0:
                    score = 0

                report.append({
                    "asset": asset, 
                    "score": round(score, 2), 
                    "payout": round(payout * 100, 2),
                    "adx": round(current_adx, 2),
                    "rsi": round(current_rsi, 2),
                    "status": "🔥 RECOMMENDED" if score > 55 else "⏳ WAITING"
                })

                if score > high_score:
                    high_score = score
                    best_asset = asset

            except Exception:
                continue

        # 5. สรุปรายงานและส่งออก
        report = sorted(report, key=lambda x: x['score'], reverse=True)
        
        print(f"📊 สแกนเสร็จสิ้น! พบโอกาส {len(report)} รายการ")
        
        if not best_asset and report:
            best_asset = report[0]['asset']
            
        return best_asset, report