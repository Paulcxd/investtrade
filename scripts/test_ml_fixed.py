# scripts/test_ml_fixed.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ml.recommender import TradingRecommender
from data_sources.database_manager import DatabaseManager
import pandas as pd
import numpy as np

def test_ml_system():
    print("🧪 TESTEANDO SISTEMA ML (VERSIÓN CORREGIDA)...")
    
    # 1. Verificar datos con conversión de tipos
    db = DatabaseManager()
    aapl_data = db.get_market_data('AAPL', limit=50)  # Más datos para entrenar
    
    if aapl_data is None:
        print("❌ No hay datos de AAPL")
        return
    
    print(f"✅ Datos AAPL: {len(aapl_data)} registros")
    print("📊 Tipos de datos:")
    print(aapl_data.dtypes)
    print("\n🔍 Primeras filas:")
    print(aapl_data.head(3))
    
    # 2. Verificar que los datos sean numéricos
    print(f"\n🔢 Verificación numérica:")
    print(f"Close dtype: {aapl_data['close'].dtype}")
    print(f"Close values sample: {aapl_data['close'].head(3).values}")
    
    # 3. Probar ML con manejo de errores mejorado
    print("\n🤖 ENTRENANDO MODELO ML...")
    recommender = TradingRecommender()
    
    try:
        # Entrenar con menos datos para prueba rápida
        result = recommender.train_for_symbol('AAPL', lookback_days=100)
        
        if result:
            print(f"✅ Modelo entrenado - Accuracy: {result['accuracy']:.2f}")
            
            # 4. Obtener recomendación
            print("\n🎯 OBTENIENDO RECOMENDACIÓN...")
            recommendation = recommender.get_current_recommendation('AAPL', lookback_days=50)
            print("📊 RECOMENDACIÓN:", recommendation)
        else:
            print("❌ No se pudo entrenar el modelo")
            
    except Exception as e:
        print(f"❌ Error en ML: {e}")
        import traceback
        traceback.print_exc()
        
        # Fallback: sistema simple
        print("\n🔄 USANDO SISTEMA SIMPLE...")
        simple_recommendation = get_simple_recommendation(aapl_data)
        print("📊 RECOMENDACIÓN SIMPLE:", simple_recommendation)

def get_simple_recommendation(data):
    """Sistema de recomendación simple sin ML"""
    if data is None or len(data) < 20:
        return {"signal": "NO_DATA", "confidence": 0}
    
    # Calcular RSI manualmente
    prices = data['close']
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    
    current_rsi = rsi.iloc[-1] if not rsi.empty else 50
    
    # Calcular tendencia simple
    sma_20 = prices.rolling(20).mean()
    current_price = prices.iloc[-1]
    sma_20_current = sma_20.iloc[-1] if not sma_20.empty else current_price
    
    if pd.isna(current_rsi):
        current_rsi = 50
    
    signal = "HOLD"
    confidence = 0.5
    reason = f"RSI {current_rsi:.1f}"
    
    if current_rsi < 30 and current_price < sma_20_current:
        signal = "BUY"
        confidence = 0.7
        reason = f"RSI {current_rsi:.1f} (sobreventa) + Precio bajo SMA20"
    elif current_rsi > 70 and current_price > sma_20_current:
        signal = "SELL" 
        confidence = 0.7
        reason = f"RSI {current_rsi:.1f} (sobrecompra) + Precio sobre SMA20"
    else:
        signal = "HOLD"
        confidence = 0.6
        reason = f"RSI {current_rsi:.1f} (neutral)"
    
    return {
        "symbol": "AAPL",
        "signal": signal,
        "confidence": confidence,
        "reason": reason,
        "current_price": float(current_price),
        "rsi": float(current_rsi),
        "method": "SIMPLE"
    }

if __name__ == "__main__":
    test_ml_system()