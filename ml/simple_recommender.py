# ml/simple_recommender.py
import pandas as pd
import numpy as np
from data_sources.database_manager import DatabaseManager

class SimpleTradingRecommender:
    def __init__(self):
        self.db_manager = DatabaseManager()
    
    def get_recommendation(self, symbol, lookback_days=100):
        """Recomendación simple basada en indicadores técnicos básicos"""
        data = self.db_manager.get_market_data(symbol, limit=lookback_days)
        
        if data is None or len(data) < 30:
            return {
                "symbol": symbol,
                "signal": "NO_DATA",
                "confidence": 0,
                "reason": "Datos insuficientes",
                "method": "SIMPLE"
            }
        
        # Asegurar que los datos son float
        prices = pd.to_numeric(data['close'], errors='coerce').dropna()
        
        if len(prices) < 20:
            return {
                "symbol": symbol,
                "signal": "NO_DATA", 
                "confidence": 0,
                "reason": "No hay suficientes precios válidos",
                "method": "SIMPLE"
            }
        
        # Calcular RSI
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        # Calcular SMA
        sma_20 = prices.rolling(20).mean()
        
        # Valores actuales
        current_rsi = rsi.iloc[-1] if not rsi.empty and not pd.isna(rsi.iloc[-1]) else 50
        current_price = prices.iloc[-1] if not prices.empty else 0
        current_sma_20 = sma_20.iloc[-1] if not sma_20.empty and not pd.isna(sma_20.iloc[-1]) else current_price
        
        # Lógica de trading simple
        if current_rsi < 30 and current_price < current_sma_20:
            signal = "BUY"
            confidence = 0.75
            reason = f"RSI {current_rsi:.1f} (sobreventa) + Precio bajo SMA20"
        elif current_rsi > 70 and current_price > current_sma_20:
            signal = "SELL"
            confidence = 0.75
            reason = f"RSI {current_rsi:.1f} (sobrecompra) + Precio sobre SMA20"
        elif current_rsi < 35:
            signal = "BUY"
            confidence = 0.65
            reason = f"RSI {current_rsi:.1f} (cercano a sobreventa)"
        elif current_rsi > 65:
            signal = "SELL" 
            confidence = 0.65
            reason = f"RSI {current_rsi:.1f} (cercano a sobrecompra)"
        else:
            signal = "HOLD"
            confidence = 0.6
            reason = f"RSI {current_rsi:.1f} (zona neutral)"
        
        return {
            "symbol": symbol,
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "current_price": float(current_price),
            "rsi": float(current_rsi),
            "sma_20": float(current_sma_20),
            "method": "SIMPLE"
        }