# dashboard.py
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
import sys
import datetime 

# 1. ตั้งค่าหน้าเว็บต้องอยู่บรรทัดแรกสุดเท่านั้น! ป้องกัน Fatal Error
st.set_page_config(
    page_title="Venom Bot | AI Trading Dashboard",
    page_icon="🐍",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 2. การตั้งค่า Path เพื่อเชื่อมต่อกับสมองกลใน src
sys.path.append(os.path.join(os.getcwd(), 'src'))
sys.path.append(os.getcwd())
import config as cfg

try:
    from agents.analytics_agent import AnalyticsAgent
except ModuleNotFoundError:
    st.error("❌ ไม่พบโฟลเดอร์ 'src/agents' หรือ Module มีปัญหา")
    st.stop() # หยุดการทำงานถ้าหาไฟล์ไม่เจอ

# 3. Custom CSS (Modern Clean Dark UI สำหรับสาย Engineer)
st.markdown("""
    <style>
    /* พื้นหลังและฟอนต์ */
    .stApp { background-color: #0d1117; color: #c9d1d9; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
    /* กล่อง Metric ให้ดูมีมิติและคลีน */
    div[data-testid="metric-container"] {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 15px 20px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        border-left: 4px solid #2ea043;
    }
    /* Expander กรอบ AI */
    div[data-testid="stExpander"] { background-color: #161b22; border: 1px solid #30363d; border-radius: 8px; }
    /* เส้นคั่น */
    hr { border-color: #30363d; }
    /* สีของ Progress Bar */
    .stProgress > div > div > div > div { background-color: #2ea043; } 
    </style>
    """, unsafe_allow_html=True)

# Header Section
col_title, col_btn = st.columns([4, 1])
with col_title:
    st.title("🐍 Venom Intelligence")
    st.caption("Advanced Real-time Analytics Dashboard | Multi-Agentic System")
with col_btn:
    st.write("") 
    # 🔴 แก้คำเตือนปุ่มรีเฟรช
    if st.button("🔄 อัปเดตข้อมูล (Refresh)"):
        st.rerun()

st.divider()

# 4. จัดการข้อมูล (Data Processing)
CSV_FILE = "trade_history.csv"

if os.path.exists(CSV_FILE):
    df = pd.read_csv(CSV_FILE)
    df['Timestamp'] = pd.to_datetime(df['Timestamp'])
    df = df.sort_values('Timestamp')

    # --- Section 1: Data Calculation (อุดรอยรั่วเรื่อง DRAW) ---
    payout_rate = 0.8
    
    def calculate_pnl(row):
        result = str(row['Result']).upper()
        if result == 'WIN':
            return row['Amount'] * payout_rate
        elif result == 'LOSS':
            return -row['Amount']
        else:
            return 0.0 # กรณี DRAW ไม่ได้ไม่เสีย

    df['Profit_Amt'] = df.apply(calculate_pnl, axis=1)
    df['Equity'] = df['Profit_Amt'].cumsum()
    
    # คำนวณ Drawdown
    df['Peak'] = df['Equity'].cummax()
    df['Drawdown'] = df['Equity'] - df['Peak']

    # --- Section: Daily Target Progress Bar ---
    st.write("### 🎯 ความคืบหน้าเป้าหมายรายวัน (Daily Target)")
    today = datetime.datetime.now().date()
    df_today = df[df['Timestamp'].dt.date == today]
    today_pnl = df_today['Profit_Amt'].sum() if not df_today.empty else 0.0
    
    target = cfg.DAILY_PROFIT_TARGET
    loss_limit = cfg.DAILY_LOSS_LIMIT
    
    if today_pnl >= target:
        st.success(f"🎉 ภารกิจสำเร็จ! วันนี้ทำกำไรทะลุเป้าหมายแล้ว (+${today_pnl:.2f} / ${target:.2f})")
        st.progress(1.0)
    elif today_pnl <= loss_limit:
        st.error(f"💔 โดน Stop Loss รายวันไปแล้ว! หยุดเทรดเพื่อรักษาพอร์ต (${today_pnl:.2f} / ${loss_limit:.2f})")
        st.progress(0.0)
    elif today_pnl > 0:
        progress_pct = min(today_pnl / target, 1.0)
        st.info(f"🔥 กำลังทำรอบ... วันนี้บวกมาแล้ว +${today_pnl:.2f} (ต้องการอีก ${target - today_pnl:.2f} เพื่อถึงเป้า)")
        st.progress(progress_pct)
    else:
        st.warning(f"📉 วันนี้ยังติดลบอยู่ ${today_pnl:.2f} (จุดยอมแพ้ที่ ${loss_limit:.2f})")
        st.progress(0.0)

    st.write("<br>", unsafe_allow_html=True)

    # --- Section 2: Key Metrics ---
    total_trades = len(df)
    win_count = len(df[df['Result'] == 'WIN'])
    loss_count = len(df[df['Result'] == 'LOSS'])
    win_rate = (win_count / (win_count + loss_count) * 100) if (win_count + loss_count) > 0 else 0
    total_pnl = df['Profit_Amt'].sum()
    max_dd = df['Drawdown'].min()

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Trades", f"{total_trades} ไม้", f"{win_count}W - {loss_count}L", delta_color="off")
    m2.metric("Win Rate", f"{win_rate:.2f}%", f"{win_rate-55:.1f}% จากเป้า", delta_color="normal")
    m3.metric("Net Profit", f"${total_pnl:.2f}", f"กำไรสะสมสุทธิ", delta_color="normal" if total_pnl >= 0 else "inverse")
    m4.metric("Max Drawdown", f"${max_dd:.2f}", "ความเสี่ยงสูงสุด", delta_color="inverse")

    st.write("<br>", unsafe_allow_html=True)

    # --- Section 3: Equity Curve & Drawdown Analysis ---
    st.write("### 📈 พอร์ตโฟลิโอ (Equity Curve & Drawdown)")
    fig_equity = go.Figure()
    # เส้นกำไรสีเขียวมรกต
    fig_equity.add_trace(go.Scatter(x=df['Timestamp'], y=df['Equity'], name="Equity ($)", mode='lines', line=dict(color='#2ea043', width=3), fill='tozeroy', fillcolor='rgba(46, 160, 67, 0.1)'))
    # แถบแดง Drawdown
    fig_equity.add_trace(go.Bar(x=df['Timestamp'], y=df['Drawdown'], name="Drawdown ($)", marker_color='rgba(248, 81, 73, 0.4)'))
    
    fig_equity.update_layout(
        template="plotly_dark",
        plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
        xaxis_title="เวลาเทรด", yaxis_title="จำนวนเงินสะสม ($)",
        hovermode="x unified", margin=dict(l=0, r=0, t=30, b=0)
    )
    # 🔴 เอา use_container_width ออก ให้กราฟมันปรับสเกลเอง
    st.plotly_chart(fig_equity)

    st.divider()

    # --- Section 4: AI & Detailed Analytics ---
    c1, c2 = st.columns([1, 1])

    with c1:
        st.write("### 🧠 AI Analyst Report")
        with st.container(border=True):
            analyst = AnalyticsAgent(filename=CSV_FILE)
            st.markdown(f"```text\n{analyst.analyze_performance()}\n```")

    with c2:
        st.write("### 🕒 ความแม่นยำรายชั่วโมง")
        df['Hour'] = df['Timestamp'].dt.hour
        hourly_stats = df.groupby('Hour')['Result'].value_counts().unstack(fill_value=0)
        if 'WIN' in hourly_stats.columns:
            hourly_winrate = (hourly_stats['WIN'] / hourly_stats.sum(axis=1)) * 100
            fig_h = px.bar(hourly_winrate, title="", labels={'value': 'Win Rate %', 'Hour': 'เวลา (ชั่วโมง)'}, color_discrete_sequence=['#58a6ff'])
            fig_h.update_layout(template="plotly_dark", plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
            # 🔴 เอา use_container_width ออกเหมือนกัน
            st.plotly_chart(fig_h)

    st.divider()

    # --- Section 5: Recent Executions (ตารางข้อมูลดิบ) ---
    st.write("### 📝 ประวัติการเทรดล่าสุด")
    
    def color_result(val):
        color = '#2ea043' if val == 'WIN' else '#f85149' if val == 'LOSS' else '#8b949e'
        return f'color: {color}; font-weight: bold'
    
    # 🔴 แก้คำว่า Signal เป็น Direction แล้ว
    display_df = df[['Timestamp', 'Asset', 'Direction', 'Amount', 'Result', 'Profit_Amt']].sort_values('Timestamp', ascending=False)
    
    st.dataframe(
        display_df.style.map(color_result, subset=['Result']),
        width='stretch',  # 🔴 ใช้ width='stretch' ตามมาตรฐานปีนี้เป๊ะๆ
        hide_index=True
    )

else:
    st.info("⏳ รอสัญญาณการเทรด... ระบบจะแสดงกราฟอัตโนมัติเมื่อบอททำกำไรไม้แรกสำเร็จ")