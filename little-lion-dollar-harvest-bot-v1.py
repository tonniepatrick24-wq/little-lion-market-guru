import streamlit as st
import websocket, json, time
from collections import Counter
import statistics

st.set_page_config(page_title="Little Lion Dollar Harvest Bot v.1", layout="wide", page_icon="💵")
st.title("💵🦁 LITTLE LION DOLLAR HARVEST BOT v.1")
st.caption("ROBOT SITE - Trades ANY market: R_10 to R_100, 1HZ10V to 1HZ100V [1H Index], JD10 to JD100 [Jump] + BOOM/CRASH")

markets = {
    "R_10": "R_10", "R_25": "R_25", "R_50": "R_50", "R_75": "R_75", "R_100": "R_100",
    "1HZ10V [1H]": "1HZ10V", "1HZ25V": "1HZ25V", "1HZ50V": "1HZ50V", "1HZ75V": "1HZ75V", "1HZ100V [BEST 1H]": "1HZ100V",
    "JD10 [Jump]": "JD10", "JD25": "JD25", "JD50": "JD50", "JD75": "JD75", "JD100 [BEST ONLY UPS]": "JD100",
    "BOOM1000": "BOOM1000", "CRASH1000": "CRASH1000"
}

st.sidebar.header("🤖 ROBOT SETTINGS")
api_token = st.sidebar.text_input("Deriv API Token - Use DEMO first!", type="password", help="app.deriv.com -> Settings -> API Token -> Create DEMO with Read,Trade")
symbol_label = st.sidebar.selectbox("ANY Market - R / 1HZ / Jump", list(markets.keys()), index=4)
symbol = markets[symbol_label]
mode = st.sidebar.selectbox("Contract", ["AUTO Best Edge","Matches/Differs","Even/Odd","Over/Under","Only Ups/Downs","Rise/Fall","Accumulator"], index=0)
stake = st.sidebar.number_input("Stake $", 1.0, step=0.5)
growth = st.sidebar.selectbox("Acc Growth", [0.01,0.02,0.03], index=1, format_func=lambda x: f"{int(x*100)}%")
conf_limit = st.sidebar.slider("Min Conf to Trade", 50,90,70)
auto_trade = st.sidebar.checkbox("✅ ENABLE AUTO TRADE", False)

def get_digit(p):
    try: return int(f"{float(p):.2f}"[-1])
    except: return int(str(p)[-1])

def fetch_history(sym, count=100):
    try:
        ws = websocket.create_connection("wss://ws.binaryws.com/websockets/v3?app_id=1089", timeout=8)
        ws.send(json.dumps({"ticks_history": sym, "count": count, "end": "latest", "style": "ticks"}))
        while True:
            d=json.loads(ws.recv())
            if "history" in d:
                ws.close(); return d["history"]["prices"]
            if "error" in d: return []
    except: return []

def analyze(prices):
    if len(prices)<100: return {"sig":"WAIT","conf":0,"contract":None,"barrier":None,"reason":"Need 100 ticks"}
    digits=[get_digit(p) for p in prices[-100:]]
    dirs=["up" if prices[i]>prices[i-1] else "down" if prices[i]<prices[i-1] else "same" for i in range(1,len(prices))]
    cnt=Counter(digits); cnt_list=[cnt.get(i,0) for i in range(10)]
    rev=digits[::-1]; last_seen={d: rev.index(d) if d in rev else 100 for d in range(10)}
    even=sum(1 for d in digits if d%2==0); over=sum(1 for d in digits if d>4)
    ups=dirs[-100:].count("up"); downs=dirs[-100:].count("down")
    cold=min(cnt_list); cold_d=cnt_list.index(cold)
    sd=statistics.pstdev(prices[-50:]); vol=min(100,(sd/prices[-1]*10000)*5)
    sma20=sum(prices[-20:])/20; sma50=sum(prices[-50:])/50
    
    cands=[]
    cands.append({"sig":f"DIFFERS {cold_d}","conf":min(90,50+last_seen[cold_d]),"contract":"DIGITDIFF","barrier":str(cold_d),"reason":f"Cold {cold_d} missing {last_seen[cold_d]}"})
    cands.append({"sig":"EVEN" if even>=50 else "ODD","conf":max(even,100-even),"contract":"DIGITEVEN" if even>=50 else "DIGITODD","barrier":None,"reason":f"Even {even}%"})
    cands.append({"sig":"OVER 4" if over>=50 else "UNDER 5","conf":max(over,100-over),"contract":"DIGITOVER" if over>=50 else "DIGITUNDER","barrier":"4","reason":f"Over {over}%"})
    cands.append({"sig":"ONLY UPS" if ups>=downs else "ONLY DOWNS","conf":max(ups,downs),"contract":"ONLYUP" if ups>=downs else "ONLYDOWN","barrier":None,"reason":f"Up {ups}% Best JD100 2t"})
    cands.append({"sig":"RISE" if sma20>sma50 else "FALL","conf":62,"contract":"CALL" if sma20>sma50 else "PUT","barrier":None,"reason":f"SMA20 {sma20:.2f}"})
    cands.append({"sig":"ACCU SAFE" if vol<40 else "ACCU SKIP","conf":75 if vol<40 else 35,"contract":"ACCU","barrier":None,"reason":f"Vol {vol:.0f}%"})

    if mode=="Matches/Differs": return cands[0]
    if mode=="Even/Odd": return cands[1]
    if mode=="Over/Under": return cands[2]
    if mode=="Only Ups/Downs": return cands[3]
    if mode=="Rise/Fall": return cands[4]
    if mode=="Accumulator": return cands[5]
    return max(cands, key=lambda x: x["conf"])

