import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np

# --- 1. 頁面設定 (Cyberpunk 高對比 + 國際配色) ---
st.set_page_config(page_title="🦅 禹安stock", layout="wide", page_icon="🦅")

# CSS 強制高亮優化 (含下拉選單修復)
st.markdown("""
    <style>
    /* 全局背景黑化 */
    .stApp {
        background-color: #000000 !important;
    }
    
    /* 側邊欄深灰 */
    section[data-testid="stSidebar"] {
        background-color: #121212;
    }
    
    /* 強制所有文字高亮白 */
    .stMarkdown, .stText, h1, h2, h3, h4, h5, h6, p, label, span, div {
        color: #FFFFFF !important;
        opacity: 1 !important;
    }
    
    /* 指標卡片 (Metric) 數據顏色 */
    div[data-testid="stMetricValue"] {
        text-shadow: 0px 0px 8px rgba(255, 255, 255, 0.4);
    }
    
    /* 漲跌顏色定義 (國際版：綠漲紅跌) */
    .up-green { color: #00FF00 !important; font-weight: bold; text-shadow: 0 0 5px rgba(0,255,0,0.5); }
    .down-red { color: #FF0000 !important; font-weight: bold; text-shadow: 0 0 5px rgba(255,0,0,0.5); }
    
    /* 輸入框修復 */
    .stTextInput input, .stTextArea textarea {
        color: #FFFFFF !important;
        background-color: #222 !important;
        border: 1px solid #555;
    }
    
    /* --- 下拉選單 (Selectbox) 強力修復：黑底白字 --- */
    /* 選單外框 */
    div[data-baseweb="select"] > div {
        background-color: #222 !important;
        color: white !important;
        border: 1px solid #555 !important;
    }
    /* 選單內的文字 */
    div[data-baseweb="select"] span {
        color: white !important;
    }
    /* 下拉彈出的選單背景 */
    div[data-baseweb="menu"], div[data-baseweb="popover"] {
        background-color: #222 !important;
        border: 1px solid #444 !important;
    }
    /* 選項樣式 */
    li[role="option"] {
        background-color: #222 !important;
        color: white !important;
    }
    /* 滑鼠懸停選項 */
    li[role="option"]:hover, li[role="option"][aria-selected="true"] {
        background-color: #444 !important;
        color: #00FFFF !important;
    }
    /* SVG箭頭顏色 */
    div[data-baseweb="select"] svg {
        fill: white !important;
    }
    
    /* 連結按鈕樣式 */
    .link-btn {
        display: inline-block;
        padding: 8px 16px;
        background-color: #FF4B4B;
        color: white !important;
        text-decoration: none;
        border-radius: 5px;
        font-weight: bold;
        text-align: center;
        width: 100%;
        margin-bottom: 10px;
        border: 1px solid #FF0000;
    }
    .link-btn:hover {
        background-color: #FF0000;
        box-shadow: 0 0 10px #FF0000;
    }

    /* Badge Styles (Clean Version) */
    .badge-simple {
        font-size: 0.75em;
        padding: 2px 8px;
        border-radius: 10px;
        border: 1px solid #555;
        background-color: #222;
        color: #ddd !important;
        margin-right: 5px;
    }
    </style>
    """, unsafe_allow_html=True)

st.title("🦅 禹安stock")

# --- 內建產業雷達 ---
SECTOR_MAP = {
    "晶圓代工": ["2330.TW", "2303.TW", "5347.TWO", "6770.TW"],
    "IC設計": ["2454.TW", "3034.TW", "3035.TW", "2379.TW", "3529.TW", "3443.TW"],
    "AI伺服器": ["2317.TW", "3231.TW", "2382.TW", "2356.TW", "6669.TW", "2376.TW"],
    "散熱模組": ["3017.TW", "3324.TW", "3653.TW"],
    "航運貨櫃": ["2603.TW", "2609.TW", "2615.TW"],
    "航空": ["2618.TW", "2610.TW"],
    "重電能源": ["1513.TW", "1519.TW", "1503.TW", "1504.TW", "1605.TW"],
    "金融金控": ["2881.TW", "2882.TW", "2886.TW", "2891.TW", "5880.TW", "2892.TW"],
    "面板": ["2409.TW", "3481.TW"],
    "記憶體": ["2408.TW", "2344.TW", "8299.TW"],
    "網通": ["2345.TW", "5388.TW", "6285.TW"]
}

