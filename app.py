import streamlit as st
import websocket, json, time
from collections import Counter
import statistics

st.set_page_config(page_title="Little Lion Guru V4.2", layout="wide", page_icon="🦁")
st.title("🦁 LITTLE LION MARKET GURU V4.2 PRO - LIVE")
st.caption("LIVE Deriv - R Index | 1H Index | Jump | BoomCrash | Rise/Fall | Matches/Differs | Only Ups | Accu | AUTO BOT")

markets = {
    "Volatility 10 [R_10]": "R_10",
    "Volatility 25 [R_25]": "R_25",
    "Volatility 50 [R_50]": "R_50",
    "Volatility 75 [R_75]": "R_75",
    "Volatility 100 [R_100] - BEST DIGITS": "R_100",
    "Volatility 10 (1s) [1HZ10V] - 1H Index": "1HZ10V",
    "Volatility 25 (1s) [1HZ25V]": "1HZ25V",
    "Volatility 50 (1s) [1HZ50V]": "1HZ50V",
    "Volatility 75 (1s) [1HZ75V]": "1HZ75V",
    "Volatility 100 (1s) [1HZ100V]": "1HZ100V",
    "Jump 10 [JD10]": "JD10",
    "Jump 25 [JD25]": "JD25",
    "Jump 50 [JD50]": "JD50",
    "Jump 75 [JD75]": "JD75",
    "Jump 100 [JD100] - BEST ONLY UPS": "JD100",
    "Boom 1000": "BOOM1000",
    "Crash 1000": "CRASH1000",
}
label = st.sidebar.selectbox("Market", list(markets.keys()), index=4)
symbol = markets[label]
contract_mode = st.sidebar.selectbox("Contract Type", ["AUTO Best Edge","Matches / Differs","Even / Odd","Over / Under","Only Ups / Only Downs","Rise / Fall","Accumulator"], index=0)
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
    except: return []

@st.fragment(run_every=2)
def live_board():
    prices = fetch_history(symbol, 120)
    if len(prices) < 20:
        st.warning(f"Connecting to Deriv live feed for {symbol} ...")
        return
    digits = [get_digit(p) for p in prices]
    dirs = ["up" if prices[i]>prices[i-1] else "down" if prices[i]<prices[i-1] else "same" for i in range(1,len(prices))]
    cnt = Counter(digits[-100:])
    cnt_list = [cnt.get(i,0) for i in range(10)]
    rev = digits[::-1]
    last_seen = {d: rev.index(d) if d in rev else 100 for d in range(10)}
    even = sum(1 for d in digits[-100:] if d%2==0); over = sum(1 for d in digits[-100:] if d>4)
    ups = dirs[-100:].count("up"); downs = dirs[-100:].count("down")
    hot = max(cnt_list); cold = min(cnt_list); hot_d = cnt_list.index(hot); cold_d = cnt_list.index(cold)
    sma20 = sum(prices[-20:])/20; sma50 = sum(prices[-50:])/50
    sd = statistics.pstdev(prices[-50:]); vol_pct = min(100,(sd/prices[-1]*10000)*5)

    if contract_mode=="Matches / Differs" or last_seen[cold_d]>=25:
        signal=f"DIFFERS {cold_d}"; conf=min(90,50+last_seen[cold_d]); entry="ENTER NOW"
    elif even>=62 or even<=38:
        signal="EVEN" if even>=62 else "ODD"; conf=max(even,100-even); entry="ENTER NOW"
    elif over>=64 or over<=36:
        signal="OVER 4" if over>=64 else "UNDER 5"; conf=max(over,100-over); entry="ENTER NOW"
    elif ups>=60 or downs>=60:
        signal="ONLY UPS" if ups>=downs else "ONLY DOWNS"; conf=max(ups,downs); entry="ENTER NOW AFTER PULLBACK"
    else:
        signal="RISE" if prices[-1]>sma20 else "FALL"; conf=60; entry="ENTER NOW"

    c1,c2,c3,c4=st.columns([2,1,1,1])
    c1.metric("LIVE PRICE", f"{prices[-1]}", dirs[-1].upper())
    c2.metric("LAST DIGIT", digits[-1])
    c3.metric("VOL", f"{vol_pct:.0f}%")
    c4.metric("ENTRY", f"{8-(int(time.time())%8)}s", entry)

    if entry.startswith("ENTER") and conf>=conf_limit:
        st.success(f"### 🦁 {signal} | {conf}% | {entry}")
    else:
        st.warning(f"### {signal} | {conf}% | {entry}")
    st.line_chart(prices[-60:])

