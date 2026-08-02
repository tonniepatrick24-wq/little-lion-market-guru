import streamlit as st
import websocket, json, time
from collections import Counter
import statistics

st.set_page_config(page_title="Little Lion Guru V4 PRO", layout="wide", page_icon="🦁")
st.title("🦁 LITTLE LION MARKET GURU V4 PRO - LIVE")

symbol = st.sidebar.selectbox("Market", ["R_10","R_25","R_50","R_75","R_100","1HZ10V","1HZ25V","1HZ50V","1HZ75V","1HZ100V","JD10","JD50","JD100"], index=4)
contract_mode = st.sidebar.selectbox("Contract Type", ["AUTO Best Edge","Matches / Differs","Even / Odd","Over / Under","Only Ups / Only Downs","Accumulator"], index=0)
conf_limit = st.sidebar.slider("Min Confidence", 50, 90, 70)

def get_digit(p):
    try: return int(f"{float(p):.2f}"[-1])
    except: return int(str(p)[-1])

def fetch_history(sym, count=100):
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
    except: return []

@st.fragment(run_every=2)
def live_board():
    prices = fetch_history(symbol, 100)
    if len(prices) < 20:
        st.warning("Connecting to Deriv live feed...")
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

    signal="WAIT"; reason=""; conf=50; entry="WAIT"
    if last_seen[cold_d]>=25:
        signal=f"DIFFERS {cold_d}"; conf=min(90,50+last_seen[cold_d]); reason=f"Cold {cold_d}={cold}% missing {last_seen[cold_d]} ticks. Hot {hot_d}={hot}%"; entry="ENTER NOW" if conf>=conf_limit else "PREPARE"
    else:
        signal="EVEN" if even>=odd else "ODD"; conf=max(even,odd); reason=f"Even {even}% Odd {odd}%"; entry="ENTER NOW" if conf>=62 else "WAIT"

    c1,c2,c3=st.columns([2,2,1])
    c1.metric("LIVE PRICE", f"{prices[-1]}", f"{dirs[-1].upper()}")
    c2.metric("LAST DIGIT", f"{digits[-1]}")
    timer=8-(int(time.time())%8)
    c3.metric("ENTRY WINDOW", f"{timer}s", entry)

    if entry.startswith("ENTER") and conf>=conf_limit:
        st.success(f"### 🦁 {signal} | {conf}% | {entry}")
    else:
        st.warning(f"### {signal} | {conf}% | {entry}")
    st.code(reason)
    st.line_chart(prices[-60:])

live_board()
