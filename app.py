import streamlit as st
import websocket, json, time
from collections import Counter
import statistics
st.set_page_config(page_title="Little Lion Guru V4.3 FIXED", layout="wide", page_icon="🦁")
st.title("🦁 LITTLE LION MARKET GURU V4.3 FIXED - LIVE")

markets = {"Volatility 100 [R_100]":"R_100","Volatility 75 [R_75]":"R_75","Volatility 100 (1s) [1HZ100V]":"1HZ100V","Jump 100 [JD100]":"JD100","Boom 1000":"BOOM1000","Crash 1000":"CRASH1000"}
label = st.sidebar.selectbox("Market", list(markets.keys()), index=0)
symbol = markets[label]

def get_digit(p):
    try: return int(f"{float(p):.2f}"[-1])
    except: return int(str(p)[-1])
def fetch_history(sym,count=120):
    try:
        ws=websocket.create_connection("wss://ws.binaryws.com/websockets/v3?app_id=1089",timeout=8)
        ws.send(json.dumps({"ticks_history":sym,"count":count,"end":"latest","style":"ticks"}))
        while True:
            d=json.loads(ws.recv())
            if "history" in d:
                ws.close(); return d["history"]["prices"]
            if "error" in d:
                ws.close(); return []
    except: return []

@st.fragment(run_every=2)
def live():
    prices=fetch_history(symbol,120)
    if len(prices)<20:
        st.warning("Connecting..."); return
    digits=[get_digit(p) for p in prices]
    dirs=["up" if prices[i]>prices[i-1] else "down" if prices[i]<prices[i-1] else "same" for i in range(1,len(prices))]
    cnt=Counter(digits[-100:])
    cnt_list=[cnt.get(i,0) for i in range(10)]
    rev=digits[::-1]
    last_seen={d: rev.index(d) if d in rev else 100 for d in range(10)}
    even=sum(1 for d in digits[-100:] if d%2==0)
    ups=dirs[-100:].count("up")
    cold_d=cnt_list.index(min(cnt_list))
    c1,c2,c3=st.columns(3)
    c1.metric("PRICE",prices[-1],dirs[-1])
    c2.metric("LAST DIGIT",digits[-1])
    c3.metric("ENTRY",f"{8-int(time.time())%8}s",f"DIFFERS {cold_d}" if last_seen[cold_d]>25 else "WAIT")
    st.line_chart(prices[-60:])
    st.write(f"Even {even}% | COLD DIFFER {cold_d} missing {last_seen[cold_d]} ticks")

live()

# --- FIXED BOTS ---
BOT_DIFF = """<?xml version="1.0" encoding="UTF-8"?>
<xml xmlns="https://developers.google.com/blockly/xml" style="display: none;">
  <block type="trade_definition_market" x="20" y="20"><field name="MARKET_LIST">synthetic_indices</field><field name="SUBMARKET_LIST">continuous_indices</field><field name="SYMBOL_LIST">R_100</field></block>
  <block type="trade_definition_tradetype" x="20" y="90"><field name="TRADETYPECAT">digits</field><field name="TRADETYPE">DIGITDIFF</field></block>
  <block type="trade_definition_duration" x="20" y="160"><field name="DURATION">5</field></block>
  <block type="trade_definition_durationunit" x="20" y="200"><field name="DURATIONUNIT">t</field></block>
  <block type="trade_definition_barrieroffset" x="20" y="240"><field name="BARRIEROFFSETTYPE">number</field><value name="BARRIEROFFSET"><block type="math_number"><field name="NUM">7</field></block></value></block>
  <block type="trade_definition_stake" x="20" y="310"><field name="AMOUNTTYPE">stake</field><value name="AMOUNT"><block type="math_number"><field name="NUM">1</field></block></value></block>
  <block type="before_purchase" x="400" y="20"><statement name="STACK"><block type="purchase"><field name="PURCHASE_TYPE">DIGITDIFF</field></block></statement></block>
  <block type="restart_trading_conditions" x="400" y="90"><value name="CONDITION"><block type="logic_boolean"><field name="BOOL">TRUE</field></block></value></block>
</xml>"""

BOT_ONLYUP = """<?xml version="1.0" encoding="UTF-8"?>
<xml xmlns="https://developers.google.com/blockly/xml" style="display: none;">
  <block type="trade_definition_market" x="20" y="20"><field name="MARKET_LIST">synthetic_indices</field><field name="SUBMARKET_LIST">continuous_indices</field><field name="SYMBOL_LIST">JD100</field></block>
  <block type="trade_definition_tradetype" x="20" y="90"><field name="TRADETYPECAT">ups_downs</field><field name="TRADETYPE">ONLYUP</field></block>
  <block type="trade_definition_duration" x="20" y="160"><field name="DURATION">2</field></block>
  <block type="trade_definition_durationunit" x="20" y="200"><field name="DURATIONUNIT">t</field></block>
  <block type="trade_definition_stake" x="20" y="250"><field name="AMOUNTTYPE">stake</field><value name="AMOUNT"><block type="math_number"><field name="NUM">1</field></block></value></block>
  <block type="before_purchase" x="400" y="20"><statement name="STACK"><block type="purchase"><field name="PURCHASE_TYPE">ONLYUP</field></block></statement></block>
  <block type="restart_trading_conditions" x="400" y="90"><value name="CONDITION"><block type="logic_boolean"><field name="BOOL">TRUE</field></block></value></block>
</xml>"""

BOT_ACCU = """<?xml version="1.0" encoding="UTF-8"?>
<xml xmlns="https://developers.google.com/blockly/xml" style="display: none;">
  <block type="trade_definition_market" x="20" y="20"><field name="MARKET_LIST">synthetic_indices</field><field name="SUBMARKET_LIST">continuous_indices</field><field name="SYMBOL_LIST">R_100</field></block>
  <block type="trade_definition_tradetype" x="20" y="90"><field name="TRADETYPECAT">accumulators</field><field name="TRADETYPE">ACCU</field></block>
  <block type="trade_definition_growthrate" x="20" y="160"><value name="GROWTHRATE"><block type="math_number"><field name="NUM">0.02</field></block></value></block>
  <block type="trade_definition_stake" x="20" y="230"><field name="AMOUNTTYPE">stake</field><value name="AMOUNT"><block type="math_number"><field name="NUM">1</field></block></value></block>
  <block type="before_purchase" x="400" y="20"><statement name="STACK"><block type="purchase"><field name="PURCHASE_TYPE">ACCU</field></block></statement></block>
  <block type="restart_trading_conditions" x="400" y="90"><value name="CONDITION"><block type="logic_boolean"><field name="BOOL">TRUE</field></block></value></block>
</xml>"""

st.divider()
st.header("⬇️ FIXED DOWNLOAD - Now shows all blocks")
c1,c2,c3=st.columns(3)
c1.download_button("📥 DIFFERS Bot [FIXED]", BOT_DIFF, file_name="little-lion-differs-FIXED.xml", mime="text/xml", use_container_width=True)
c2.download_button("📥 ONLY UPS Bot JD100 [FIXED]", BOT_ONLYUP, file_name="little-lion-onlyups-FIXED.xml", mime="text/xml", use_container_width=True)
c3.download_button("📥 ACCUMULATOR Bot [FIXED]", BOT_ACCU, file_name="little-lion-accu-FIXED.xml", mime="text/xml", use_container_width=True)
st.caption("⚠️ Test on DEMO. Educational only.")
