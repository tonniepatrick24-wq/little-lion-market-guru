import streamlit as st
import websocket, json, time
from collections import Counter
import statistics

st.set_page_config(page_title="Little Lion Guru V4 PRO", layout="wide", page_icon="🦁")
st.title("🦁 LITTLE LION MARKET GURU V4.1 PRO - LIVE")
st.caption("LIVE Deriv Data - R Index | 1H Index | Jump | Boom Crash | Rise/Fall | Matches/Differs | Only Ups/Downs | Accumulators")

# Market Map - so volatilities work 100%
markets = {
    "Volatility 10 [R_10]": "R_10",
    "Volatility 25 [R_25]": "R_25",
    "Volatility 50 [R_50]": "R_50",
    "Volatility 75 [R_75]": "R_75",
    "Volatility 100 [R_100] - BEST FOR DIGITS": "R_100",
    "Volatility 10 (1s) [1HZ10V] - 1H Index": "1HZ10V",
    "Volatility 25 (1s) [1HZ25V]": "1HZ25V",
    "Volatility 50 (1s) [1HZ50V]": "1HZ50V",
    "Volatility 75 (1s) [1HZ75V]": "1HZ75V",
    "Volatility 100 (1s) [1HZ100V] - BEST 1H": "1HZ100V",
    "Jump 10 [JD10]": "JD10",
    "Jump 25 [JD25]": "JD25",
    "Jump 50 [JD50]": "JD50",
    "Jump 75 [JD75]": "JD75",
    "Jump 100 [JD100] - BEST FOR ONLY UPS": "JD100",
    "Boom 1000 [BOOM1000]": "BOOM1000",
    "Crash 1000 [CRASH1000]": "CRASH1000",
    "Step Index [STEPINDX]": "STEPINDX",
}

label = st.sidebar.selectbox("Market", list(markets.keys()), index=4)
symbol = markets[label]

contract_mode = st.sidebar.selectbox("Contract Type", ["AUTO Best Edge","Matches / Differs","Even / Odd","Over / Under","Only Ups / Only Downs","Rise / Fall","Accumulator"], index=0)
expiry = st.sidebar.selectbox("Expiry for Reference", ["2 Ticks - Only Ups/Downs","5 Ticks - Digits","10 Ticks - Accumulator"], index=1)
conf_limit = st.sidebar.slider("Min Confidence for ENTER NOW", 50, 90, 70)

def get_digit(p):
    try: return int(f"{float(p):.2f}"[-1])
    except: return int(str(p)[-1])

def fetch_history(sym, count=120):
    try:
        ws = websocket.create_connection("wss://ws.binaryws.com/websockets/v3?app_id=1089", timeout=10)
        ws.send(json.dumps({"ticks_history": sym, "count": count, "end": "latest", "style": "ticks"}))
        while True:
            data = json.loads(ws.recv())
            if "history" in data:
                ws.close()
                return data["history"]["prices"]
            if "error" in data:
                ws.close()
                return []
    except:
        return []