def place_trade(sym, contract, barrier, amt, g):
    try:
        ws=websocket.create_connection("wss://ws.binaryws.com/websockets/v3?app_id=1089", timeout=10)
        ws.send(json.dumps({"authorize": api_token}))
        a=json.loads(ws.recv())
        if "error" in a: return f"Auth Fail: {a['error']['message']}"
        req={"proposal":1,"amount":amt,"basis":"stake","currency":"USD","symbol":sym,"contract_type":contract}
        if contract=="ACCU": req["growth_rate"]=g
        else:
            req["duration"]=2 if contract in ["ONLYUP","ONLYDOWN"] else 5
            req["duration_unit"]="t"
            if barrier and contract not in ["DIGITEVEN","DIGITODD","ONLYUP","ONLYDOWN","CALL","PUT"]: req["barrier"]=barrier
        ws.send(json.dumps(req))
        p=json.loads(ws.recv())
        if "error" in p: ws.close(); return f"Prop Fail: {p['error']['message']}"
        ws.send(json.dumps({"buy": p["proposal"]["id"], "price": p["proposal"]["ask_price"]}))
        b=json.loads(ws.recv()); ws.close()
        return f"BOUGHT {b['buy']['contract_type']} @ ${b['buy']['buy_price']}"
    except Exception as e: return f"Error {e}"

if "logs" not in st.session_state: st.session_state.logs=[]

@st.fragment(run_every=2)
def live():
    prices=fetch_history(symbol, 100)
    if len(prices)<20: st.warning(f"Connecting {symbol}..."); return
    best=analyze(prices)
    c1,c2,c3=st.columns(3)
    c1.metric("PRICE", prices[-1])
    c2.metric("SIGNAL", best["sig"], f"{best['conf']}%")
    c3.metric("MARKET", symbol)
    if best["conf"]>=conf_limit:
        st.success(f"🦁 {best['sig']} | {best['conf']}% | {best['reason']} | {best['contract']}")
        if auto_trade and api_token:
            r=place_trade(symbol, best["contract"], best["barrier"], stake, growth)
            st.session_state.logs.insert(0, f"{time.strftime('%H:%M:%S')} {best['sig']} -> {r}")
            st.toast(r)
    else: st.warning(f"{best['sig']} | {best['conf']}% WAIT")
    st.line_chart(prices[-60:])

live()

# FIXED XMLs - These WILL upload - Change Market block after import to R, 1HZ, JD
XML_DIGITS = """<?xml version="1.0" encoding="UTF-8"?>
<xml xmlns="https://developers.google.com/blockly/xml">
  <block type="trade_definition_market" x="20" y="20"><field name="MARKET_LIST">synthetic_indices</field><field name="SUBMARKET_LIST">continuous_indices</field><field name="SYMBOL_LIST">R_100</field></block>
  <block type="trade_definition_tradetype" x="20" y="100"><field name="TRADETYPECAT">digits</field><field name="TRADETYPE">DIGITEVEN</field></block>
  <block type="trade_definition_duration" x="20" y="180"><value name="DURATION"><block type="math_number"><field name="NUM">5</field></block></value></block>
  <block type="trade_definition_durationunit" x="20" y="250"><field name="DURATIONUNIT">t</field></block>
  <block type="trade_definition_stake" x="20" y="320"><field name="AMOUNTTYPE">stake</field><value name="AMOUNT"><block type="math_number"><field name="NUM">1</field></block></value></block>
  <block type="before_purchase" x="350" y="20"><statement name="STACK"><block type="purchase"><field name="PURCHASE_TYPE">DIGITEVEN</field></block></statement></block>
  <block type="restart_trading_conditions" x="350" y="90"><value name="CONDITION"><block type="logic_boolean"><field name="BOOL">TRUE</field></block></value></block>
</xml>"""