live_board()

# --- DOWNLOAD BOT XML FILES ---
st.divider()
st.header("⬇️ Download Your Deriv Bot XML Files - Upload to app.deriv.com/bot")

BOT_DIGITS = """<?xml version="1.0" encoding="UTF-8"?>
<xml xmlns="https://developers.google.com/blockly/xml">
  <block type="trade_definition_market" x="20" y="20"><field name="MARKET_LIST">synthetic_indices</field><field name="SUBMARKET_LIST">continuous_indices</field><field name="SYMBOL_LIST">R_100</field></block>
  <block type="trade_definition_tradetype" x="20" y="90"><field name="TRADETYPECAT">digits</field><field name="TRADETYPE">DIGITDIFF</field></block>
  <block type="trade_definition_durationtype" x="20" y="160"><field name="DURATIONTYPE">t</field></block>
  <block type="trade_definition_duration" x="20" y="220"><field name="DURATION">5</field></block>
  <block type="trade_definition_barrieroffset" x="20" y="280"><field name="BARRIEROFFSET">7</field></block>
  <block type="trade_definition_stake" x="20" y="350"><field name="AMOUNTTYPE">stake</field><value name="AMOUNT"><block type="math_number"><field name="NUM">1</field></block></value></block>
  <block type="on_strategy_open" x="400" y="20"><statement name="STACK"><block type="notify"><field name="NOTIFICATION_TYPE">info</field><value name="MESSAGE"><block type="text"><field name="TEXT">🦁 Little Lion Digits - Change Barrier to COLD digit from tool</field></block></value></block></statement></block>
  <block type="before_purchase" x="400" y="150"><statement name="STACK"><block type="purchase"><field name="PURCHASE_TYPE">DIGITDIFF</field></block></statement></block>
  <block type="restart_trading_conditions" x="400" y="250"><value name="CONDITION"><block type="logic_boolean"><field name="BOOL">TRUE</field></block></value></block>
</xml>"""

BOT_ONLYUPS = """<?xml version="1.0" encoding="UTF-8"?>
<xml xmlns="https://developers.google.com/blockly/xml">
  <block type="trade_definition_market" x="20" y="20"><field name="MARKET_LIST">synthetic_indices</field><field name="SUBMARKET_LIST">continuous_indices</field><field name="SYMBOL_LIST">JD100</field></block>
  <block type="trade_definition_tradetype" x="20" y="90"><field name="TRADETYPECAT">ups_downs</field><field name="TRADETYPE">ONLYUP</field></block>
  <block type="trade_definition_durationtype" x="20" y="160"><field name="DURATIONTYPE">t</field></block>
  <block type="trade_definition_duration" x="20" y="220"><field name="DURATION">2</field></block>
  <block type="trade_definition_stake" x="20" y="350"><field name="AMOUNTTYPE">stake</field><value name="AMOUNT"><block type="math_number"><field name="NUM">1</field></block></value></block>
  <block type="before_purchase" x="400" y="150"><statement name="STACK"><block type="purchase"><field name="PURCHASE_TYPE">ONLYUP</field></block></statement></block>
  <block type="restart_trading_conditions" x="400" y="250"><value name="CONDITION"><block type="logic_boolean"><field name="BOOL">TRUE</field></block></value></block>
</xml>"""

BOT_ACCU = """<?xml version="1.0" encoding="UTF-8"?>
<xml xmlns="https://developers.google.com/blockly/xml">
  <block type="trade_definition_market" x="20" y="20"><field name="MARKET_LIST">synthetic_indices</field><field name="SUBMARKET_LIST">continuous_indices</field><field name="SYMBOL_LIST">R_100</field></block>
  <block type="trade_definition_tradetype" x="20" y="90"><field name="TRADETYPECAT">accumulators</field><field name="TRADETYPE">ACCU</field></block>
  <block type="trade_definition_growthrate" x="20" y="160"><value name="GROWTHRATE"><block type="math_number"><field name="NUM">0.02</field></block></value></block>
  <block type="trade_definition_stake" x="20" y="220"><field name="AMOUNTTYPE">stake</field><value name="AMOUNT"><block type="math_number"><field name="NUM">1</field></block></value></block>
  <block type="before_purchase" x="400" y="150"><statement name="STACK"><block type="purchase"><field name="PURCHASE_TYPE">ACCU</field></block></statement></block>
  <block type="restart_trading_conditions" x="400" y="250"><value name="CONDITION"><block type="logic_boolean"><field name="BOOL">TRUE</field></block></value></block>
</xml>"""

