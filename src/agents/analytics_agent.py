# src/agents/analytics_agent.py
import pandas as pd
import os

class AnalyticsAgent:
    def __init__(self, filename="trade_history.csv"):
        self.filename = filename if os.path.exists(filename) else os.path.join(os.getcwd(), filename)

    def analyze_performance(self):
        """
        วิเคราะห์ประสิทธิภาพการเทรดแบบละเอียด ทั้งช่วงเวลา และรายคู่เงิน
        """
        if not os.path.exists(self.filename):
            return "❌ [ANALYST] ไม่พบไฟล์ข้อมูล trade_history.csv กรุณารันบอทเพื่อเก็บข้อมูลก่อน"

        try:
            df = pd.read_csv(self.filename)
            if df.empty:
                return "📭 [ANALYST] ไฟล์ข้อมูลว่างเปล่า ยังไม่มีประวัติการเทรด"

            df['Timestamp'] = pd.to_datetime(df['Timestamp'])
            df['Hour'] = df['Timestamp'].dt.hour
            
            total_trades = len(df)
            wins = len(df[df['Result'] == 'WIN'])
            losses = len(df[df['Result'] == 'LOSS'])
            draws = len(df[df['Result'] == 'DRAW'])
            
            win_rate = (wins / total_trades * 100) if total_trades > 0 else 0
            
            # วิเคราะห์ช่วงเวลาที่ดีที่สุด
            hourly_stats = df.groupby(['Hour', 'Result']).size().unstack(fill_value=0)
            
            if 'WIN' in hourly_stats.columns and hourly_stats['WIN'].sum() > 0:
                hourly_stats['Total'] = hourly_stats.sum(axis=1)
                hourly_stats['WinRate'] = (hourly_stats['WIN'] / hourly_stats['Total']) * 100
                best_hour_val = hourly_stats['WinRate'].idxmax()
                best_rate = hourly_stats['WinRate'].max()
                hour_str = f"{best_hour_val:02d}:00 - {best_hour_val+1:02d}:00"
                advice_str = self._generate_advice(win_rate, best_hour_val)
            else:
                best_rate = 0
                hour_str = "ยังไม่มีข้อมูลไม้ชนะ"
                advice_str = self._generate_advice(win_rate, None)

            # วิเคราะห์คู่เงินที่แม่นที่สุด
            asset_stats = df.groupby(['Asset', 'Result']).size().unstack(fill_value=0)
            if 'WIN' in asset_stats.columns and asset_stats['WIN'].sum() > 0:
                asset_stats['WinRate'] = (asset_stats['WIN'] / asset_stats.sum(axis=1)) * 100
                best_asset = asset_stats['WinRate'].idxmax()
                asset_winrate = asset_stats['WinRate'].max()
            else:
                best_asset = "ยังไม่มีข้อมูล"
                asset_winrate = 0

            report = f"""
====================================
   📊 VENOM BOT PERFORMANCE REPORT
====================================
✅ ภาพรวมระบบ:
   - จำนวนไม้ทั้งหมด: {total_trades} ไม้
   - ชนะ: {wins} | แพ้: {losses} | เสมอ: {draws}
   - Win Rate รวม: {win_rate:.2f}%

⏰ วิเคราะห์ช่วงเวลา:
   - นาทีทอง: {hour_str}
   - Win Rate สูงสุด: {best_rate:.2f}%

💰 วิเคราะห์คู่เงิน:
   - คู่เงินที่แม่นที่สุด: {best_asset}
   - Win Rate รายคู่: {asset_winrate:.2f}%

💡 คำแนะนำจาก AI:
   {advice_str}
====================================
"""
            return report

        except Exception as e:
            return f"⚠️ [ANALYST ERROR] เกิดข้อผิดพลาดในการวิเคราะห์: {e}"

    def _generate_advice(self, win_rate, best_hour):
        """AI ช่วยวิเคราะห์และให้คำแนะนำแบบตรงไปตรงมา"""
        if best_hour is None:
            return "ระบบยังไม่มีข้อมูลชัยชนะเลย สังเกตการณ์ตลาดต่อไป หรือเช็กการตั้งค่าอินดิเคเตอร์ใหม่"
            
        if win_rate > 60:
            return f"ระบบทำงานได้เยี่ยม! แนะนำให้เน้นเทรดช่วง {best_hour:02d}:00 และรักษาแผนวินัยไว้"
        elif 40 <= win_rate <= 60:
            return "ผลงานอยู่ในระดับปานกลาง ลองเช็คข่าวเศรษฐกิจควบคู่เพื่อลดไม้แพ้"
        else:
            return "Win Rate ต่ำกว่าเกณฑ์! ควรหยุดรันระบบจริง และกลับไปทดสอบบนโหมดจำลองก่อน"

if __name__ == "__main__":
    analyst = AnalyticsAgent(filename="trade_history.csv")
    print(analyst.analyze_performance())