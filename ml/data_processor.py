# ml/data_processor.py
import pandas as pd
import numpy as np
from ta import add_all_ta_features
from ta.momentum import RSIIndicator
from ta.trend import MACD
from ta.volatility import BollingerBands

class DataProcessor:
    def __init__(self):
        self.feature_columns = []
    
    def calculate_technical_indicators(self, df):
        """Calcula indicadores técnicos para ML"""
        # RSI
        df['rsi'] = RSIIndicator(df['close']).rsi()
        
        # MACD
        macd = MACD(df['close'])
        df['macd'] = macd.macd()
        df['macd_signal'] = macd.macd_signal()
        df['macd_histogram'] = macd.macd_diff()
        
        # Bollinger Bands
        bb = BollingerBands(df['close'])
        df['bb_upper'] = bb.bollinger_hband()
        df['bb_lower'] = bb.bollinger_lband()
        df['bb_middle'] = bb.bollinger_mavg()
        df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / df['bb_middle']
        
        # Medias móviles
        df['sma_20'] = df['close'].rolling(20).mean()
        df['sma_50'] = df['close'].rolling(50).mean()
        df['ema_12'] = df['close'].ewm(span=12).mean()
        
        # Volatilidad
        df['volatility'] = df['close'].rolling(20).std()
        df['volume_sma'] = df['volume'].rolling(20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_sma']
        
        # Precio relativo
        df['price_vs_sma20'] = (df['close'] - df['sma_20']) / df['sma_20']
        df['price_vs_sma50'] = (df['close'] - df['sma_50']) / df['sma_50']
        
        return df
    
    def create_target_variable(self, df, future_periods=5):
        """Crea variable objetivo para clasificación"""
        # Precio futuro
        future_price = df['close'].shift(-future_periods)
        
        # Retorno futuro
        future_return = (future_price - df['close']) / df['close']
        
        # Clasificación: 1=Comprar, 0=Hold, -1=Vender
        df['target'] = 0  # Hold por defecto
        df.loc[future_return > 0.02, 'target'] = 1    # Comprar si +2%
        df.loc[future_return < -0.02, 'target'] = -1  # Vender si -2%
        
        return df
    
    def prepare_features(self, df):
        """Prepara features para el modelo ML"""
        feature_columns = [
            'rsi', 'macd', 'macd_signal', 'macd_histogram',
            'bb_width', 'sma_20', 'sma_50', 'ema_12',
            'volatility', 'volume_ratio', 'price_vs_sma20', 'price_vs_sma50'
        ]
        
        # Eliminar filas con NaN
        df_clean = df.dropna(subset=feature_columns + ['target'])
        
        return df_clean[feature_columns], df_clean['target']