XML_ONLYUP = """<?xml version="1.0" encoding="UTF-8"?>
<xml xmlns="https://developers.google.com/blockly/xml">
  <block type="trade_definition_market" x="20" y="20"><field name="MARKET_LIST">synthetic_indices</field><field name="SUBMARKET_LIST">continuous_indices</field><field name="SYMBOL_LIST">JD100</field></block>
  <block type="trade_definition_tradetype" x="20" y="100"><field name="TRADETYPECAT">highlowticks</field><field name="TRADETYPE">ONLYUP</field></block>
  <block type="trade_definition_duration" x="20" y="180"><value name="DURATION"><block type="math_number"><field name="NUM">2</field></block></value></block>
  <block type="trade_definition_durationunit" x="20" y="250"><field name="DURATIONUNIT">t</field></block>
  <block type="trade_definition_stake" x="20" y="320"><field name="AMOUNTTYPE">stake</field><value name="AMOUNT"><block type="math_number"><field name="NUM">1</field></block></value></block>
  <block type="before_purchase" x="350" y="20"><statement name="STACK"><block type="purchase"><field name="PURCHASE_TYPE">ONLYUP</field></block></statement></block>
  <block type="restart_trading_conditions" x="350" y="90"><value name="CONDITION"><block type="logic_boolean"><field name="BOOL">TRUE</field></block></value></block>
</xml>"""

XML_ACCU = """<?xml version="1.0" encoding="UTF-8"?>
<xml xmlns="https://developers.google.com/blockly/xml">
  <block type="trade_definition_market" x="20" y="20"><field name="MARKET_LIST">synthetic_indices</field><field name="SUBMARKET_LIST">continuous_indices</field><field name="SYMBOL_LIST">R_100</field></block>
  <block type="trade_definition_tradetype" x="20" y="100"><field name="TRADETYPECAT">accumulators</field><field name="TRADETYPE">ACCU</field></block>
  <block type="trade_definition_growthrate" x="20" y="180"><value name="GROWTHRATE"><block type="math_number"><field name="NUM">0.02</field></block></value></block>
  <block type="trade_definition_stake" x="20" y="250"><field name="AMOUNTTYPE">stake</field><value name="AMOUNT"><block type="math_number"><field name="NUM">1</field></block></value></block>
  <block type="before_purchase" x="350" y="20"><statement name="STACK"><block type="purchase"><field name="PURCHASE_TYPE">ACCU</field></block></statement></block>
  <block type="restart_trading_conditions" x="350" y="90"><value name="CONDITION"><block type="logic_boolean"><field name="BOOL">TRUE</field></block></value></block>
</xml>"""

st.divider()
st.header("⬇️ Download Little Lion Dollar Harvest Bot v.1")
c1,c2,c3=st.columns(3)
c1.download_button("📥 Little Lion dollar harvest bot v.1 - DIGITS - R & 1HZ", XML_DIGITS, file_name="Little Lion dollar harvest bot v.1 - DIGITS.xml", mime="text/xml", use_container_width=True)
c2.download_button("📥 Little Lion dollar harvest bot v.1 - ONLY UPS - JD", XML_ONLYUP, file_name="Little Lion dollar harvest bot v.1 - ONLY UPS.xml", mime="text/xml", use_container_width=True)
c3.download_button("📥 Little Lion dollar harvest bot v.1 - ACCU", XML_ACCU, file_name="Little Lion dollar harvest bot v.1 - ACCU.xml", mime="text/xml", use_container_width=True)
st.success("FIXED: Now shows 6-7 blocks. After Import on app.deriv.com/bot click Market block and change to R_10,R_75,R_100,1HZ10V-1HZ100V,JD10-JD100,BOOM/CRASH - ANY volatility works")
