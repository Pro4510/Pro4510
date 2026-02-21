import yfinance as yf
import pandas_ta as ta
import pandas as pd

def test_indicators():
    symbol = "2330.TW"
    print(f"Testing data fetching for {symbol}...")
    df = yf.download(symbol, period="6mo")

    if df.empty:
        print("Error: No data fetched.")
        return False

    # Handle MultiIndex
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    print("Calculating indicators...")
    # MA
    df['MA5'] = ta.sma(df['Close'], length=5)
    # RSI
    df['RSI'] = ta.rsi(df['Close'], length=14)
    # MACD
    macd = ta.macd(df['Close'])
    df = pd.concat([df, macd], axis=1)

    print("Latest data with indicators:")
    print(df.tail())

    # Basic assertions
    assert 'MA5' in df.columns
    assert 'RSI' in df.columns
    assert 'MACD_12_26_9' in df.columns
    # Check if they have values (not all NaN)
    assert not df['MA5'].dropna().empty
    assert not df['RSI'].dropna().empty
    assert not df['MACD_12_26_9'].dropna().empty

    print("Success: Indicators calculated correctly.")
    return True

if __name__ == "__main__":
    if test_indicators():
        print("All tests passed!")
    else:
        exit(1)