def get_auto_competitors(ticker):
    ticker = ticker.upper()
    for sector, stocks in SECTOR_MAP.items():
        if ticker in stocks:
            competitors = [s for s in stocks if s != ticker]
            return sector, competitors
    return "其他/權值", ["2330.TW", "2317.TW", "2454.TW"]

# --- 側邊欄設定 ---
with st.sidebar:
    st.markdown("""
        <a href="https://histock.tw/stock/broker8.aspx" target="_blank" class="link-btn">
            🏦 八大官股
        </a>
    """, unsafe_allow_html=True)

    st.header("⚙️ 參數設定")
    days_back = st.slider("分析 K 棒數", 60, 300, 150)
    
    st.markdown("### 📝 200檔 產業龍頭掃描池")
    
    # 200 檔完整清單
    default_pool = (
        "2330.TW, 2317.TW, 2454.TW, 2303.TW, 2308.TW, 2382.TW, 3008.TW, 3045.TW, 2412.TW, 2881.TW, "
        "2882.TW, 2891.TW, 2886.TW, 2884.TW, 5880.TW, 2892.TW, 2885.TW, 2880.TW, 2887.TW, 2890.TW, "
        "2603.TW, 2609.TW, 2615.TW, 2618.TW, 2634.TW, 2606.TW, 2605.TW, 5608.TW, "
        "3231.TW, 2356.TW, 2376.TW, 6669.TW, 3017.TW, 3035.TW, 3037.TW, 2344.TW, 2449.TW, 2313.TW, "
        "3661.TW, 3443.TW, 3529.TW, 6531.TW, 5269.TW, 6415.TW, 4961.TW, 8046.TW, 8299.TW, "
        "1513.TW, 1519.TW, 1503.TW, 1504.TW, 1605.TW, 6806.TW, 6219.TW, 6274.TW, "
        "1101.TW, 1102.TW, 1216.TW, 1301.TW, 1303.TW, 1326.TW, 1402.TW, 2002.TW, 2049.TW, 2059.TW, "
        "2912.TW, 9945.TW, 9941.TW, 9958.TW, 9910.TW, 6223.TW, 3481.TW, 2409.TW, 2324.TW, 2353.TW, "
        "3034.TW, 3036.TW, 3711.TW, 4938.TW, 5347.TWO, 6239.TW, 2492.TW, 2312.TW, 2354.TW, 2383.TW, "
        "2006.TW, 2014.TW, 2027.TW, 2352.TW, 2385.TW, 2395.TW, 2408.TW, 2421.TW, 2439.TW, 2458.TW, "
        "2481.TW, 2498.TW, 2542.TW, 2607.TW, 2614.TW, 2633.TW, 2637.TW, 3019.TW, 3023.TW, 3033.TW, "
        "3042.TW, 3044.TW, 3189.TW, 3227.TW, 3406.TW, 3532.TW, 3533.TW, 3596.TW, 3702.TW, 3706.TW, "
        "4904.TW, 4919.TW, 4958.TW, 4968.TW, 5203.TW, 5243.TW, 5285.TW, 5522.TW, 5871.TW, 5876.TW, "
        "6116.TW, 6176.TW, 6202.TW, 6213.TW, 6257.TW, 6269.TW, 6271.TW, 6278.TW, 6282.TW, 6285.TW"
    )
    user_tickers = st.text_area("編輯清單 (自動代入)", value=default_pool, height=250)
    ticker_list = [t.strip() for t in user_tickers.split(',') if t.strip()]

# --- 核心函數 ---

