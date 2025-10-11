# strategies/base_strategy.py
from abc import ABC, abstractmethod

class BaseStrategy(ABC):
    @abstractmethod
    def generate_signal(self, data):
        pass

# strategies/moving_average_cross.py
class MovingAverageCrossStrategy(BaseStrategy):
    def __init__(self, short_window=20, long_window=50):
        self.short_window = short_window
        self.long_window = long_window
    
    def generate_signal(self, data):
        if len(data) < self.long_window:
            return "HOLD"
        
        data = data.copy()
        data['sma_short'] = data['close'].rolling(self.short_window).mean()
        data['sma_long'] = data['close'].rolling(self.long_window).mean()
        
        # Señal de cruce
        if (data['sma_short'].iloc[-2] <= data['sma_long'].iloc[-2] and 
            data['sma_short'].iloc[-1] > data['sma_long'].iloc[-1]):
            return "BUY"
        elif (data['sma_short'].iloc[-2] >= data['sma_long'].iloc[-2] and 
              data['sma_short'].iloc[-1] < data['sma_long'].iloc[-1]):
            return "SELL"
        
        return "HOLD"

# strategies/rsi_strategy.py
class RSIStrategy(BaseStrategy):
    def __init__(self, oversold=30, overbought=70):
        self.oversold = oversold
        self.overbought = overbought
    
    def generate_signal(self, data):
        if len(data) < 15:
            return "HOLD"
        
        # Calcular RSI
        delta = data['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        current_rsi = rsi.iloc[-1]
        
        if current_rsi < self.oversold:
            return "BUY"
        elif current_rsi > self.overbought:
            return "SELL"
        
        return "HOLD"