# src/agents/economic_calendar.py
import requests
import pandas as pd
from datetime import datetime, timedelta
import config as cfg
import time

class EconomicCalendar:
    def __init__(self):
        self.api_key = cfg.FINNHUB_KEY
        self.base_url = "https://finnhub.io/api/v1/calendar/economic"
        
        # ระบบป้องกันการเรียกข้อมูลซ้ำซาก
        self.cached_events = []
        self.last_fetch_time = 0
        self.cache_duration = 3600 # บันทึกข้อมูลข่าวไว้ 1 ชั่วโมง

    def get_high_impact_events(self):
        current_time = time.time()
        
        # ตรวจสอบว่าข้อมูลในความจำแคชหมดอายุหรือยัง
        if current_time - self.last_fetch_time < self.cache_duration and self.cached_events:
            return self.cached_events

        try:
            params = {"token": self.api_key}
            response = requests.get(self.base_url, params=params, timeout=10)
            
            if response.status_code != 200:
                print(f"⚠️ [CALENDAR] API Error: {response.status_code} (ระบบจะถือว่าปลอดภัยและใช้ข้อมูลเดิม)")
                return self.cached_events

            data = response.json().get('economicCalendar', [])
            
            high_impact = [
                event for event in data 
                if event.get('impact') == 'high' and event.get('country') in ['US', 'EU', 'GB', 'JP', 'AU']
            ]
            
            # อัปเดตข้อมูลใหม่ลงในความจำแคช
            self.cached_events = high_impact
            self.last_fetch_time = current_time
            
            return high_impact
            
        except Exception as e:
            print(f"⚠️ [CALENDAR ERROR] ไม่สามารถดึงข้อมูลข่าวได้: {e}")
            return self.cached_events

    def is_safe_to_trade(self):
        """
        ระบบตรวจสอบความปลอดภัย: 
        - ห้ามเทรดก่อนข่าวออก 30 นาที
        - ห้ามเทรดหลังข่าวออก 15 นาที
        """
        events = self.get_high_impact_events()
        if not events:
            return True 

        now = datetime.now()
        
        for event in events:
            try:
                event_time_str = event.get('time')
                if not event_time_str:
                    continue

                # แปลงเวลาที่ได้จากผู้ให้บริการให้เป็นโครงสร้างเวลา
                event_time_utc = datetime.strptime(event_time_str, '%Y-%m-%d %H:%M:%S')
                
                # บวกเพิ่ม 7 ชั่วโมงเพื่อแปลงเป็นเวลาประเทศไทย
                event_time_local = event_time_utc + timedelta(hours=7)
                
                start_danger = event_time_local - timedelta(minutes=30)
                end_danger = event_time_local + timedelta(minutes=15)

                if start_danger <= now <= end_danger:
                    print(f"\n📢 [NEWS ALERT] ข่าวแรงกำลังมา: {event.get('event')} ({event.get('country')})")
                    print(f"⏰ เวลาข่าว (ไทย): {event_time_local.strftime('%H:%M:%S')} | สถานะ: งดเทรดชั่วคราว")
                    return False
                    
            except Exception:
                continue

        return True

if __name__ == "__main__":
    calendar = EconomicCalendar()
    safe = calendar.is_safe_to_trade()
    print(f"🛡️ Status: {'SAFE TO TRADE' if safe else 'DANGER - DO NOT TRADE'}")