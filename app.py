import streamlit as st
import websocket, json, time
from collections import Counter
import statistics
import pandas as pd

st.set_page_config(page_title="Little Lion V7 Executive + Circles", layout="wide", page_icon="🦁")

st.markdown("""
<style>
.block-container {padding-top: 1rem;}
.exec-header {background: linear-gradient(90deg, #0a0a0a, #1a1a00); border:1px solid #2a2a00; padding:18px 22px; border-radius:18px; margin-bottom:10px;}
.kpi-card {background:#121212; border:1px solid #242424; border-radius:16px; padding:14px 16px;}
.signal-high {background: linear-gradient(135deg, #1f1a00, #3a2e00); border:2px solid #facc15; border-radius:22px; padding:22px; text-align:center; box-shadow: 0 0 25px rgba(250,204,21,0.25);}
.signal-wait {background:#141414; border:1px dashed #333; border-radius:22px; padding:22px; text-align:center;}
.countdown-bg {background:#1e1e1e; border-radius:12px; height:28px; overflow:hidden; border:1px solid #333;}
.countdown-fill {height:100%; background: linear-gradient(90deg, #facc15, #f59e0b); transition: width 0.4s ease;}
.circle {width:86px; height:86px; border-radius:50%; display:flex; flex-direction:column; align-items:center; justify-content:center; font-weight:900; border:3px solid; margin:4px;}
.vol-low {color:#22c55e; font-weight:800} .vol-med {color:#eab308; font-weight:800} .vol-high {color:#ef4444; font-weight:800}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="exec-header"><h2 style="margin:0;">🦁 LITTLE LION V7 EXECUTIVE <span style="color:#facc15;">CIRCLES EDITION</span></h2><span style="color:#888; font-size:12px;">Analysis | Digit Circles | Market | Volatility | Signal | Countdown Bar | R Index | 1H Index | Jump</span></div>', unsafe_allow_html=True)

ALL_MARKETS = {
    "R_10": "R_10", "R_25": "R_25", "R_50": "R_50", "R_75": "R_75", "R_100 [BEST DIGITS]": "R_100",
    "1HZ10V [1H]": "1HZ10V", "1HZ25V": "1HZ25V", "1HZ50V": "1HZ50V", "1HZ75V": "1HZ75V", "1HZ100V [BEST 1H]": "1HZ100V",
    "JD10 [Jump]": "JD10", "JD25": "JD25", "JD50": "JD50", "JD75": "JD75", "JD100 [BEST ONLY UPS]": "JD100",
    "BOOM1000": "BOOM1000", "CRASH1000": "CRASH1000"
}
selected_label = st.sidebar.selectbox("Main Market for Deep Analysis", list(ALL_MARKETS.keys()), index=4)
SYMBOL_MAIN = ALL_MARKETS[selected_label]
mode = st.sidebar.selectbox("Contract Mode", ["AUTO Best Edge","Matches/Differs","Even/Odd","Over/Under","Only Ups/Downs","Rise/Fall","Accumulator"], 0)
conf_limit = st.sidebar.slider("Min Confidence for ENTER NOW", 50, 90, 70)

def get_digit(p):
    try: return int(f"{float(p):.2f}"[-1])
    except: return int(str(p)[-1])

def fetch_history(sym, count=100):
    try:
        ws = websocket.create_connection("wss://ws.binaryws.com/websockets/v3?app_id=1089", timeout=6)
        ws.send(json.dumps({"ticks_history": sym, "count": count, "end": "latest", "style": "ticks"}))
        while True:
            d = json.loads(ws.recv())
            if "history" in d:
                ws.close(); return d["history"]["prices"]
            if "error" in d:
                ws.close(); return []
    except: return []

@st.fragment(run_every=1)
def countdown_bar():
    sec = 8 - (int(time.time()) % 8)
    pct = int(sec / 8 * 100)
    status = "ENTER NOW WINDOW" if sec >=5 else "PREPARE" if sec>=2 else "WAIT NEXT"
    color = "#22c55e" if sec>=5 else "#eab308" if sec>=2 else "#777"
    st.markdown(f"**⏳ ENTRY COUNTDOWN - LIVE DERIV DATA** : {sec}s left — <span style='color:{color}; font-weight:800'>{status}</span> | Signal Graph below", unsafe_allow_html=True)
    st.markdown(f'<div class="countdown-bg"><div class="countdown-fill" style="width:{pct}%"></div></div>', unsafe_allow_html=True)

countdown_bar()

@st.fragment(run_every=2)
def executive_panel():
    prices = fetch_history(SYMBOL_MAIN, 120)
    if len(prices) < 30:
        st.warning(f"Connecting to Deriv live feed {SYMBOL_MAIN} ... retrying")
        return
    digits = [get_digit(p) for p in prices]
    dirs = ["up" if prices[i]>prices[i-1] else "down" if prices[i]<prices[i-1] else "same" for i in range(1,len(prices))]
    cnt = Counter(digits[-100:])
    cnt_list = [cnt.get(i,0) for i in range(10)]
    rev = digits[::-1]
    last_seen = {d: rev.index(d) if d in rev else 100 for d in range(10)}
    even = sum(1 for d in digits[-100:] if d%2==0)
    odd = 100-even
    over = sum(1 for d in digits[-100:] if d>4)
    ups = dirs[-100:].count("up")
    downs = dirs[-100:].count("down")
    cold = min(cnt_list); cold_d = cnt_list.index(cold)
    hot = max(cnt_list); hot_d = cnt_list.index(hot)
    sd = statistics.pstdev(prices[-50:])
    vol = min(100, (sd/prices[-1]*10000)*5) if prices[-1]!=0 else 0
    sma20 = sum(prices[-20:])/20
    sma50 = sum(prices[-50:])/50
    vol_status = "LOW - GOOD FOR ACCU" if vol<40 else "MED" if vol<70 else "HIGH - SKIP ACCU"
    vol_class = "vol-low" if vol<40 else "vol-med" if vol<70 else "vol-high"

    # Rank digits for circles colors - MOST GREEN, 2ND BLUE, LEAST RED, 2ND LEAST YELLOW
    sorted_enumerated = sorted(enumerate(cnt_list), key=lambda x: x[1], reverse=True)
    most_digit = sorted_enumerated[0][0]
    second_most_digit = sorted_enumerated[1][0]
    least_digit = sorted_enumerated[-1][0]
    second_least_digit = sorted_enumerated[-2][0]

    # Signal logic - AUTO
    cands = []
    cands.append({"sig":f"DIFFERS {cold_d}", "conf":min(90,50+last_seen[cold_d]), "reason":f"Cold {cold_d} {cold}% missing {last_seen[cold_d]}t | Hot {hot_d} {hot}%"})
    cands.append({"sig":"EVEN" if even>=50 else "ODD", "conf":max(even,odd), "reason":f"Even {even}% Odd {odd}% Last 5: {digits[-5:]}"})
    cands.append({"sig":"OVER 4" if over>=50 else "UNDER 5", "conf":max(over,100-over), "reason":f"Over {over}% Under {100-over}%"})
    cands.append({"sig":"ONLY UPS" if ups>=downs else "ONLY DOWNS", "conf":max(ups,downs), "reason":f"Up {ups}% Down {downs}% Best JD100 2 ticks"})
    cands.append({"sig":"RISE" if sma20>sma50 else "FALL", "conf":62, "reason":f"SMA20 {sma20:.2f} SMA50 {sma50:.2f}"})
    cands.append({"sig":"ACCU BUY SAFE" if vol<40 else "ACCU SKIP", "conf":75 if vol<40 else 35, "reason":f"Vol {vol:.1f}% {vol_status}"})
    if mode=="Matches/Differs": best=cands[0]
    elif mode=="Even/Odd": best=cands[1]
    elif mode=="Over/Under": best=cands[2]
    elif mode=="Only Ups/Downs": best=cands[3]
    elif mode=="Rise/Fall": best=cands[4]
    elif mode=="Accumulator": best=cands[5]
    else: best=max(cands, key=lambda x: x["conf"])

    k1,k2,k3,k4,k5 = st.columns(5)
    k1.metric("LIVE PRICE", f"{prices[-1]}", dirs[-1].upper())
    k2.metric("LAST DIGIT", digits[-1])
    k3.metric("CONFIDENCE", f"{best['conf']}%", best['sig'])
    k4.markdown(f'<div class="kpi-card">Volatility<br><span class="{vol_class}">{vol:.1f}%</span><br><span style="font-size:11px;color:#888">{vol_status}</span></div>', unsafe_allow_html=True)
    k5.metric("ENTRY PRICE", f"@ {prices[-1]}", SYMBOL_MAIN)

    if best['conf'] >= conf_limit and "SKIP" not in best['sig']:
        st.markdown(f'<div class="signal-high"><div style="font-size:11px; letter-spacing:4px; color:#aaa;">LION SIGNAL ENGINE - EXECUTIVE</div><div style="font-size:38px; font-weight:900; color:#facc15; margin-top:8px;">🦁 {best["sig"]}</div><div style="font-size:13px; color:#ddd; margin-top:6px;">{best["reason"]} | Live Deriv Data | Graph below</div><div style="margin-top:14px;"><span style="background:#facc15; color:#000; padding:8px 18px; border-radius:24px; font-weight:900;">{best["conf"]}% - ENTER NOW - {8-int(time.time())%8}s window</span></div></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="signal-wait"><div style="font-size:11px; letter-spacing:4px; color:#666;">LION SIGNAL ENGINE</div><div style="font-size:26px; font-weight:900; margin-top:8px;">{best["sig"]} | {best["conf"]}% | WAIT</div><div style="font-size:12px; color:#888; margin-top:6px;">{best["reason"]}</div></div>', unsafe_allow_html=True)

    st.write("## 🔵🟢🔴🟡 Deriv Digit Circles Analysis - Live %")
    st.caption("Green = Most appearing, Blue = 2nd Most, Red = Least appearing, Yellow = 2nd Least - Live from Deriv ticks")
    
    circles_html = '<div style="display:flex; flex-wrap:wrap; gap:10px; justify-content:center; padding:12px; background:#0f0f0f; border-radius:16px; border:1px solid #222;">'
    for d in range(10):
        pct = cnt_list[d]
        # Default grey
        border = "#3f3f46"; bg = "rgba(39,39,42,0.7)"; txt = "#a1a1aa"; badge = ""
        if d == most_digit:
            border = "#22c55e"; bg = "rgba(34,197,94,0.18)"; txt = "#22c55e"; badge = "MOST"
        elif d == second_most_digit:
            border = "#3b82f6"; bg = "rgba(59,130,246,0.18)"; txt = "#60a5fa"; badge = "2ND MOST"
        elif d == least_digit:
            border = "#ef4444"; bg = "rgba(239,68,68,0.18)"; txt = "#ef4444"; badge = "LEAST"
        elif d == second_least_digit:
            border = "#eab308"; bg = "rgba(234,179,8,0.18)"; txt = "#facc15"; badge = "2ND LEAST"
        circles_html += f'''
        <div style="text-align:center;">
          <div class="circle" style="border-color:{border}; background:{bg}; color:{txt};">
            <div style="font-size:22px;">{d}</div>
            <div style="font-size:14px;">{pct}%</div>
          </div>
          <div style="font-size:10px; color:{txt}; font-weight:700; margin-top:4px;">{badge}<br>{last_seen[d]} ticks ago</div>
        </div>
        '''
    circles_html += '</div>'
    st.markdown(circles_html, unsafe_allow_html=True)

    c_left, c_right = st.columns([1.1, 0.9])
    with c_left:
        st.write(f"**📊 Digit % Bars - {selected_label} - Last 100 Ticks**")
        for i in range(10):
            bar_color = "Green MOST" if i==most_digit else "Blue 2ND" if i==second_most_digit else "Red LEAST" if i==least_digit else "Yellow 2ND LEAST" if i==second_least_digit else ""
            st.progress(cnt_list[i], text=f"Digit {i}: {cnt_list[i]}% | Seen {last_seen[i]}t ago {bar_color}")
        st.write(f"Even {even}% | Odd {odd}% | Over {over}% | Up {ups}% Down {downs}%")
    with c_right:
        st.write(f"**📈 Live Graph - {SYMBOL_MAIN} - Top-Notch**")
        st.line_chart(prices[-80:])
        st.info(f"HOT: {hot_d} {hot}% | COLD DIFFER: {cold_d} {cold}% missing {last_seen[cold_d]} ticks - Best for Differs {cold_d}")

executive_panel()

@st.fragment(run_every=15)
def volatility_dashboard():
    st.divider()
    st.subheader("🔥 Volatility Show - All Markets - R Index | 1H Index | Jump")
    rows=[]
    for label, code in ALL_MARKETS.items():
        prices = fetch_history(code, 50)
        if len(prices)<20: continue
        sd = statistics.pstdev(prices[-30:])
        vol = min(100,(sd/prices[-1]*10000)*5) if prices[-1]!=0 else 0
        digit = get_digit(prices[-1])
        dirs = ["up" if prices[i]>prices[i-1] else "down" for i in range(1,len(prices))]
        ups = dirs[-30:].count("up")
        trend = "BULL" if ups>18 else "BEAR" if ups<12 else "RANGE"
        status = "LOW GOOD ACCU" if vol<40 else "MED" if vol<70 else "HIGH SKIP"
        rows.append({"Market":label, "Code":code, "Price":prices[-1], "Last Digit":digit, "Vol %":round(vol,1), "Trend":trend, "Status":status})
        time.sleep(0.1)
    if rows:
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.caption("Green LOW <40% = Safe for Accumulators 1-2% | Red HIGH >70% = Skip Accu, use Digits / Only Ups. JD100 = Only Ups 2 ticks best.")

volatility_dashboard()
st.caption("Educational only. Not financial advice. Live Deriv data. Test on DEMO.")
