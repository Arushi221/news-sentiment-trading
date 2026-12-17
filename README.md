# News Sentiment Trading

A contrarian S&P 500 strategy for [QuantConnect](https://www.quantconnect.com) / LEAN that buys SPY when news sentiment turns unusually negative and exits to cash once markets look stable again.

## How it works

1. **Sentiment:** every Tiingo news article (title + description) for SPY and 10 large S&P 500 stocks (AAPL, MSFT, AMZN, GOOGL, NVDA, JPM, BAC, XOM, JNJ, WMT) is scored with a small finance word list inspired by the Loughran-McDonald dictionary. Scores range from -1 (negative) to +1 (positive).
2. **Signal:** the daily average sentiment is smoothed over 5 days and turned into a z-score against the last ~6 months.
3. **Buy** 100% SPY when the z-score drops below -1 (fear).
4. **Sell** to cash when the z-score rises above 0.5 **and** 20-day realized volatility is below 15% (a "stable period").

A word list is used instead of a model like FinBERT because it's fast, deterministic and has no lookahead bias from training on future data.

## Parameters

All of these can be changed in `config.json` or with the QuantConnect optimizer.

| Parameter | Default | Meaning |
|---|---|---|
| `lookback_days` | 126 | Days of sentiment history for the z-score |
| `smooth_days` | 5 | Days averaged for the current sentiment |
| `entry_z` | -1.0 | Buy when the sentiment z-score is below this |
| `exit_z` | 0.5 | Sell when the z-score is above this... |
| `vol_threshold` | 0.15 | ...and annualized 20-day volatility is below this |

## Backtest (2017-01-01 to 2022-01-01, $100k)

| Metric | Value |
|---|---|
| Net profit | +43.0% (7.4% CAGR) |
| Sharpe ratio | 0.33 |
| Max drawdown | 29.4% |
| Win rate | 90% (~10 round trips) |
| Profit-loss ratio | 2.38 |
| Beta | 0.75 |

Buying on fear worked well (90% of trades won), but exiting during calm periods missed much of the 2017–2021 bull market, so the strategy **underperformed buy-and-hold SPY**. 2022 onward is held out for out-of-sample testing.

## Run it

With the [Lean CLI](https://www.lean.io/docs/v2/lean-cli), from your Lean workspace:

```bash
lean cloud backtest "news-sentiment-trading" --push
```

Tiingo news data is available in QuantConnect cloud backtests.

## Ideas to improve

- Exit after a fixed gain or holding period instead of on calm markets
- Scale down to a partial position rather than going fully to cash
- Score articles with FinBERT or an LLM
- Add an elections / policy-event calendar as a "stable government" signal

*Research project, not financial advice.*