@st.cache_data(ttl=300)
def get_sector_performance():
    sectors_track = {
        "🤖 AI 與 半導體": SECTOR_MAP["晶圓代工"] + SECTOR_MAP["AI伺服器"],
        "🚢 航運運輸": SECTOR_MAP["航運貨櫃"] + SECTOR_MAP["航空"],
        "⚡ 重電能源": SECTOR_MAP["重電能源"],
        "🏦 金融護盤": SECTOR_MAP["金融金控"]
    }
    news_map = {
        "🤖 AI 與 半導體": "Semiconductor AI chips market news",
        "🚢 航運運輸": "Shipping freight rates container news",
        "⚡ 重電能源": "Energy grid power shortage news",
        "🏦 金融護盤": "Bank interest rate taiwan news"
    }
    sector_perf = []
    for name, symbols in sectors_track.items():
        try:
            data = yf.download(symbols[:3], period="2d", progress=False)['Close']
            if len(data) >= 2:
                changes = ((data.iloc[-1] - data.iloc[-2]) / data.iloc[-2]) * 100
                avg_change = changes.mean()
                sector_perf.append({
                    "name": name,
                    "change": avg_change,
                    "news_query": news_map.get(name, "Taiwan Stock News"),
                    "leaders": symbols[:3]
                })
        except: continue
    sector_perf.sort(key=lambda x: x['change'], reverse=True)
    return sector_perf

