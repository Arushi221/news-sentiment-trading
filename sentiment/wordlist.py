import re
from sentiment.base import SentimentScorer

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


class WordListScorer(SentimentScorer):
    def score(self, text: str) -> float:
        words = WORD_RE.findall(text.lower())
        pos = sum(w in POSITIVE for w in words)
        neg = sum(w in NEGATIVE for w in words)
        return (pos - neg) / (pos + neg + 1)
