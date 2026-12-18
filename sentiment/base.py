from abc import ABC, abstractmethod

class SentimentScorer(ABC):
    @abstractmethod
    def score(self, text: str) -> float:
        pass
