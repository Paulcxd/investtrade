# ml/recommender.py

# market_data → DataProcessor → Indicadores Técnicos → Modelo ML
#      ↓
# RSI, MACD, Bollinger Bands → Random Forest → Señal (BUY/SELL/HOLD)

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
import joblib
import os
from data_sources.database_manager import DatabaseManager
from ml.data_processor import DataProcessor
import logging

logger = logging.getLogger(__name__)

class TradingRecommender:
    def __init__(self):
        self.model = None
        self.is_trained = False
        self.model_path = 'ml/models/trading_model.pkl'
        self.db_manager = DatabaseManager()
        self.processor = DataProcessor()
    
    def train_for_symbol(self, symbol, lookback_days=1000):
        """Entrena modelo para un símbolo específico"""
        try:
            # Obtener datos de mercado
            market_data = self.db_manager.get_market_data(symbol, limit=lookback_days)
            
            if market_data is None or len(market_data) < 100:
                logger.error(f"❌ No hay suficientes datos para {symbol}")
                return False
            
            # Procesar datos y crear features
            df_with_indicators = self.processor.calculate_technical_indicators(market_data)
            df_with_target = self.processor.create_target_variable(df_with_indicators)
            X, y = self.processor.prepare_features(df_with_target)
            
            if len(X) < 50:
                logger.error(f"❌ Datos insuficientes después de procesar para {symbol}")
                return False
            
            # Dividir datos (sin shuffle para time series)
            split_idx = int(0.8 * len(X))
            X_train, X_test = X[:split_idx], X[split_idx:]
            y_train, y_test = y[:split_idx], y[split_idx:]
            
            # Entrenar modelo
            self.model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                min_samples_split=10,
                n_jobs=-1
            )
            
            self.model.fit(X_train, y_train)
            
            # Evaluar
            y_pred = self.model.predict(X_test)
            accuracy = accuracy_score(y_test, y_pred)
            
            logger.info(f"✅ Modelo entrenado para {symbol}")
            logger.info(f"   📈 Accuracy: {accuracy:.2f}")
            logger.info(f"   📊 Datos de entrenamiento: {len(X_train)}")
            logger.info(f"   📊 Datos de prueba: {len(X_test)}")
            
            self.is_trained = True
            self.save_model()
            
            return {
                'accuracy': accuracy,
                'training_size': len(X_train),
                'testing_size': len(X_test),
                'symbol': symbol
            }
            
        except Exception as e:
            logger.error(f"❌ Error entrenando modelo para {symbol}: {e}")
            return False
    
    def get_current_recommendation(self, symbol, lookback_days=100):
        """Obtiene recomendación actual para un símbolo"""
        if not self.is_trained or self.model is None:
            # Entrenar automáticamente si no está entrenado
            result = self.train_for_symbol(symbol)
            if not result:
                return {"error": "No se pudo entrenar el modelo"}
        
        try:
            # Obtener datos recientes
            recent_data = self.db_manager.get_market_data(symbol, limit=lookback_days)
            
            if recent_data is None or len(recent_data) < 50:
                return {"error": "Datos insuficientes"}
            
            # Procesar datos PERO SIN CREAR TARGET (solo features)
            df_with_indicators = self.processor.calculate_technical_indicators(recent_data)
            
            # Usar solo el último dato para predicción
            latest_data = df_with_indicators.tail(1)
            
            # Preparar features SIN target
            feature_columns = [
                'rsi', 'macd', 'macd_signal', 'macd_histogram',
                'bb_width', 'sma_20', 'sma_50', 'ema_12',
                'volatility', 'volume_ratio', 'price_vs_sma20', 'price_vs_sma50'
            ]
            
            # Filtrar columnas disponibles
            available_features = [col for col in feature_columns if col in latest_data.columns]
            X = latest_data[available_features].dropna()
            
            if len(X) == 0:
                return {"signal": "HOLD", "confidence": 0, "reason": "Datos insuficientes"}
            
            # Predecir
            prediction = self.model.predict(X)[0]
            probabilities = self.model.predict_proba(X)[0]
            confidence = np.max(probabilities)
            
            # Mapear a señal de trading
            signal_map = {-1: "SELL", 0: "HOLD", 1: "BUY"}
            signal = signal_map[prediction]
            
            # Generar explicación
            reason = self._generate_explanation(prediction, confidence, latest_data)
            
            return {
                "symbol": symbol,
                "signal": signal,
                "confidence": float(confidence),
                "reason": reason,
                "timestamp": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
                "current_price": float(latest_data['close'].iloc[-1]),
                "method": "ML"
            }
            
        except Exception as e:
            logger.error(f"Error generating recommendation for {symbol}: {e}")
            return {"error": str(e)}
    
    def _generate_explanation(self, prediction, confidence, data):
        """Genera explicación de la recomendación"""
        reasons = []
        
        rsi = data['rsi'].iloc[-1]
        macd_hist = data['macd_histogram'].iloc[-1]
        price_vs_sma20 = data['price_vs_sma20'].iloc[-1]
        
        if prediction == 1:  # BUY
            if rsi < 35:
                reasons.append(f"RSI en {rsi:.1f} (sobreventa)")
            if macd_hist > 0:
                reasons.append("MACD alcista")
            if price_vs_sma20 < -0.02:
                reasons.append("Precio bajo SMA20")
                
        elif prediction == -1:  # SELL
            if rsi > 65:
                reasons.append(f"RSI en {rsi:.1f} (sobrecompra)")
            if macd_hist < 0:
                reasons.append("MACD bajista")
            if price_vs_sma20 > 0.02:
                reasons.append("Precio sobre SMA20")
        
        if not reasons:
            reasons.append("Señales mixtas en indicadores")
            
        reasons.append(f"Confianza: {confidence:.1%}")
        
        return ". ".join(reasons)
    
    def save_model(self):
        """Guarda el modelo entrenado"""
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        joblib.dump({
            'model': self.model,
            'is_trained': self.is_trained
        }, self.model_path)
        logger.info(f"💾 Modelo guardado en {self.model_path}")
    
    def load_model(self):
        """Carga modelo pre-entrenado"""
        if os.path.exists(self.model_path):
            saved_data = joblib.load(self.model_path)
            self.model = saved_data['model']
            self.is_trained = saved_data['is_trained']
            logger.info("📂 Modelo cargado exitosamente")
        else:
            logger.info("⚠️ No se encontró modelo pre-entrenado")