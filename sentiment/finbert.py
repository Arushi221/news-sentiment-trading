from sentiment.base import SentimentScorer 

class FinBertScorer(SentimentScorer):
    def __init__(self):
        pass 
    def score(self, text: str) -> float:
        # use model to score the text 
        # return float between -1 and 1
        pass
    # will implement with hugging face model later 