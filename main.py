# region imports
from AlgorithmImports import *
import re
from collections import deque
# endregion

# Small finance word lists (inspired by the Loughran-McDonald dictionary).
# A word list is used instead of FinBERT: it is fast, deterministic, and
# has no lookahead bias from a model trained on future data.
NEGATIVE = set("""
loss losses lose losing decline declines declined drop drops dropped fall falls
fell plunge plunges plunged slump slumps crash crashes crashed selloff sell-off
recession crisis fear fears worried worry concern concerns risk risks warning
warns warned downgrade downgraded cut cuts slashed layoffs bankruptcy default
lawsuit probe investigation fraud volatile volatility uncertainty uncertain
weak weaker weakness tumble tumbles tumbled sank sink slowdown inflation
tariff tariffs war sanctions shutdown turmoil panic bearish negative miss missed
""".split())
POSITIVE = set("""
gain gains gained rise rises rose rising rally rallies rallied surge surges
surged jump jumps jumped record high highs growth grow grows strong stronger
strength beat beats upgrade upgraded optimism optimistic confidence boost
boosted profit profits profitable recovery recover recovered rebound rebounds
bullish positive stable stability expand expansion outperform improve improved
improvement soar soars soared agreement deal approval approved
""".split())
WORD_RE = re.compile(r"[a-z\-]+")


def score_text(text):
    words = WORD_RE.findall(text.lower())
    pos = sum(w in POSITIVE for w in words)
    neg = sum(w in NEGATIVE for w in words)
    return (pos - neg) / (pos + neg + 1)   # -1 (very negative) .. +1


class NewsSentimentContrarian(QCAlgorithm):
    """
    Contrarian news-sentiment strategy on the S&P 500 (SPY).

    - Scores every Tiingo news article on SPY and large S&P 500 stocks.
    - Builds a daily sentiment series and its z-score vs the last
      `lookback_days` days.
    - BUY SPY when sentiment is unusually negative (z < entry_z): fear.
    - SELL to cash in "stable" periods: sentiment back to normal
      (z > exit_z) AND realized volatility below `vol_threshold`.
    """

    def initialize(self):
        self.set_start_date(2017, 1, 1)
        self.set_end_date(2022, 1, 1)      # keep 2022-2024 as out-of-sample
        self.set_cash(100_000)

        self._spy = self.add_equity("SPY", Resolution.MINUTE).symbol
        self.set_benchmark(self._spy)

        # Parameters (can be changed in the optimizer).
        self._lookback = int(self.get_parameter("lookback_days", 126))
        self._smooth = int(self.get_parameter("smooth_days", 5))
        self._entry_z = float(self.get_parameter("entry_z", -1.0))
        self._exit_z = float(self.get_parameter("exit_z", 0.5))
        self._vol_threshold = float(self.get_parameter("vol_threshold", 0.15))

        # News feeds: SPY + large S&P 500 constituents.
        tickers = ["SPY", "AAPL", "MSFT", "AMZN", "GOOGL", "NVDA",
                   "JPM", "BAC", "XOM", "JNJ", "WMT"]
        self._news = [
            self.add_data(
                TiingoNews, Symbol.create(t, SecurityType.EQUITY, Market.USA)
            ).symbol
            for t in tickers
        ]

        self._today_scores = []
        self._daily_sentiment = deque(maxlen=self._lookback)

        self.schedule.on(
            self.date_rules.every_day(self._spy),
            self.time_rules.after_market_open(self._spy, 30),
            self._rebalance,
        )
        # Warm up so the sentiment history is filled before trading.
        self.set_warm_up(timedelta(days=int(self._lookback * 1.5)))

    def on_data(self, data):
        for article in data.get(TiingoNews).values():
            text = f"{article.title} {article.description}"
            self._today_scores.append(score_text(text))

    def _rebalance(self):
        # Close out today's sentiment bucket.
        if self._today_scores:
            self._daily_sentiment.append(float(np.mean(self._today_scores)))
            self._today_scores = []

        if len(self._daily_sentiment) < max(self._lookback // 2, self._smooth + 2):
            return

        series = np.array(self._daily_sentiment)
        smoothed = series[-self._smooth:].mean()
        std = series.std()
        z = (smoothed - series.mean()) / std if std > 0 else 0.0

        closes = self.history(self._spy, 21, Resolution.DAILY)["close"]
        vol = closes.pct_change().std() * np.sqrt(252)

        self.plot("Sentiment", "Z-score", z)
        self.plot("Sentiment", "Entry", self._entry_z)
        self.plot("Sentiment", "Exit", self._exit_z)
        self.plot("Volatility", "20d realized", vol)

        if self.is_warming_up:
            return

        invested = self.portfolio[self._spy].invested
        if not invested and z < self._entry_z:
            self.set_holdings(self._spy, 1.0)
            self.debug(f"{self.time.date()} BUY  z={z:.2f} vol={vol:.2f}")
        elif invested and z > self._exit_z and vol < self._vol_threshold:
            self.liquidate(self._spy)
            self.debug(f"{self.time.date()} SELL z={z:.2f} vol={vol:.2f}")

        self.plot("Position", "In SPY", 1 if self.portfolio[self._spy].invested else 0)
