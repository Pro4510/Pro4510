import streamlit as st
import yfinance as yf
import pandas as pd
import pandas_ta as ta
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime

# Page configuration
st.set_page_config(page_title="台股技術指標分析軟體", layout="wide")

st.title("📈 台股技術指標分析軟體")

# Sidebar for user inputs
st.sidebar.header("設定")

stock_input = st.sidebar.text_input("輸入股票代碼 (例如: 2330, 2454, 6933)", value="2330")

period_options = {
    "1個月": "1mo",
    "3個月": "3mo",
    "6個月": "6mo",
    "1年": "1y",
    "2年": "2y",
    "5年": "5y",
    "全部": "max"
}
period_label = st.sidebar.selectbox("選擇時間範圍", options=list(period_options.keys()), index=3)
period = period_options[period_label]

st.sidebar.subheader("技術指標")
show_ma = st.sidebar.checkbox("移動平均線 (MA)", value=True)
ma_periods = st.sidebar.multiselect("MA 週期", options=[5, 10, 20, 60, 120, 240], default=[5, 20, 60])

show_bb = st.sidebar.checkbox("布林通道 (Bollinger Bands)", value=False)
show_rsi = st.sidebar.checkbox("相對強弱指數 (RSI)", value=True)
show_macd = st.sidebar.checkbox("平滑異同移動平均線 (MACD)", value=True)
show_kd = st.sidebar.checkbox("隨機指標 (KD)", value=False)

def get_stock_data(symbol, period):
    # Handle Taiwan stock suffixes
    if symbol.isdigit():
        ticker_tw = f"{symbol}.TW"
        ticker_two = f"{symbol}.TWO"

        data = yf.download(ticker_tw, period=period)
        if data.empty:
            data = yf.download(ticker_two, period=period)
            if not data.empty:
                symbol = ticker_two
            else:
                return None, None
        else:
            symbol = ticker_tw
    else:
        data = yf.download(symbol, period=period)

    # Handle MultiIndex columns in newer yfinance versions
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)

    return data, symbol

if stock_input:
    with st.spinner(f"正在讀取 {stock_input} 的數據..."):
        df, actual_symbol = get_stock_data(stock_input, period)

    if df is not None and not df.empty:
        # Stock Info
        ticker = yf.Ticker(actual_symbol)
        try:
            info = ticker.info
            stock_name = info.get('longName', actual_symbol)
        except Exception:
            stock_name = actual_symbol

        current_price = df['Close'].iloc[-1]

        col1, col2, col3 = st.columns(3)
        col1.metric("股票", f"{stock_name} ({actual_symbol})")
        col2.metric("最新股價", f"{current_price:.2f}")

        if len(df) > 1:
            price_change = current_price - df['Close'].iloc[-2]
            pct_change = (price_change / df['Close'].iloc[-2]) * 100
            col3.metric("漲跌", f"{price_change:.2f} ({pct_change:.2f}%)")
        else:
            col3.metric("漲跌", "N/A")

        # Indicator Calculations
        if show_ma:
            for p in ma_periods:
                df[f'MA{p}'] = ta.sma(df['Close'], length=p)

        if show_bb:
            bb = ta.bbands(df['Close'], length=20, std=2)
            df = pd.concat([df, bb], axis=1)

        if show_rsi:
            df['RSI'] = ta.rsi(df['Close'], length=14)

        if show_macd:
            macd = ta.macd(df['Close'])
            df = pd.concat([df, macd], axis=1)

        if show_kd:
            kd = ta.stoch(df['High'], df['Low'], df['Close'])
            df = pd.concat([df, kd], axis=1)

        # Plotting
        num_rows = 1
        row_heights = [0.6]

        if show_rsi:
            num_rows += 1
            row_heights.append(0.15)
        if show_macd:
            num_rows += 1
            row_heights.append(0.15)
        if show_kd:
            num_rows += 1
            row_heights.append(0.15)

        # Adjust row heights to sum to 1
        total_height = sum(row_heights)
        row_heights = [h/total_height for h in row_heights]

        fig = make_subplots(rows=num_rows, cols=1, shared_xaxes=True,
                           vertical_spacing=0.03,
                           row_heights=row_heights)

        # Candlestick
        fig.add_trace(go.Candlestick(x=df.index,
                                     open=df['Open'],
                                     high=df['High'],
                                     low=df['Low'],
                                     close=df['Close'],
                                     name="K線"), row=1, col=1)

        # MA
        if show_ma:
            for p in ma_periods:
                fig.add_trace(go.Scatter(x=df.index, y=df[f'MA{p}'], name=f'MA{p}', line=dict(width=1)), row=1, col=1)

        # Bollinger Bands
        if show_bb:
            fig.add_trace(go.Scatter(x=df.index, y=df['BBL_20_2.0'], name='BB Lower', line=dict(color='gray', dash='dash')), row=1, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df['BBU_20_2.0'], name='BB Upper', line=dict(color='gray', dash='dash'), fill='tonexty'), row=1, col=1)

        current_row = 2
        if show_rsi:
            fig.add_trace(go.Scatter(x=df.index, y=df['RSI'], name='RSI', line=dict(color='purple')), row=current_row, col=1)
            fig.add_hline(y=70, line_dash="dash", line_color="red", row=current_row, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="green", row=current_row, col=1)
            fig.update_yaxes(title_text="RSI", row=current_row, col=1)
            current_row += 1

        if show_macd:
            fig.add_trace(go.Scatter(x=df.index, y=df['MACD_12_26_9'], name='MACD', line=dict(color='blue')), row=current_row, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df['MACDs_12_26_9'], name='Signal', line=dict(color='orange')), row=current_row, col=1)
            fig.add_bar(x=df.index, y=df['MACDh_12_26_9'], name='Hist', row=current_row, col=1)
            fig.update_yaxes(title_text="MACD", row=current_row, col=1)
            current_row += 1

        if show_kd:
            fig.add_trace(go.Scatter(x=df.index, y=df['STOCHk_14_3_3'], name='K', line=dict(color='blue')), row=current_row, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df['STOCHd_14_3_3'], name='D', line=dict(color='orange')), row=current_row, col=1)
            fig.add_hline(y=80, line_dash="dash", line_color="red", row=current_row, col=1)
            fig.add_hline(y=20, line_dash="dash", line_color="green", row=current_row, col=1)
            fig.update_yaxes(title_text="KD", row=current_row, col=1)
            current_row += 1

        fig.update_layout(height=800, xaxis_rangeslider_visible=False,
                          template="plotly_white", showlegend=True)

        st.plotly_chart(fig, width="stretch")

        # Data table
        st.subheader("最新數據")
        latest_data = df.tail(10).iloc[::-1] # Last 10 days, reversed
        st.dataframe(latest_data)

    else:
        st.error(f"找不到股票代碼 '{stock_input}' 的數據，請檢查代碼是否正確。")

else:
    st.info("請在側邊欄輸入股票代碼。")
