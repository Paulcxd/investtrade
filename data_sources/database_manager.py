# data_sources/database_manager.py
import pandas as pd
from datetime import datetime, timedelta
from config import db_pool
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self):
        self.available_symbols = [
            # Acciones
            'AAPL', 'TSLA', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META',
            # ETFs
            'SPY', 'QQQ', 'IWM', 'DIA',
            # Forex
            'EURUSD=X',# 'GBPUSD=X', 'USDJPY=X', 'AUDUSD=X',
            # Crypto
            'BTC-USD'#, 'ETH-USD', 'ADA-USD', 'DOT-USD',
            # Índices
            #'^GSPC', '^DJI', '^IXIC'
        ]
    
    def get_market_data(self, symbol, start_date=None, end_date=None, limit=1000):
        """Obtiene datos de mercado desde la base de datos y convierte tipos"""
        conn = db_pool.getconn()
        try:
            with conn.cursor() as cur:
                query = """
                    SELECT symbol, date, open, high, low, close, volume
                    FROM market_data 
                    WHERE symbol = %s
                """
                params = [symbol]
                
                if start_date:
                    query += " AND date >= %s"
                    params.append(start_date)
                
                if end_date:
                    query += " AND date <= %s"
                    params.append(end_date)
                
                query += " ORDER BY date DESC LIMIT %s"
                params.append(limit)
                
                cur.execute(query, params)
                data = cur.fetchall()
                
                if not data:
                    return None
                
                # Convertir a DataFrame y asegurar tipos float
                df = pd.DataFrame(data, columns=['symbol', 'date', 'open', 'high', 'low', 'close', 'volume'])
                df.set_index('date', inplace=True)
                
                # CONVERTIR a float explícitamente
                numeric_columns = ['open', 'high', 'low', 'close', 'volume']
                for col in numeric_columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                
                return df
                
        except Exception as e:
            logger.error(f"Error getting market data for {symbol}: {e}")
            return None
        finally:
            db_pool.putconn(conn)
    
    def save_market_data(self, df):
        """Guarda datos de mercado en la base de datos"""
        if df.empty:
            return False
            
        conn = db_pool.getconn()
        try:
            with conn.cursor() as cur:
                inserted_count = 0
                
                for index, row in df.iterrows():
                    try:
                        cur.execute("""
                            INSERT INTO market_data (symbol, date, open, high, low, close, volume)
                            VALUES (%s, %s, %s, %s, %s, %s, %s)
                            ON CONFLICT (symbol, date) DO UPDATE SET
                                open = EXCLUDED.open,
                                high = EXCLUDED.high,
                                low = EXCLUDED.low,
                                close = EXCLUDED.close,
                                volume = EXCLUDED.volume
                        """, (
                            row['symbol'],
                            index.date() if hasattr(index, 'date') else index,
                            float(row['Open']),
                            float(row['High']),
                            float(row['Low']),
                            float(row['Close']),
                            int(row['Volume']) if pd.notna(row['Volume']) else 0
                        ))
                        inserted_count += 1
                    except Exception as e:
                        logger.warning(f"Error inserting row {index}: {e}")
                        continue
                
                conn.commit()
                logger.info(f"✅ Datos guardados: {inserted_count} registros para {df['symbol'].iloc[0]}")
                return True
                
        except Exception as e:
            logger.error(f"Error saving market data: {e}")
            conn.rollback()
            return False
        finally:
            db_pool.putconn(conn)
    
    def get_available_symbols(self):
        """Obtiene símbolos disponibles en la base de datos"""
        conn = db_pool.getconn()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT DISTINCT symbol FROM market_data ORDER BY symbol")
                symbols = [row[0] for row in cur.fetchall()]
                return symbols if symbols else self.available_symbols
        except Exception as e:
            logger.error(f"Error getting available symbols: {e}")
            return self.available_symbols
        finally:
            db_pool.putconn(conn)
    
    def get_last_update_date(self, symbol):
        """Obtiene la fecha del último dato para un símbolo"""
        conn = db_pool.getconn()
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT MAX(date) FROM market_data WHERE symbol = %s
                """, (symbol,))
                result = cur.fetchone()
                return result[0] if result[0] else None
        except Exception as e:
            logger.error(f"Error getting last update date for {symbol}: {e}")
            return None
        finally:
            db_pool.putconn(conn)
    
    