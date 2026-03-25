# src/utils/logger.py
import csv
from datetime import datetime
import os

class TradeLogger:
    def __init__(self, filename="trade_history.csv"): # แก้ไขเส้นทางไฟล์ให้ตรงกับโมดูลอื่น
        self.filename = filename
        if not os.path.exists(self.filename):
            with open(self.filename, mode='w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['Timestamp', 'Asset', 'Direction', 'Amount', 'Status', 'Result'])

    def log_trade(self, asset, direction, amount, status, result="PENDING"):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(self.filename, mode='a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([now, asset, direction, amount, status, result])
        print(f"📝 [LOGGER] บันทึกข้อมูลแล้ว: {direction} | ผลลัพธ์: {result}")