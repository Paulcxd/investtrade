# scripts/test_ml.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ml.recommender import TradingRecommender
from data_sources.database_manager import DatabaseManager

def test_ml_system():
    print("🧪 TESTEANDO SISTEMA ML...")
    
    # 1. Verificar datos
    db = DatabaseManager()
    aapl_data = db.get_market_data('AAPL', limit=10)
    print(f"✅ Datos AAPL: {len(aapl_data) if aapl_data is not None else 0} registros")
    
    if aapl_data is not None:
        print(aapl_data.tail(3))
    
    # 2. Probar ML
    print("\n🤖 ENTRENANDO MODELO ML...")
    recommender = TradingRecommender()
    
    try:
        # Entrenar con menos datos para prueba rápida
        result = recommender.train_for_symbol('AAPL', lookback_days=200)
        
        if result:
            print(f"✅ Modelo entrenado - Accuracy: {result['accuracy']:.2f}")
            
            # 3. Obtener recomendación
            print("\n🎯 OBTENIENDO RECOMENDACIÓN...")
            recommendation = recommender.get_current_recommendation('AAPL')
            print("📊 RECOMENDACIÓN:", recommendation)
        else:
            print("❌ No se pudo entrenar el modelo")
            
    except Exception as e:
        print(f"❌ Error en ML: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_ml_system()