@st.fragment(run_every=2)
def live_board():
    prices = fetch_history(symbol, 120)
    if len(prices) < 20:
        st.warning(f"Connecting to Deriv feed for {symbol} ... If 1H or Jump not loading, select R_100 first. Retrying...")
        return

    digits = [get_digit(p) for p in prices]
    dirs = ["up" if prices[i]>prices[i-1] else "down" if prices[i]<prices[i-1] else "same" for i in range(1,len(prices))]

    cnt = Counter(digits[-100:])
    cnt_list = [cnt.get(i,0) for i in range(10)]
    rev = digits[::-1]
    last_seen = {}
    for d in range(10):
        try: last_seen[d] = rev.index(d)
        except: last_seen[d] = 100

    even = sum(1 for d in digits[-100:] if d%2==0)
    odd = 100-even
    over = sum(1 for d in digits[-100:] if d>4)
    under = 100-over
    ups = dirs[-100:].count("up")
    downs = dirs[-100:].count("down")

    hot = max(cnt_list); cold = min(cnt_list)
    hot_d = cnt_list.index(hot); cold_d = cnt_list.index(cold)

    sma20 = sum(prices[-20:])/20
    sma50 = sum(prices[-50:])/50 if len(prices)>=50 else sum(prices)/len(prices)
    trend_up = sma20 > sma50 and prices[-1] > sma20
    trend_down = sma20 < sma50 and prices[-1] < sma20
    momentum = ups - downs

    # CANDIDATES FOR AUTO
    candidates = []
    # Differs
    conf_diff = min(90, 50 + last_seen[cold_d])
    candidates.append({"sig":f"DIFFERS {cold_d}", "conf":conf_diff, "reason":f"Coldest digit {cold_d}={cold}% missing {last_seen[cold_d]} ticks. Hot {hot_d}={hot}%", "entry":"ENTER NOW" if conf_diff>=conf_limit else "PREPARE"})
    # Even/Odd
    conf_eo = max(even, odd)
    sig_eo = "EVEN" if even>=odd else "ODD"
    candidates.append({"sig":sig_eo, "conf":conf_eo, "reason":f"Even {even}% Odd {odd}% Last 5 digits {digits[-5:]}", "entry":"ENTER NOW" if conf_eo>=62 else "WAIT"})
    # Over/Under
    conf_ou = max(over, under)
    sig_ou = "OVER 4" if over>=under else "UNDER 5"
    candidates.append({"sig":sig_ou, "conf":conf_ou, "reason":f"Over {over}% Under {under}%", "entry":"ENTER NOW" if conf_ou>=64 else "WAIT"})
    # Only Ups/Downs
    conf_updown = max(ups, downs)
    sig_ud = "ONLY UPS" if ups>=downs else "ONLY DOWNS"
    candidates.append({"sig":sig_ud, "conf":conf_updown, "reason":f"Up {ups}% Down {downs}% - Best for {symbol} with 2 ticks. Wait for 1 opposite pullback then enter @ {prices[-1]}", "entry":"ENTER NOW AFTER PULLBACK" if conf_updown>=60 else "WAIT"})
    # Rise/Fall
    conf_rf = 50 + abs(sma20-sma50)/sma50*2000 + abs(momentum)/5
    conf_rf = min(78, max(50, conf_rf))
    sig_rf = "RISE" if trend_up else "FALL" if trend_down else ("RISE" if momentum>5 else "FALL")
    candidates.append({"sig":sig_rf, "conf":int(conf_rf), "reason":f"RISE/FALL: SMA20 {sma20:.2f} SMA50 {sma50:.2f} | Price {prices[-1]} | Momentum Up {ups}% Down {downs}% | Trend {'BULLISH' if trend_up else 'BEARISH' if trend_down else 'RANGING'} -> Entry @ {prices[-1]}", "entry":"ENTER NOW" if conf_rf>=58 else "WAIT"})
    # Accumulator
    sd = statistics.pstdev(prices[-50:])
    vol_pct = min(100, (sd/prices[-1]*10000)*5)
    safe_acc = vol_pct < 40
    conf_acc = 75 if safe_acc else 35
    candidates.append({"sig":"ACCU BUY - SAFE" if safe_acc else "ACCU SKIP - HIGH VOL", "conf":conf_acc, "reason":f"Accumulator: Vol {vol_pct:.1f}% STD {sd:.5f}. LOW <40% = GOOD for Growth 1-2%. Current {prices[-1]} - Enter when ranging.", "entry":"ENTER NOW" if safe_acc else "WAIT FOR LOW VOL"})

    # SELECT SIGNAL
    if contract_mode == "Matches / Differs":
        picked = candidates[0]
    elif contract_mode == "Even / Odd":
        picked = candidates[1]
    elif contract_mode == "Over / Under":
        picked = candidates[2]
    elif contract_mode == "Only Ups / Only Downs":
        picked = candidates[3]
    elif contract_mode == "Rise / Fall":
        picked = candidates[4]
    elif contract_mode == "Accumulator":
        picked = candidates[5]
    else: # AUTO
        picked = max(candidates, key=lambda x: x["conf"])

    signal = picked["sig"]; conf = picked["conf"]; reason = picked["reason"]; entry = picked["entry"]

    # UI DISPLAY
    c1,c2,c3,c4 = st.columns([2,1,1,1])
    c1.metric("LIVE PRICE", f"{prices[-1]}", f"{dirs[-1].upper() if dirs else ''} vs SMA20 {sma20:.2f}")
    c2.metric("LAST DIGIT", f"{digits[-1]}")
    c3.metric("VOLATILITY", f"{vol_pct:.0f}%", "LOW GOOD ACC" if vol_pct<40 else "MED" if vol_pct<70 else "HIGH SKIP")
    timer = 8 - (int(time.time()) % 8)
    c4.metric("ENTRY WINDOW", f"{timer}s left", entry)

    if entry.startswith("ENTER") and conf >= conf_limit:
        st.success(f"### 🦁 {signal} | Confidence {conf}% | {entry}")
        st.toast(f"LION ROAR: {signal} {conf}%")
    else:
        st.warning(f"### {signal} | Confidence {conf}% | {entry}")
    
    st.code(f"{reason}\nSymbol: {symbol} | Expiry Ref: {expiry} | Entry Price @ {prices[-1]}", language="text")

    colA, colB = st.columns(2)
    with colA:
        st.write("**🔢 Digit Analysis - Matches/Differs - Last 100**")
        for i in range(10):
            st.progress(cnt_list[i], text=f"Digit {i}: {cnt_list[i]}% | Last seen {last_seen[i]} ago {'🔥 COLD - DIFFER' if last_seen[i]>25 else ''}")
        st.write(f"Even {even}% | Odd {odd}% | Over 4 {over}% | Under 5 {under}% | Up {ups}% | Down {downs}%")
    with colB:
        st.write(f"**Live Chart - {label}**")
        st.line_chart(prices[-60:])
        st.info(f"HOT MATCH: Digit {hot_d} {hot}% | COLD DIFFER: Digit {cold_d} {cold}% missing {last_seen[cold_d]} ticks\n\n**Rise/Fall:** SMA20 {sma20:.2f} SMA50 {sma50:.2f}")

live_board()
st.caption("Educational only. Not financial advice. Test on DEMO. Synthetic indices are volatile.")
