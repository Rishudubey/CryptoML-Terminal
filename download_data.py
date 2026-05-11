import yfinance as yf
import requests
import pandas as pd
import os

print("🚀 Starting All Downloads...")
print("="*45)

RAW = r'C:\BCA Project 2\data\raw'
os.makedirs(RAW, exist_ok=True)

# ════════════════════════════════════════════
# STEP 1 — Yahoo Finance (Main CSV Data)
# ════════════════════════════════════════════
print("\n📥 STEP 1: Downloading from Yahoo Finance...")

tickers = {
    'BTC-USD':  'bitcoin',
    'ETH-USD':  'ethereum',
    'SOL-USD':  'solana',
    'DOGE-USD': 'dogecoin',
    'BNB-USD':  'bnb',
    'XRP-USD':  'xrp',
}

for ticker, name in tickers.items():
    try:
        df = yf.download(ticker, start='2019-01-01', progress=False)
        df.to_csv(f'{RAW}\\{name}.csv')
        print(f"   ✅ {name}.csv — {len(df)} rows saved")
    except Exception as e:
        print(f"   ❌ {name} failed: {e}")

# ════════════════════════════════════════════
# STEP 2 — Fear & Greed Index (Fixed)
# ════════════════════════════════════════════
print("\n📥 STEP 2: Downloading Fear & Greed Index...")

try:
    r = requests.get(
        "https://api.alternative.me/fng/?limit=0&format=json",
        timeout=15
    )
    data = r.json()
    records = data['data']
    df_fng = pd.DataFrame(records)
    df_fng = df_fng[['timestamp', 'value', 'value_classification']]
    df_fng.columns = ['Date', 'FNG_Value', 'FNG_Label']
    df_fng['Date'] = pd.to_datetime(
        df_fng['Date'].astype(int), unit='s'
    )
    df_fng = df_fng.sort_values('Date').reset_index(drop=True)
    df_fng.to_csv(f'{RAW}\\fear_greed.csv', index=False)
    print(f"   ✅ fear_greed.csv — {len(df_fng)} rows saved")
except Exception as e:
    print(f"   ❌ Fear & Greed failed: {e}")

# ════════════════════════════════════════════
# STEP 3 — CoinGecko Live Data
# ════════════════════════════════════════════
print("\n📥 STEP 3: Downloading from CoinGecko...")

cg_coins = [
    'bitcoin',
    'ethereum',
    'solana',
    'dogecoin',
    'binancecoin',
    'ripple'
]

for coin in cg_coins:
    try:
        url = (
            f"https://api.coingecko.com/api/v3/coins/{coin}"
            f"/market_chart?vs_currency=usd&days=365&interval=daily"
        )
        response = requests.get(url, timeout=15).json()

        prices  = pd.DataFrame(
            response['prices'],
            columns=['timestamp', 'Close']
        )
        volumes = pd.DataFrame(
            response['total_volumes'],
            columns=['timestamp', 'Volume']
        )

        df = prices.merge(volumes, on='timestamp')
        df['Date'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.drop('timestamp', axis=1, inplace=True)
        df = df[['Date', 'Close', 'Volume']]

        df.to_csv(f'{RAW}\\{coin}_live.csv', index=False)
        print(f"   ✅ {coin}_live.csv — {len(df)} rows saved")

    except Exception as e:
        print(f"   ❌ {coin} failed: {e}")

# ════════════════════════════════════════════
# FINAL SUMMARY
# ════════════════════════════════════════════
print("\n" + "="*45)
print("🎉 ALL DOWNLOADS COMPLETE!")
print(f"📁 All files saved in:")
print(f"   {RAW}")
print("="*45)

print("\n📋 Files in your folder:")
for f in os.listdir(RAW):
    size = os.path.getsize(f'{RAW}\\{f}')
    print(f"   📄 {f} ({size//1024} KB)")