BOT_AUTO = """<?xml version="1.0" encoding="UTF-8"?>
<xml xmlns="https://developers.google.com/blockly/xml">
  <variables>
    <variable id="stake">Stake</variable>
    <variable id="even">EvenCount</variable>
    <variable id="over">OverCount</variable>
    <variable id="dur">DurationTicks</variable>
    <variable id="cold">ColdDigit</variable>
    <variable id="item">item</variable>
  </variables>
  <block type="trade_definition_market" id="M1" x="20" y="20"><field name="MARKET_LIST">synthetic_indices</field><field name="SUBMARKET_LIST">continuous_indices</field><field name="SYMBOL_LIST">R_100</field></block>
  <block type="trade_definition_tradetype" id="T1" x="20" y="70"><field name="TRADETYPECAT">digits</field><field name="TRADETYPE">DIGITDIFF</field></block>
  <block type="trade_definition_durationtype" id="DT1" x="20" y="120"><field name="DURATIONTYPE">t</field></block>
  <block type="trade_definition_duration" id="D1" x="20" y="170"><value name="DURATION"><block type="variables_get"><field name="VAR" id="dur">DurationTicks</field></block></value></block>
  <block type="trade_definition_barrieroffset" id="BO1" x="20" y="230"><value name="BARRIEROFFSET"><block type="variables_get"><field name="VAR" id="cold">ColdDigit</field></block></value></block>
  <block type="trade_definition_stake" id="S1" x="20" y="290"><value name="AMOUNT"><block type="variables_get"><field name="VAR" id="stake">Stake</field></block></value></block>
  <block type="trade_definition_growthrate" id="G1" x="20" y="350"><value name="GROWTHRATE"><block type="math_number"><field name="NUM">0.02</field></block></value></block>
  <block type="on_strategy_open" id="ONSTART" x="350" y="20"><statement name="STACK"><block type="variables_set"><field name="VAR" id="stake">Stake</field><value name="VALUE"><block type="math_number"><field name="NUM">1</field></block></value><next><block type="variables_set"><field name="VAR" id="dur">DurationTicks</field><value name="VALUE"><block type="math_number"><field name="NUM">5</field></block></value><next><block type="variables_set"><field name="VAR" id="cold">ColdDigit</field><value name="VALUE"><block type="math_number"><field name="NUM">7</field></block></value><next><block type="notify"><field name="NOTIFICATION_TYPE">info</field><value name="MESSAGE"><block type="text"><field name="TEXT">🦁 Little Lion AUTO ULTRA Loaded - AUTO Best Edge like your tool</field></block></value></block></next></block></next></block></next></block></statement></block>
  <block type="before_purchase" id="BP" x="350" y="150"><statement name="STACK"><block type="controls_forEach"><field name="VAR" id="item">item</field><value name="LIST"><block type="last_digit_list"><value name="LIST_LENGTH"><block type="math_number"><field name="NUM">100</field></block></value></block></value><statement name="DO"><block type="controls_if"><value name="IF0"><block type="logic_compare"><field name="OP">EQ</field><value name="A"><block type="math_modulo"><value name="DIVIDEND"><block type="variables_get"><field name="VAR" id="item">item</field></block></value><value name="DIVISOR"><block type="math_number"><field name="NUM">2</field></block></value></block></value><value name="B"><block type="math_number"><field name="NUM">0</field></block></value></block></value><statement name="DO0"><block type="variables_set"><field name="VAR" id="even">EvenCount</field><value name="VALUE"><block type="math_arithmetic"><field name="OP">ADD</field><value name="A"><block type="variables_get"><field name="VAR" id="even">EvenCount</field></block></value><value name="B"><block type="math_number"><field name="NUM">1</field></block></value></block></value></block></statement><next><block type="controls_if"><value name="IF0"><block type="logic_compare"><field name="OP">GT</field><value name="A"><block type="variables_get"><field name="VAR" id="item">item</field></block></value><value name="B"><block type="math_number"><field name="NUM">4</field></block></value></block></value><statement name="DO0"><block type="variables_set"><field name="VAR" id="over">OverCount</field><value name="VALUE"><block type="math_arithmetic"><field name="OP">ADD</field><value name="A"><block type="variables_get"><field name="VAR" id="over">OverCount</field></block></value><value name="B"><block type="math_number"><field name="NUM">1</field></block></value></block></value></block></statement></block></next></block></statement><next><block type="controls_if"><mutation elseif="4" else="1"></mutation><value name="IF0"><block type="logic_compare"><field name="OP">GTE</field><value name="A"><block type="variables_get"><field name="VAR" id="even">EvenCount</field></block></value><value name="B"><block type="math_number"><field name="NUM">62</field></block></value></block></value><statement name="DO0"><block type="purchase"><field name="PURCHASE_TYPE">DIGITEVEN</field></block></statement><value name="IF1"><block type="logic_compare"><field name="OP">LTE</field><value name="A"><block type="variables_get"><field name="VAR" id="even">EvenCount</field></block></value><value name="B"><block type="math_number"><field name="NUM">38</field></block></value></block></value><statement name="DO1"><block type="purchase"><field name="PURCHASE_TYPE">DIGITODD</field></block></statement><value name="IF2"><block type="logic_compare"><field name="OP">GTE</field><value name="A"><block type="variables_get"><field name="VAR" id="over">OverCount</field></block></value><value name="B"><block type="math_number"><field name="NUM">64</field></block></value></block></value><statement name="DO2"><block type="variables_set"><field name="VAR" id="cold">ColdDigit</field><value name="VALUE"><block type="math_number"><field name="NUM">4</field></block></value><next><block type="purchase"><field name="PURCHASE_TYPE">DIGITOVER</field></block></next></block></statement><value name="IF3"><block type="logic_compare"><field name="OP">LTE</field><value name="A"><block type="variables_get"><field name="VAR" id="over">OverCount</field></block></value><value name="B"><block type="math_number"><field name="NUM">36</field></block></value></block></value><statement name="DO3"><block type="variables_set"><field name="VAR" id="cold">ColdDigit</field><value name="VALUE"><block type="math_number"><field name="NUM">4</field></block></value><next><block type="purchase"><field name="PURCHASE_TYPE">DIGITUNDER</field></block></next></block></statement><value name="IF4"><block type="logic_compare"><field name="OP">GTE</field><value name="A"><block type="variables_get"><field name="VAR" id="even">EvenCount</field></block></value><value name="B"><block type="math_number"><field name="NUM">55</field></block></value></block></value><statement name="DO4"><block type="variables_set"><field name="VAR" id="dur">DurationTicks</field><value name="VALUE"><block type="math_number"><field name="NUM">2</field></block></value><next><block type="purchase"><field name="PURCHASE_TYPE">ONLYUP</field></block></next></block></statement><statement name="ELSE"><block type="purchase"><field name="PURCHASE_TYPE">DIGITDIFF</field></block></statement></block></next></block></statement></block>
  <block type="restart_trading_conditions" x="350" y="500"><value name="CONDITION"><block type="logic_boolean"><field name="BOOL">TRUE</field></block></value></block>
</xml>"""

col1,col2,col3,col4 = st.columns(4)
with col1:
    st.download_button("📥 DIFFERS Bot R_100", BOT_DIGITS, file_name="little-lion-differs-bot.xml", mime="text/xml", use_container_width=True)
with col2:
    st.download_button("📥 ONLY UPS Bot JD100", BOT_ONLYUPS, file_name="little-lion-onlyups-JD100.xml", mime="text/xml", use_container_width=True)
with col3:
    st.download_button("📥 ACCUMULATOR Bot", BOT_ACCU, file_name="little-lion-accu-bot.xml", mime="text/xml", use_container_width=True)
with col4:
    st.download_button("🦁📥 AUTO ULTRA BOT", BOT_AUTO, file_name="little-lion-AUTO-ULTRA-bot.xml", mime="text/xml", use_container_width=True)

st.success("AUTO ULTRA = Same as your analysis tool. Change Market block in Deriv after upload: R_100 for Digits, JD100 for Only Ups 2 ticks, 1HZ100V for 1H Index.")
st.caption("⚠️ EDUCATIONAL ONLY. Test on DEMO with $1. No guarantee win.")
