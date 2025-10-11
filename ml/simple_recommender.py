# ml/simple_recommender.py (fallback)
import pandas as pd
import numpy as np

class SimpleRecommender:
    def get_recommendation(self, symbol, data):
        """Recomendación simple basada en RSI manual"""
        if data is None or len(data) < 20:
            return {"signal": "NO_DATA", "confidence": 0}
        
        # Calcular RSI manualmente
        prices = data['close']
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        current_rsi = rsi.iloc[-1]
        
        if current_rsi < 30:
            return {"signal": "BUY", "confidence": 0.7, "reason": f"RSI {current_rsi:.1f} - Sobrevendido"}
        elif current_rsi > 70:
            return {"signal": "SELL", "confidence": 0.7, "reason": f"RSI {current_rsi:.1f} - Sobrecomprado"}
        else:
            return {"signal": "HOLD", "confidence": 0.5, "reason": f"RSI {current_rsi:.1f} - Neutral"}