def calculate_technical_indicators(df):
    # MA
    df['MA5'] = df['Close'].rolling(window=5).mean()
    df['MA15'] = df['Close'].rolling(window=15).mean() 
    df['MA22'] = df['Close'].rolling(window=22).mean()
    
    # Bollinger
    df['std'] = df['Close'].rolling(window=15).std()
    df['Upper'] = df['MA15'] + (2.1 * df['std'])
    df['Lower'] = df['MA15'] - (2.1 * df['std'])
    
    mask = df['MA15'] != 0
    df['Bandwidth'] = 0.0
    df.loc[mask, 'Bandwidth'] = (df.loc[mask, 'Upper'] - df.loc[mask, 'Lower']) / df.loc[mask, 'MA15']
    
    # MACD & KD
    exp1 = df['Close'].ewm(span=12, adjust=False).mean()
    exp2 = df['Close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = exp1 - exp2
    df['Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
    
    low_min = df['Low'].rolling(window=9).min()
    high_max = df['High'].rolling(window=9).max()
    df['RSV'] = 50
    denom = high_max - low_min
    valid_denom = denom != 0
    df.loc[valid_denom, 'RSV'] = (df.loc[valid_denom, 'Close'] - low_min.loc[valid_denom]) / denom.loc[valid_denom] * 100
    df['K'] = df['RSV'].ewm(com=2).mean()
    df['D'] = df['K'].ewm(com=2).mean()
    
    df['Turnover'] = (df['Close'] * df['Volume']) / 100000000
    return df

def analyze_stock_patterns(ticker, days, hot_sector_stocks):
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=f"{days+30}d")
        info = stock.info
        if len(df) < 30: return None
        
        df = calculate_technical_indicators(df)
        curr = df.iloc[-1]
        prev = df.iloc[-2]
        
        change_pct = (curr['Close'] - prev['Close']) / prev['Close'] * 100
        
        # Fundamental
        pe = info.get('trailingPE', None)
        roe = info.get('returnOnEquity', 0)
        curr_assets = info.get('totalCurrentAssets', 0)
        curr_liab = info.get('totalCurrentLiabilities', 0)
        working_capital = None 
        if curr_assets and curr_liab:
            working_capital = (curr_assets - curr_liab) / 100000000
        
        # Technical
        recent_bw = df['Bandwidth'].iloc[-60:]
        is_squeeze_trend = curr['Bandwidth'] <= recent_bw.quantile(0.25)
        is_extreme_squeeze = curr['Bandwidth'] <= recent_bw.quantile(0.15)
        
        is_macd_gold = (curr['MACD'] > curr['Signal'])
        is_kd_gold = (curr['K'] > curr['D'])
        is_high_prob = is_extreme_squeeze and is_macd_gold and is_kd_gold
        
        is_in_hot_sector = ticker in hot_sector_stocks
        is_med_prob = is_squeeze_trend and is_in_hot_sector
        
        is_spine = False
        if len(df) > 20:
            prev_bw_low = df['Bandwidth'].iloc[-20:-3].mean() < 0.15
            poke_upper = any(df['High'].iloc[-3:] > df['Upper'].iloc[-3:])
            pull_back = curr['Close'] < curr['Upper']
            is_spine = prev_bw_low and poke_upper and pull_back
            
        return {
            "ticker": ticker,
            "name": info.get('longName', ticker),
            "close": curr['Close'],
            "change_pct": change_pct,
            "turnover": curr['Turnover'],
            "df": df,
            "indicators": {
                "k": curr['K'], "d": curr['D'],
                "macd": curr['MACD'], "macd_sig": curr['Signal'],
                "osc": curr['MACD'] - curr['Signal']
            },
            "fundamentals": {
                "pe": pe, "roe": roe, "working_capital": working_capital
            },
            "patterns": {
                "high_prob": is_high_prob,
                "med_prob": is_med_prob,
                "spine": is_spine,
                "is_squeeze_trend": is_squeeze_trend
            }
        }
    except: return None

# --- 主畫面 ---

# 1. 資金流向
st.header("1. 🌊 股市資金流向")

sectors = get_sector_performance()
hot_sector_leaders = []

if sectors:
    top_sector = sectors[0]
    hot_sector_leaders = top_sector['leaders']
    
    col1, col2 = st.columns([1, 2])
    with col1:
        st.markdown(f"### 🔥 最熱板塊：<span style='color:#FFD700'>{top_sector['name']}</span>", unsafe_allow_html=True)
        st.metric("板塊平均漲幅", f"+{top_sector['change']:.2f}%")
    with col2:
        st.info("國際題材佐證")
        st.markdown(f"👉 **[Google News: {top_sector['news_query']}]**", unsafe_allow_html=True)
        st.write(f"領頭羊: {', '.join([s.replace('.TW','') for s in top_sector['leaders']])}")

st.divider()

# 2. 掃描區
st.header("2. 🎯 符合型態之股票")
st.caption(f"目前掃描池規模：{len(ticker_list)} 檔重點股票")

if st.button("🚀 啟動全市場掃描", type="primary"):
    results = []
    bar = st.progress(0)
    for i, t in enumerate(ticker_list):
        data = analyze_stock_patterns(t, days_back, hot_sector_leaders)
        if data: results.append(data)
        bar.progress((i+1)/len(ticker_list))
    bar.empty()
    st.session_state['scan_results'] = results

if 'scan_results' in st.session_state:
    results = st.session_state['scan_results']
    
    t1, t2, t3, t4 = st.tabs(["💎 窄口高機率", "⚡ 窄口中機率", "🐉 隔日沖", "💰 成交重心"])
    
    # 繪製卡片函數 (修正 HTML 縮排以移除白色框框)
    def draw_card(m, border_color, badges_list):
        color_class = "up-green" if m['change_pct'] >= 0 else "down-red"
        arrow = "▲" if m['change_pct'] >= 0 else "▼"
        
        k = m['indicators']['k']
        d = m['indicators']['d']
        macd = m['indicators']['macd'] 
        osc = m['indicators']['osc']   
        
        # 標籤轉換為簡潔文字
        badges_html = "".join([f"<span class='badge-simple'>{b}</span>" for b in badges_list])

        # 注意：這裡使用 textwrap.dedent 風格的寫法（無縮排），防止 markdown 被誤判為代碼區塊
        st.markdown(f"""
<div style='background-color:#1e222d; padding:15px; border-radius:8px; margin-bottom:12px; border-left: 5px solid {border_color}; color:white;'>
<div style='display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;'>
<div>
<span style='font-size:1.2em; font-weight:bold; color:white;'>{m['ticker'].replace('.TW','')} {m['name']}</span>
</div>
<div style='text-align:right;'>
<span style='font-size:1.2em;' class='{color_class}'>${m['close']:.2f}</span>
<span style='font-size:1em; margin-left:8px;' class='{color_class}'>{arrow} {m['change_pct']:.2f}%</span>
</div>
</div>
<div style='display:flex; gap:15px; font-size:0.9em; color:#bbb; border-top:1px solid #333; padding-top:8px;'>
<span>K: <b style='color:#FFD700'>{k:.1f}</b></span>
<span>D: <b style='color:#00FFFF'>{d:.1f}</b></span>
<span>MACD: <b>{macd:.2f}</b></span>
<span>Osc: <b style='color:{"#00FF00" if osc >=0 else "#FF0000"}'>{osc:.2f}</b></span>
</div>
<div style='margin-top:8px;'>{badges_html}</div>
</div>
""", unsafe_allow_html=True)

    with t1:
        matches = [r for r in results if r['patterns']['high_prob']]
        if matches:
            for m in matches:
                draw_card(m, "#00C853", ["MACD金叉", "布林壓縮"])
        else: st.write("⚪ 無符合")

    with t2:
        matches = [r for r in results if r['patterns']['med_prob']]
        if matches:
            for m in matches:
                draw_card(m, "#2979FF", ["熱門板塊", "趨向壓縮"])
        else: st.write("⚪ 無符合")

    with t3:
        matches = [r for r in results if r['patterns']['spine']]
        if matches:
            for m in matches:
                draw_card(m, "#FFAB00", ["試盤壓回", "留意突破"])
        else: st.write("⚪ 無符合")
        
    with t4:
        sorted_list = sorted(results, key=lambda x: x['turnover'], reverse=True)[:15]
        matches = [r for r in sorted_list if r['patterns']['is_squeeze_trend']]
        if matches:
            for m in matches:
                draw_card(m, "#E040FB", ["爆量", "壓縮中"])
        else: st.write("⚪ 無符合")

    st.divider()

    # --- 3. 圖表分析 (三窗戰情版) ---
    st.header("3. 📊 實戰圖表 (自動產業對比)")
    tickers = [r['ticker'] for r in results]
    
    if tickers:
        selected_t = st.selectbox("選擇股票", tickers)
        target = next((r for r in results if r['ticker'] == selected_t), None)
        
        if target:
            # 自動辨識族群
            sector_name, auto_competitors = get_auto_competitors(selected_t)
            
            st.markdown(f"**⚡ 產業雷達偵測：** <span style='color:#00FFFF'>{sector_name}</span>", unsafe_allow_html=True)
            selected_competitors = st.multiselect("PK 對手 (系統自動建議)", auto_competitors, default=auto_competitors[:3])

            # 計算同業平均
            avg_pe = 0
            avg_roe = 0
            avg_wc = 0 
            
            if selected_competitors:
                pe_sum = 0
                roe_sum = 0
                wc_sum = 0
                count = 0
                for c in selected_competitors:
                    try:
                        s = yf.Ticker(c)
                        info = s.info
                        p = info.get('trailingPE')
                        r = info.get('returnOnEquity')
                        ca = info.get('totalCurrentAssets', 0)
                        cl = info.get('totalCurrentLiabilities', 0)
                        
                        if p and r:
                            pe_sum += p
                            roe_sum += r
                            wc_sum += (ca - cl) / 100000000
                            count += 1
                    except: pass
                
                if count > 0:
                    avg_pe = pe_sum / count
                    avg_roe = roe_sum / count
                    avg_wc = wc_sum / count

            # 顯示數據卡片
            st.subheader("🏢 體質與同業 PK (平均值)")
            f = target['fundamentals']
            c1, c2, c3, c4 = st.columns(4)
            
            # 1. 本益比
            pe_val = f['pe'] if f['pe'] else 0
            delta_pe = round(avg_pe - pe_val, 2) if (pe_val and avg_pe) else None
            c1.metric("本益比 (PE)", f"{pe_val:.2f}" if pe_val else "N/A", 
                      delta=f"{delta_pe} (比同業便宜)" if (delta_pe and delta_pe > 0) else f"{delta_pe} (比同業貴)",
                      delta_color="normal")
            
            # 2. 資金狀態
            wc = f['working_capital']
            wc_display = f"{wc:.2f} 億" if wc is not None else "N/A"
            delta_wc = round(wc - avg_wc, 2) if (wc is not None and avg_wc) else 0
            c2.metric("資金狀態 (流動資產-負債)", wc_display, 
                      delta=f"{delta_wc} (優於同業平均)" if delta_wc > 0 else f"{delta_wc} (低於同業)", 
                      delta_color="normal")
            
            # 3. ROE
            roe_val = f['roe']
            delta_roe = round((roe_val - avg_roe)*100, 2) if (roe_val and avg_roe) else None
            c3.metric("ROE (獲利能力)", f"{roe_val*100:.2f}%" if roe_val else "N/A", 
                      delta=f"{delta_roe}% (贏過同業)" if (delta_roe and delta_roe > 0) else f"{delta_roe}% (輸給同業)",
                      delta_color="normal")
            
            # 4. 同業
            c4.metric("同業平均 ROE", f"{avg_roe*100:.2f}%" if avg_roe else "N/A", help="比較對手之平均獲利能力")

            # 繪圖 (三窗：K線, KD, MACD)
            df = target['df']
            fig = make_subplots(rows=3, cols=1, shared_xaxes=True, 
                                row_heights=[0.5, 0.25, 0.25], vertical_spacing=0.03)
            
            # 1. K線 (主圖)
            fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'], 
                                         increasing_line_color='#00FF00', decreasing_line_color='#FF0000', name='K線'), row=1, col=1)
            
            # 均線
            fig.add_trace(go.Scatter(x=df.index, y=df['MA5'], line=dict(color='yellow', width=1.5), name='MA5'), row=1, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df['MA22'], line=dict(color='red', width=1.5), name='MA22'), row=1, col=1)
            
            # 布林
            fig.add_trace(go.Scatter(x=df.index, y=df['Lower'], line=dict(color='#00FFFF', width=2), name='下軌'), row=1, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df['Upper'], line=dict(color='#00FFFF', width=2), fill='tonexty', fillcolor='rgba(0, 255, 255, 0.08)', name='上軌'), row=1, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df['MA15'], line=dict(color='#E040FB', width=1.5, dash='dash'), name='中軌'), row=1, col=1)
            
            # 2. KD (副圖1)
            fig.add_trace(go.Scatter(x=df.index, y=df['K'], line=dict(color='#FFD700', width=1.5), name='K值'), row=2, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df['D'], line=dict(color='#2979FF', width=1.5), name='D值'), row=2, col=1)
            fig.add_hline(y=80, line_dash="dash", line_color="red", row=2, col=1)
            fig.add_hline(y=20, line_dash="dash", line_color="green", row=2, col=1)
            
            # 3. MACD (副圖2)
            hist = df['MACD'] - df['Signal']
            colors = ['#00FF00' if v >= 0 else '#FF0000' for v in hist]
            fig.add_trace(go.Bar(x=df.index, y=hist, marker_color=colors, name='MACD柱'), row=3, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df['MACD'], line=dict(color='#2979FF', width=1.5), name='DIF'), row=3, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df['Signal'], line=dict(color='#FF9100', width=1.5), name='DEM'), row=3, col=1)
            
            fig.update_layout(
                paper_bgcolor='#000000', plot_bgcolor='#000000', font=dict(color='#FFFFFF'),
                xaxis_rangeslider_visible=False, height=750,
                xaxis=dict(showgrid=True, gridcolor='#333'),
                yaxis=dict(showgrid=True, gridcolor='#333'),
                yaxis2=dict(showgrid=True, gridcolor='#333'),
                yaxis3=dict(showgrid=True, gridcolor='#333')
            )
            st.plotly_chart(fig, use_container_width=True)