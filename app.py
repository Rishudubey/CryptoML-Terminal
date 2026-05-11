import customtkinter as ctk
import pandas as pd
import pickle
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from mplfinance.original_flavor import candlestick_ohlc
import requests
import threading
import time
from datetime import datetime
import tkinter as tk
from tkinter import messagebox

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

PROCESSED = r'C:\BCA Project 2\data\Processed'
MODELS    = r'C:\BCA Project 2\ml_models'

COIN_IDS = {
    'Bitcoin':  'bitcoin',
    'Ethereum': 'ethereum',
    'Solana':   'solana',
    'Dogecoin': 'dogecoin',
    'BNB':      'binancecoin',
    'XRP':      'ripple'
}

COIN_SYMBOLS = {
    'Bitcoin':  '₿',
    'Ethereum': 'Ξ',
    'Solana':   '◎',
    'Dogecoin': 'Ð',
    'BNB':      'BNB',
    'XRP':      'XRP',
}

C = {
    'bg':      '#090e1a',
    'panel':   '#0d1526',
    'card':    '#111e35',
    'border':  '#1e3a5f',
    'gold':    '#ffd700',
    'green':   '#00ff88',
    'red':     '#ff3355',
    'blue':    '#00aaff',
    'purple':  '#aa44ff',
    'cyan':    '#00ffff',
    'orange':  '#ff8800',
    'text':    '#e8f4fd',
    'subtext': '#5a7fa0',
    'btc':     '#f7931a',
    'eth':     '#627eea',
    'sol':     '#9945ff',
    'doge':    '#c3a634',
    'bnb':     '#f3ba2f',
    'xrp':     '#00aae4',
}

COIN_COLORS = {
    'Bitcoin':  C['btc'],
    'Ethereum': C['eth'],
    'Solana':   C['sol'],
    'Dogecoin': C['doge'],
    'BNB':      C['bnb'],
    'XRP':      C['xrp'],
}

def get_live_price(coin_id):
    try:
        url = (
            f"https://api.coingecko.com/api/v3/simple/price"
            f"?ids={coin_id}&vs_currencies=usd"
            f"&include_24hr_change=true"
            f"&include_market_cap=true"
            f"&include_24hr_vol=true"
        )
        r = requests.get(url, timeout=8).json()
        d = r[coin_id]
        return {
            'price':      d.get('usd', 0),
            'change':     d.get('usd_24h_change', 0),
            'market_cap': d.get('usd_market_cap', 0),
            'volume':     d.get('usd_24h_vol', 0),
        }
    except:
        return None

class CryptoApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("◈ CryptoML Terminal  —  Professional Trading Dashboard")
        self.geometry("1400x820")
        self.minsize(1200, 700)
        self.configure(fg_color=C['bg'])
        self.selected_coin = ctk.StringVar(value="Bitcoin")
        self.alert_prices  = {}
        self.prev_prices   = {}
        self.build_ui()
        self.load_all_charts()
        self.start_live_feed()

    # ═══════════════════════════════════════════════
    # BUILD UI
    # ═══════════════════════════════════════════════
    def build_ui(self):
        self.build_header()
        self.build_ticker()
        self.build_stats_bar()
        body = ctk.CTkFrame(self,
                   fg_color="transparent")
        body.pack(fill="both", expand=True,
                  padx=8, pady=(4,8))
        self.build_sidebar(body)
        self.build_main_panel(body)

    def build_header(self):
        h = ctk.CTkFrame(self,
               fg_color=C['panel'],
               corner_radius=0, height=62)
        h.pack(fill="x")
        h.pack_propagate(False)

        # Left — Logo
        left = ctk.CTkFrame(h,
                   fg_color="transparent")
        left.pack(side="left", padx=15)
        ctk.CTkLabel(left,
            text="◈ CRYPTOML",
            font=ctk.CTkFont("Courier", 24, "bold"),
            text_color=C['gold']
        ).pack(side="left")
        ctk.CTkLabel(left,
            text="  TERMINAL",
            font=ctk.CTkFont("Courier", 24, "bold"),
            text_color=C['cyan']
        ).pack(side="left")
        ctk.CTkLabel(left,
            text="   v2.0  |  ML POWERED  |  LIVE DATA",
            font=ctk.CTkFont("Courier", 10),
            text_color=C['subtext']
        ).pack(side="left", padx=10)

        # Right — Clock + Status
        right = ctk.CTkFrame(h,
                    fg_color="transparent")
        right.pack(side="right", padx=15)
        self.status_dot = ctk.CTkLabel(right,
            text="● LIVE",
            font=ctk.CTkFont("Courier", 12, "bold"),
            text_color=C['green']
        )
        self.status_dot.pack(side="right", padx=15)
        self.clock = ctk.CTkLabel(right,
            text="",
            font=ctk.CTkFont("Courier", 14, "bold"),
            text_color=C['cyan']
        )
        self.clock.pack(side="right", padx=5)

    def build_ticker(self):
        t = ctk.CTkFrame(self,
               fg_color=C['card'],
               corner_radius=0, height=38)
        t.pack(fill="x")
        t.pack_propagate(False)

        ctk.CTkLabel(t,
            text=" MARKETS ",
            font=ctk.CTkFont("Courier", 10, "bold"),
            text_color=C['subtext'],
            fg_color=C['border'],
            corner_radius=4
        ).pack(side="left", padx=8, pady=6)

        self.ticker_labels = {}
        for coin, color in COIN_COLORS.items():
            sym = COIN_SYMBOLS[coin]
            f = ctk.CTkFrame(t,
                    fg_color=C['panel'],
                    corner_radius=6)
            f.pack(side="left", padx=4, pady=5)
            lbl = ctk.CTkLabel(f,
                text=f" {sym} ---- ",
                font=ctk.CTkFont("Courier", 12, "bold"),
                text_color=color
            )
            lbl.pack(padx=6, pady=2)
            self.ticker_labels[coin] = lbl

    def build_stats_bar(self):
        s = ctk.CTkFrame(self,
               fg_color=C['panel'],
               corner_radius=0, height=70)
        s.pack(fill="x", pady=(2,0))
        s.pack_propagate(False)

        self.stat_cards = {}
        stats = [
            ('PRICE',      'price_stat',  C['gold']),
            ('24H CHANGE', 'change_stat', C['green']),
            ('MARKET CAP', 'mcap_stat',   C['cyan']),
            ('24H VOLUME', 'vol_stat',    C['purple']),
            ('RSI',        'rsi_stat',    C['orange']),
            ('SIGNAL',     'sig_stat',    C['blue']),
        ]
        for label, key, color in stats:
            card = ctk.CTkFrame(s,
                       fg_color=C['card'],
                       corner_radius=8)
            card.pack(side="left", expand=True,
                      fill="both", padx=4, pady=6)
            ctk.CTkLabel(card,
                text=label,
                font=ctk.CTkFont("Courier", 9, "bold"),
                text_color=C['subtext']
            ).pack(pady=(5,0))
            val = ctk.CTkLabel(card,
                text="---",
                font=ctk.CTkFont("Courier", 14, "bold"),
                text_color=color
            )
            val.pack(pady=(0,5))
            self.stat_cards[key] = val

    def build_sidebar(self, parent):
        sb = ctk.CTkFrame(parent,
                width=240, fg_color=C['panel'],
                corner_radius=12)
        sb.pack(side="left", fill="y", padx=(0,6))
        sb.pack_propagate(False)

        # Scrollable sidebar
        scroll = ctk.CTkScrollableFrame(sb,
                     fg_color="transparent")
        scroll.pack(fill="both", expand=True,
                    padx=5, pady=5)

        # ── Coin Buttons ─────────────────────────
        ctk.CTkLabel(scroll,
            text="▸ SELECT COIN",
            font=ctk.CTkFont("Courier", 11, "bold"),
            text_color=C['subtext']
        ).pack(pady=(10,5), anchor="w", padx=5)

        for coin, color in COIN_COLORS.items():
            sym = COIN_SYMBOLS[coin]
            btn = ctk.CTkRadioButton(scroll,
                text=f"  {sym}  {coin}",
                variable=self.selected_coin,
                value=coin,
                command=self.on_coin_change,
                font=ctk.CTkFont("Courier", 13, "bold"),
                text_color=color,
                fg_color=color,
                border_color=color,
                hover_color=C['card']
            )
            btn.pack(anchor="w", padx=10,
                     pady=3, fill="x")

        self._divider(scroll)

        # ── Model Selector ───────────────────────
        ctk.CTkLabel(scroll,
            text="▸ ML MODEL",
            font=ctk.CTkFont("Courier", 11, "bold"),
            text_color=C['subtext']
        ).pack(pady=(5,5), anchor="w", padx=5)

        self.model_var = ctk.StringVar(
            value="Random Forest")
        for m, icon in [("Random Forest","🌲"),
                        ("XGBoost","⚡")]:
            ctk.CTkRadioButton(scroll,
                text=f"  {icon}  {m}",
                variable=self.model_var,
                value=m,
                font=ctk.CTkFont("Courier", 12),
                text_color=C['blue'],
                fg_color=C['blue'],
                border_color=C['blue'],
            ).pack(anchor="w", padx=10,
                   pady=3, fill="x")

        self._divider(scroll)

        # ── Predict Button ───────────────────────
        ctk.CTkButton(scroll,
            text="⚡  RUN PREDICTION",
            command=self.predict,
            fg_color=C['gold'],
            hover_color="#e6c200",
            text_color=C['bg'],
            font=ctk.CTkFont("Courier", 14, "bold"),
            height=48,
            corner_radius=10
        ).pack(pady=8, padx=8, fill="x")

        # Signal box
        self.signal_box = ctk.CTkFrame(scroll,
            fg_color=C['card'], corner_radius=10)
        self.signal_box.pack(
            fill="x", padx=8, pady=4)
        self.pred_label = ctk.CTkLabel(
            self.signal_box,
            text="── SIGNAL ──",
            font=ctk.CTkFont("Courier", 16, "bold"),
            text_color=C['subtext']
        )
        self.pred_label.pack(pady=(12,2))
        self.conf_label = ctk.CTkLabel(
            self.signal_box,
            text="Run prediction first",
            font=ctk.CTkFont("Courier", 11),
            text_color=C['subtext']
        )
        self.conf_label.pack(pady=(0,12))

        self._divider(scroll)

        # ── Portfolio Calculator ─────────────────
        ctk.CTkLabel(scroll,
            text="▸ PORTFOLIO CALC",
            font=ctk.CTkFont("Courier", 11, "bold"),
            text_color=C['subtext']
        ).pack(pady=(5,5), anchor="w", padx=5)

        port_frame = ctk.CTkFrame(scroll,
            fg_color=C['card'], corner_radius=10)
        port_frame.pack(fill="x", padx=8, pady=4)

        ctk.CTkLabel(port_frame,
            text="Investment (USD $)",
            font=ctk.CTkFont("Courier", 10),
            text_color=C['subtext']
        ).pack(pady=(10,2))

        self.invest_entry = ctk.CTkEntry(
            port_frame,
            placeholder_text="e.g. 1000",
            font=ctk.CTkFont("Courier", 13),
            fg_color=C['panel'],
            border_color=C['border'],
            text_color=C['gold'],
            height=36
        )
        self.invest_entry.pack(
            padx=10, pady=4, fill="x")

        ctk.CTkLabel(port_frame,
            text="Days Ago",
            font=ctk.CTkFont("Courier", 10),
            text_color=C['subtext']
        ).pack(pady=(4,2))

        self.days_entry = ctk.CTkEntry(
            port_frame,
            placeholder_text="e.g. 365",
            font=ctk.CTkFont("Courier", 13),
            fg_color=C['panel'],
            border_color=C['border'],
            text_color=C['cyan'],
            height=36
        )
        self.days_entry.pack(
            padx=10, pady=4, fill="x")

        ctk.CTkButton(port_frame,
            text="CALCULATE RETURNS",
            command=self.calc_portfolio,
            fg_color=C['purple'],
            hover_color="#8833ee",
            text_color="white",
            font=ctk.CTkFont("Courier", 11, "bold"),
            height=36,
            corner_radius=8
        ).pack(padx=10, pady=6, fill="x")

        self.port_result = ctk.CTkLabel(
            port_frame,
            text="",
            font=ctk.CTkFont("Courier", 11, "bold"),
            wraplength=190,
            justify="center"
        )
        self.port_result.pack(pady=(0,10))

        self._divider(scroll)

        # ── Price Alert ──────────────────────────
        ctk.CTkLabel(scroll,
            text="▸ PRICE ALERT",
            font=ctk.CTkFont("Courier", 11, "bold"),
            text_color=C['subtext']
        ).pack(pady=(5,5), anchor="w", padx=5)

        alert_frame = ctk.CTkFrame(scroll,
            fg_color=C['card'], corner_radius=10)
        alert_frame.pack(fill="x", padx=8, pady=4)

        ctk.CTkLabel(alert_frame,
            text="Alert when price hits ($)",
            font=ctk.CTkFont("Courier", 10),
            text_color=C['subtext']
        ).pack(pady=(10,2))

        self.alert_entry = ctk.CTkEntry(
            alert_frame,
            placeholder_text="e.g. 50000",
            font=ctk.CTkFont("Courier", 13),
            fg_color=C['panel'],
            border_color=C['border'],
            text_color=C['orange'],
            height=36
        )
        self.alert_entry.pack(
            padx=10, pady=4, fill="x")

        ctk.CTkButton(alert_frame,
            text="SET ALERT",
            command=self.set_alert,
            fg_color=C['orange'],
            hover_color="#cc6600",
            text_color=C['bg'],
            font=ctk.CTkFont("Courier", 11, "bold"),
            height=36,
            corner_radius=8
        ).pack(padx=10, pady=6, fill="x")

        self.alert_status = ctk.CTkLabel(
            alert_frame,
            text="No alert set",
            font=ctk.CTkFont("Courier", 10),
            text_color=C['subtext']
        )
        self.alert_status.pack(pady=(0,10))

    def build_main_panel(self, parent):
        right = ctk.CTkFrame(parent,
                    fg_color=C['panel'],
                    corner_radius=12)
        right.pack(side="right", fill="both",
                   expand=True)

        self.tab = ctk.CTkTabview(right,
            fg_color=C['panel'],
            segmented_button_fg_color=C['card'],
            segmented_button_selected_color=C['gold'],
            segmented_button_selected_hover_color="#e6c200",
            segmented_button_unselected_color=C['card'],
            text_color=C['text'],
            corner_radius=10
        )
        self.tab.pack(fill="both", expand=True,
                      padx=6, pady=6)

        tabs = [
            "📈 Price",
            "🕯 Candles",
            "📊 RSI",
            "〰 MACD",
            "🔥 Volume",
            "📰 News",
        ]
        for t in tabs:
            self.tab.add(t)

        # Chart tabs
        chart_tabs = [
            ("📈 Price",  'fig1','ax1','canvas1'),
            ("🕯 Candles",'fig2','ax2','canvas2'),
            ("📊 RSI",    'fig3','ax3','canvas3'),
            ("〰 MACD",   'fig4','ax4','canvas4'),
            ("🔥 Volume", 'fig5','ax5','canvas5'),
        ]
        for tab_name, fn, an, cn in chart_tabs:
            fig, ax = plt.subplots(
                figsize=(9,4.5),
                facecolor=C['bg'])
            fig.patch.set_facecolor(C['bg'])
            canvas = FigureCanvasTkAgg(
                fig, self.tab.tab(tab_name))
            canvas.get_tk_widget().pack(
                fill="both", expand=True,
                padx=4, pady=4)
            setattr(self, fn, fig)
            setattr(self, an, ax)
            setattr(self, cn, canvas)

        # News tab
        self.build_news_tab()

    def build_news_tab(self):
        news_frame = ctk.CTkFrame(
            self.tab.tab("📰 News"),
            fg_color="transparent"
        )
        news_frame.pack(fill="both", expand=True,
                        padx=8, pady=8)

        top = ctk.CTkFrame(news_frame,
                  fg_color="transparent")
        top.pack(fill="x", pady=(0,8))

        ctk.CTkLabel(top,
            text="📰  CRYPTO NEWS FEED",
            font=ctk.CTkFont("Courier", 16, "bold"),
            text_color=C['gold']
        ).pack(side="left")

        ctk.CTkButton(top,
            text="🔄  REFRESH",
            command=self.load_news,
            fg_color=C['blue'],
            text_color=C['bg'],
            font=ctk.CTkFont("Courier", 12, "bold"),
            width=120, height=32,
            corner_radius=8
        ).pack(side="right")

        self.news_scroll = ctk.CTkScrollableFrame(
            news_frame,
            fg_color=C['card'],
            corner_radius=10
        )
        self.news_scroll.pack(fill="both",
                              expand=True)

        # Load news immediately
        threading.Thread(
            target=self.load_news,
            daemon=True).start()

    # ═══════════════════════════════════════════════
    # CHARTS
    # ═══════════════════════════════════════════════
    def load_all_charts(self):
        coin  = self.selected_coin.get()
        color = COIN_COLORS[coin]
        try:
            df = pd.read_csv(
                f'{PROCESSED}\\{coin.lower()}.csv',
                parse_dates=['Date']
            ).tail(180)

            # ── Price Chart ──────────────────────
            self.ax1.clear()
            self.ax1.fill_between(
                df['Date'],
                df['BB_Lower'], df['BB_Upper'],
                alpha=0.12, color=color)
            self.ax1.plot(
                df['Date'], df['BB_Upper'],
                color=color, lw=0.6,
                linestyle='--', alpha=0.4)
            self.ax1.plot(
                df['Date'], df['BB_Lower'],
                color=color, lw=0.6,
                linestyle='--', alpha=0.4)
            self.ax1.plot(
                df['Date'], df['Close'],
                color=color, lw=2,
                label=f'{coin}')
            self.ax1.plot(
                df['Date'], df['MA7'],
                color='white', lw=1,
                linestyle='--', alpha=0.5,
                label='MA7')
            self.ax1.plot(
                df['Date'], df['MA30'],
                color=C['cyan'], lw=1,
                linestyle='--', alpha=0.5,
                label='MA30')
            self.ax1.fill_between(
                df['Date'], df['Close'],
                df['Close'].min(),
                alpha=0.05, color=color)
            self._style_chart(
                self.ax1,
                f'{coin} — Price & Bollinger Bands')
            self.ax1.legend(
                facecolor=C['card'],
                labelcolor=C['text'],
                fontsize=9, loc='upper left')
            self.canvas1.draw()

            # ── Candlestick Chart ────────────────
            self.ax2.clear()
            df_candle = df.tail(60).copy()
            df_candle['DateNum'] = mdates.date2num(
                df_candle['Date'])
            ohlc = df_candle[[
                'DateNum','Open',
                'High','Low','Close'
            ]].values
            candlestick_ohlc(
                self.ax2, ohlc,
                width=0.6,
                colorup=C['green'],
                colordown=C['red'],
                alpha=0.85)
            self.ax2.xaxis.set_major_formatter(
                mdates.DateFormatter('%b %d'))
            self.ax2.xaxis.set_major_locator(
                mdates.WeekdayLocator(interval=2))
            plt.setp(self.ax2.xaxis
                     .get_majorticklabels(),
                     rotation=30)
            self._style_chart(
                self.ax2,
                f'{coin} — Candlestick (60 Days)')
            self.canvas2.draw()

            # ── RSI Chart ────────────────────────
            self.ax3.clear()
            self.ax3.fill_between(
                df['Date'], df['RSI'], 70,
                where=df['RSI'] >= 70,
                alpha=0.4, color=C['red'],
                label='Overbought')
            self.ax3.fill_between(
                df['Date'], df['RSI'], 30,
                where=df['RSI'] <= 30,
                alpha=0.4, color=C['green'],
                label='Oversold')
            self.ax3.plot(
                df['Date'], df['RSI'],
                color=C['gold'], lw=2)
            self.ax3.axhline(
                y=70, color=C['red'],
                linestyle='--', alpha=0.7,
                linewidth=1.2)
            self.ax3.axhline(
                y=30, color=C['green'],
                linestyle='--', alpha=0.7,
                linewidth=1.2)
            self.ax3.axhline(
                y=50, color=C['subtext'],
                linestyle='-', alpha=0.3)
            self.ax3.set_ylim(0, 100)
            self._style_chart(
                self.ax3,
                f'{coin} — RSI Indicator')
            self.ax3.legend(
                facecolor=C['card'],
                labelcolor=C['text'], fontsize=9)
            self.canvas3.draw()

            # ── MACD Chart ───────────────────────
            self.ax4.clear()
            hist = df['MACD'] - df['MACD_Signal']
            self.ax4.bar(
                df['Date'], hist,
                color=[C['green'] if v >= 0
                       else C['red']
                       for v in hist],
                alpha=0.6, width=1.5,
                label='Histogram')
            self.ax4.plot(
                df['Date'], df['MACD'],
                color=C['blue'], lw=1.8,
                label='MACD')
            self.ax4.plot(
                df['Date'], df['MACD_Signal'],
                color=C['orange'], lw=1.8,
                label='Signal')
            self.ax4.axhline(
                y=0, color=C['subtext'],
                linestyle='--', alpha=0.5)
            self._style_chart(
                self.ax4,
                f'{coin} — MACD')
            self.ax4.legend(
                facecolor=C['card'],
                labelcolor=C['text'], fontsize=9)
            self.canvas4.draw()

            # ── Volume Chart ─────────────────────
            self.ax5.clear()
            vol_colors = [
                C['green'] if c >= o
                else C['red']
                for c, o in zip(
                    df['Close'], df['Open'])
            ]
            self.ax5.bar(
                df['Date'], df['Volume'],
                color=vol_colors,
                alpha=0.85, width=1.5)
            self.ax5.plot(
                df['Date'],
                df['Volume'].rolling(7).mean(),
                color=C['gold'], lw=1.5,
                label='7D Avg Volume')
            self._style_chart(
                self.ax5,
                f'{coin} — Volume Analysis')
            self.ax5.legend(
                facecolor=C['card'],
                labelcolor=C['text'], fontsize=9)
            self.canvas5.draw()

            # Update RSI stat
            rsi_val = df['RSI'].iloc[-1]
            rsi_color = (
                C['red'] if rsi_val > 70
                else C['green'] if rsi_val < 30
                else C['gold']
            )
            self.stat_cards['rsi_stat'].configure(
                text=f"{rsi_val:.1f}",
                text_color=rsi_color)

        except Exception as e:
            print(f"Chart error: {e}")

    def _style_chart(self, ax, title):
        ax.set_facecolor(C['bg'])
        ax.tick_params(
            colors=C['subtext'], labelsize=8)
        ax.set_title(
            title, color=C['text'],
            fontsize=12,
            fontfamily='monospace', pad=10)
        for spine in ax.spines.values():
            spine.set_color(C['border'])
        ax.figure.patch.set_facecolor(C['bg'])
        ax.grid(
            True, alpha=0.08,
            color=C['border'],
            linestyle='--')

    # ═══════════════════════════════════════════════
    # PREDICTION
    # ═══════════════════════════════════════════════
    def predict(self):
        coin = self.selected_coin.get()
        try:
            df = pd.read_csv(
                f'{PROCESSED}\\{coin.lower()}.csv'
            ).dropna()
            scaler = pickle.load(
                open(f'{MODELS}\\scaler.pkl','rb'))
            mf = (f'{MODELS}\\model_rf.pkl'
                  if 'Forest' in self.model_var.get()
                  else f'{MODELS}\\model_xgb.pkl')
            model = pickle.load(open(mf,'rb'))
            FEAT = [
                'MA7','MA30','MA90','RSI',
                'MACD','MACD_Signal','BB_Width',
                'OBV','Volatility','Volume'
            ]
            latest = scaler.transform(
                df[FEAT].iloc[-1:])
            pred  = model.predict(latest)[0]
            proba = model.predict_proba(
                latest)[0][pred]

            if pred == 1:
                self.pred_label.configure(
                    text="▲  BUY SIGNAL",
                    text_color=C['green'])
                self.signal_box.configure(
                    fg_color='#0a2a15')
                self.stat_cards[
                    'sig_stat'].configure(
                    text="▲ BUY",
                    text_color=C['green'])
            else:
                self.pred_label.configure(
                    text="▼  SELL SIGNAL",
                    text_color=C['red'])
                self.signal_box.configure(
                    fg_color='#2a0a0a')
                self.stat_cards[
                    'sig_stat'].configure(
                    text="▼ SELL",
                    text_color=C['red'])

            self.conf_label.configure(
                text=f"Confidence: {proba*100:.1f}%",
                text_color=C['text'])

        except Exception as e:
            self.pred_label.configure(
                text="Error!",
                text_color=C['red'])

    # ═══════════════════════════════════════════════
    # PORTFOLIO CALCULATOR
    # ═══════════════════════════════════════════════
    def calc_portfolio(self):
        coin = self.selected_coin.get()
        try:
            invest = float(
                self.invest_entry.get())
            days   = int(self.days_entry.get())
            df = pd.read_csv(
                f'{PROCESSED}\\{coin.lower()}.csv',
                parse_dates=['Date']
            )
            if days > len(df):
                days = len(df) - 1
            old_price = df['Close'].iloc[
                -(days+1)]
            new_price = df['Close'].iloc[-1]
            coins_bought = invest / old_price
            now_worth    = coins_bought * new_price
            profit       = now_worth - invest
            pct          = (profit / invest) * 100

            if profit >= 0:
                txt = (
                    f"Invested: ${invest:,.0f}\n"
                    f"Now worth: ${now_worth:,.0f}\n"
                    f"Profit: +${profit:,.0f}\n"
                    f"Return: +{pct:.1f}% 🚀"
                )
                self.port_result.configure(
                    text=txt,
                    text_color=C['green'])
            else:
                txt = (
                    f"Invested: ${invest:,.0f}\n"
                    f"Now worth: ${now_worth:,.0f}\n"
                    f"Loss: -${abs(profit):,.0f}\n"
                    f"Return: {pct:.1f}%"
                )
                self.port_result.configure(
                    text=txt,
                    text_color=C['red'])
        except Exception as e:
            self.port_result.configure(
                text="Enter valid numbers!",
                text_color=C['orange'])

    # ═══════════════════════════════════════════════
    # PRICE ALERT
    # ═══════════════════════════════════════════════
    def set_alert(self):
        coin = self.selected_coin.get()
        try:
            price = float(self.alert_entry.get())
            self.alert_prices[coin] = price
            self.alert_status.configure(
                text=f"Alert set: ${price:,.0f}",
                text_color=C['orange'])
        except:
            self.alert_status.configure(
                text="Enter valid price!",
                text_color=C['red'])

    def check_alerts(self, coin, price):
        if coin in self.alert_prices:
            target = self.alert_prices[coin]
            prev   = self.prev_prices.get(
                coin, 0)
            if ((prev < target <= price) or
                    (prev > target >= price)):
                messagebox.showinfo(
                    "PRICE ALERT!",
                    f"{coin} hit your target!\n"
                    f"Price: ${price:,.2f}\n"
                    f"Target: ${target:,.2f}"
                )
                del self.alert_prices[coin]
                self.alert_status.configure(
                    text="Alert triggered!",
                    text_color=C['green'])

    # ═══════════════════════════════════════════════
    # NEWS FEED
    # ═══════════════════════════════════════════════
    def load_news(self):
        try:
            url = (
                "https://cryptopanic.com/api/free/v1/posts/"
                "?auth_token=free&kind=news&public=true"
            )
            r = requests.get(url, timeout=10).json()
            articles = r.get('results', [])[:12]

            for w in self.news_scroll.winfo_children():
                w.destroy()

            if not articles:
                raise Exception("No articles")

            for i, art in enumerate(articles):
                card = ctk.CTkFrame(
                    self.news_scroll,
                    fg_color=C['panel'],
                    corner_radius=8)
                card.pack(fill="x", pady=4, padx=4)

                # Top row — number + source
                top = ctk.CTkFrame(card,
                    fg_color="transparent")
                top.pack(fill="x", padx=10,
                         pady=(8,2))

                ctk.CTkLabel(top,
                    text=f"#{i+1}",
                    font=ctk.CTkFont("Courier", 10),
                    text_color=C['subtext'],
                    width=25
                ).pack(side="left")

                source = art.get('source', {})
                source_name = source.get(
                    'title', 'Unknown')
                ctk.CTkLabel(top,
                    text=f"via {source_name}",
                    font=ctk.CTkFont("Courier", 10),
                    text_color=C['blue']
                ).pack(side="right")

                # Title
                title = art.get('title', '')[:90]
                ctk.CTkLabel(card,
                    text=f"  {title}",
                    font=ctk.CTkFont(
                        "Courier", 12, "bold"),
                    text_color=C['text'],
                    wraplength=650,
                    justify="left"
                ).pack(anchor="w", padx=10,
                       pady=(2,2))

                # Time
                published = art.get(
                    'published_at', '')[:10]
                ctk.CTkLabel(card,
                    text=f"  📅 {published}",
                    font=ctk.CTkFont("Courier", 10),
                    text_color=C['subtext']
                ).pack(anchor="w", padx=10,
                       pady=(0,8))

        except Exception as e:
            # Fallback — RSS Feed
            try:
                import xml.etree.ElementTree as ET
                rss = requests.get(
                    "https://feeds.feedburner.com"
                    "/CoinDesk",
                    timeout=10
                )
                root = ET.fromstring(rss.content)
                items = root.findall('.//item')[:12]

                for w in self.news_scroll\
                        .winfo_children():
                    w.destroy()

                for i, item in enumerate(items):
                    title = item.find(
                        'title').text or ''
                    pubdate = item.find(
                        'pubDate')
                    date = pubdate.text[:16] \
                        if pubdate is not None \
                        else ''

                    card = ctk.CTkFrame(
                        self.news_scroll,
                        fg_color=C['panel'],
                        corner_radius=8)
                    card.pack(fill="x", pady=4,
                              padx=4)

                    ctk.CTkLabel(card,
                        text=f"  #{i+1}  "
                             f"📰  {title[:85]}",
                        font=ctk.CTkFont(
                            "Courier", 12, "bold"),
                        text_color=C['text'],
                        wraplength=650,
                        justify="left"
                    ).pack(anchor="w", padx=10,
                           pady=(10,2))

                    ctk.CTkLabel(card,
                        text=f"  📅 {date}"
                             f"  —  CoinDesk",
                        font=ctk.CTkFont(
                            "Courier", 10),
                        text_color=C['blue']
                    ).pack(anchor="w", padx=10,
                           pady=(0,8))

            except Exception as e2:
                # Final fallback — static headlines
                for w in self.news_scroll\
                        .winfo_children():
                    w.destroy()

                ctk.CTkLabel(
                    self.news_scroll,
                    text="⚠  Could not load news."
                         "\n\nCheck your internet"
                         " connection\nand click"
                         " Refresh to try again.",
                    font=ctk.CTkFont(
                        "Courier", 13),
                    text_color=C['orange'],
                    justify="center"
                ).pack(pady=40)
            r = requests.get(url, timeout=10).json()
            articles = r.get('data', [])[:12]

            for w in self.news_scroll.winfo_children():
                w.destroy()

            for i, art in enumerate(articles):
                card = ctk.CTkFrame(
                    self.news_scroll,
                    fg_color=C['panel'],
                    corner_radius=8)
                card.pack(fill="x", pady=4,
                          padx=4)

                top = ctk.CTkFrame(card,
                    fg_color="transparent")
                top.pack(fill="x", padx=10,
                         pady=(8,2))

                ctk.CTkLabel(top,
                    text=f"#{i+1}",
                    font=ctk.CTkFont(
                        "Courier", 10),
                    text_color=C['subtext'],
                    width=25
                ).pack(side="left")

                title = art.get('title','')[:80]
                ctk.CTkLabel(card,
                    text=title,
                    font=ctk.CTkFont(
                        "Courier", 12, "bold"),
                    text_color=C['text'],
                    wraplength=650,
                    justify="left"
                ).pack(anchor="w", padx=10,
                       pady=(2,4))

                desc = art.get('description',
                               '')[:120]
                if desc:
                    ctk.CTkLabel(card,
                        text=desc + "...",
                        font=ctk.CTkFont(
                            "Courier", 10),
                        text_color=C['subtext'],
                        wraplength=650,
                        justify="left"
                    ).pack(anchor="w", padx=10,
                           pady=(0,8))

        except:
            # Fallback headlines
            headlines = [
                "Bitcoin consolidates above key support levels",
                "Ethereum network activity reaches new highs",
                "Solana DeFi ecosystem continues rapid expansion",
                "Crypto market shows bullish momentum this week",
                "Institutional investors increase crypto holdings",
                "XRP legal clarity boosts investor confidence",
            ]
            for w in self.news_scroll.winfo_children():
                w.destroy()
            for h in headlines:
                card = ctk.CTkFrame(
                    self.news_scroll,
                    fg_color=C['panel'],
                    corner_radius=8)
                card.pack(fill="x", pady=3,
                          padx=4)
                ctk.CTkLabel(card,
                    text=f"  📰  {h}",
                    font=ctk.CTkFont(
                        "Courier", 12),
                    text_color=C['text']
                ).pack(anchor="w", padx=10,
                       pady=10)

    # ═══════════════════════════════════════════════
    # LIVE FEED + CLOCK
    # ═══════════════════════════════════════════════
    def on_coin_change(self):
        self.load_all_charts()
        coin    = self.selected_coin.get()
        coin_id = COIN_IDS[coin]
        color   = COIN_COLORS[coin]
        data    = get_live_price(coin_id)
        if data:
            p  = data['price']
            ch = data['change']
            self.update_stats(coin, data, color)
            self.prev_prices[coin] = p
            self.check_alerts(coin, p)

    def update_stats(self, coin, data, color):
        p  = data['price']
        ch = data['change']
        mc = data['market_cap']
        v  = data['volume']

        self.stat_cards['price_stat'].configure(
            text=f"${p:,.0f}",
            text_color=color)

        c_color = (C['green'] if ch >= 0
                   else C['red'])
        arrow = "▲" if ch >= 0 else "▼"
        self.stat_cards['change_stat'].configure(
            text=f"{arrow}{abs(ch):.2f}%",
            text_color=c_color)

        self.stat_cards['mcap_stat'].configure(
            text=f"${mc/1e9:.1f}B",
            text_color=C['cyan'])

        self.stat_cards['vol_stat'].configure(
            text=f"${v/1e9:.2f}B",
            text_color=C['purple'])

        self.price_label.configure(
            text=f"${p:,.2f}",
            text_color=color)
        self.change_label.configure(
            text=f"{arrow} {abs(ch):.2f}% (24h)",
            text_color=c_color)

    def start_live_feed(self):
        def update():
            while True:
                now = datetime.now().strftime(
                    "%H:%M:%S  %d %b %Y")
                try:
                    self.clock.configure(text=now)
                except:
                    pass

                for coin, coin_id in COIN_IDS.items():
                    data = get_live_price(coin_id)
                    if data:
                        p  = data['price']
                        ch = data['change']

                        # Flash animation
                        prev = self.prev_prices.get(
                            coin)
                        if prev:
                            flash = (
                                C['green']
                                if p > prev
                                else C['red']
                                if p < prev
                                else COIN_COLORS[coin]
                            )
                            try:
                                self.ticker_labels[
                                    coin].configure(
                                    text_color=flash)
                                time.sleep(0.15)
                            except:
                                pass

                        arrow = ("▲" if ch >= 0
                                 else "▼")
                        color = (C['green']
                                 if ch >= 0
                                 else C['red'])
                        sym = COIN_SYMBOLS[coin]
                        try:
                            self.ticker_labels[
                                coin].configure(
                                text=(
                                    f" {sym} "
                                    f"${p:,.0f} "
                                    f"{arrow}"
                                    f"{abs(ch):.1f}%"
                                    f" "
                                ),
                                text_color=color)
                        except:
                            pass

                        self.prev_prices[coin] = p
                        self.check_alerts(coin, p)

                    time.sleep(0.4)
                time.sleep(28)

        threading.Thread(
            target=update, daemon=True).start()

    def _divider(self, parent):
        ctk.CTkFrame(parent,
            height=1,
            fg_color=C['border']
        ).pack(fill="x", padx=10, pady=8)

if __name__ == "__main__":
    app = CryptoApp()
    app.mainloop()