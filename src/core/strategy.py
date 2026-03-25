# src/core/strategy.py
import pandas_ta as ta
import pandas as pd

def get_signal(df):
    """
    Venom Ultimate Fusion Strategy + Pseudo-MTF:
    1. Base: RSI + Bollinger Bands (Reversal)
    2. Trend Filter: EMA 200 (1m) & EMA 1000 (เทียบเท่า EMA 200 บน 5m)
    3. Momentum: MACD Cross 
    4. Price Action: Engulfing
    """
    
    # 🚨 เพิ่มขั้นต่ำเป็น 1000 แท่ง เพื่อให้คำนวณเทรนด์ระดับ 5 นาทีได้
    if df is None or len(df) < 1000:
        return None
        
    try:
        # --- [Section 1: Indicator Calculation] ---
        # ความไว
        df['rsi'] = ta.rsi(df['close'], length=7)
        bb = ta.bbands(df['close'], length=20, std=2)
        
        # กรองเทรนด์ระยะสั้น (1m)
        df['ema12'] = ta.ema(df['close'], length=12)
        df['ema26'] = ta.ema(df['close'], length=26)
        df['ema200'] = ta.ema(df['close'], length=200)

        # 🚀 [NEW] Pseudo-MTF: กรองเทรนด์ภาพใหญ่ (เทียบเท่า EMA 200 บนกราฟ 5 นาที)
        # 1 แท่ง 5 นาที = 5 แท่ง 1 นาที | ดังนั้น 200 * 5 = EMA 1000
        df['ema_macro'] = ta.ema(df['close'], length=1000)
        
        # MACD (12, 26, 9)
        macd = ta.macd(df['close'], fast=12, slow=26, signal=9)
        macd_line = macd['MACD_12_26_9']
        macd_signal = macd['MACDs_12_26_9']

        # --- [Section 2: Data Extraction] ---
        c0 = df['close'].iloc[-1]
        o0 = df['open'].iloc[-1]
        h0 = df['high'].iloc[-1]
        l0 = df['low'].iloc[-1]
        rsi0 = df['rsi'].iloc[-1]
        ema200 = df['ema200'].iloc[-1]
        ema_macro = df['ema_macro'].iloc[-1] # ดึงค่าเทรนด์ภาพใหญ่
        
        # ป้องกันพัง (เช็ค ema_macro เพิ่ม)
        if pd.isna(rsi0) or pd.isna(ema200) or pd.isna(ema_macro) or bb.empty:
            return None
            
        lower_bb = bb['BBL_20_2.0'].iloc[-1]
        upper_bb = bb['BBU_20_2.0'].iloc[-1]
        
        c1 = df['close'].iloc[-2]
        o1 = df['open'].iloc[-2]

        macd_cross_up = macd_line.iloc[-1] > macd_signal.iloc[-1] and macd_line.iloc[-2] <= macd_signal.iloc[-2]
        macd_cross_down = macd_line.iloc[-1] < macd_signal.iloc[-1] and macd_line.iloc[-2] >= macd_signal.iloc[-2]

        # --- [Section 3: Logic Fusion] ---
        
        # 1. Price Action
        is_bullish_engulfing = (c0 > o0) and (c1 < o1) and (c0 > o1) and (o0 <= c1) and (abs(c0-o0) > abs(c1-o1))
        is_bearish_engulfing = (c0 < o0) and (c1 > o1) and (c0 < o1) and (o0 >= c1) and (abs(c0-o0) > abs(c1-o1))

        # 2. 🚀 [NEW] Double Trend Guard (เช็คทั้ง 1 นาทีและ 5 นาทีให้สอดคล้องกัน)
        is_uptrend = (c0 > ema200) and (c0 > ema_macro)
        is_downtrend = (c0 < ema200) and (c0 < ema_macro)

        # --- [Section 4: Final Signal Generation] ---

        if rsi0 < 35 and l0 <= lower_bb and is_uptrend:
            if macd_cross_up or is_bullish_engulfing:
                return "call"

        elif rsi0 > 65 and h0 >= upper_bb and is_downtrend:
            if macd_cross_down or is_bearish_engulfing:
                return "put"

        return None

    except Exception as e:
        print(f"⚠️ [STRATEGY ERROR] {e}")
        return None