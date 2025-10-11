# data_sources/external_data.py
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import time
from data_sources.database_manager import DatabaseManager
import logging
from config import db_pool 

logger = logging.getLogger(__name__)

class MarketDataFetcher:
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.download_delay = 1  # Segundos entre descargas
    
    def fetch_symbol_data(self, symbol, period="2y", update_existing=True):
        """Descarga datos para un símbolo específico"""
        try:
            logger.info(f"📥 Descargando datos para {symbol}...")
            
            # Verificar si necesitamos actualizar
            if update_existing:
                last_date = self.db_manager.get_last_update_date(symbol)
                if last_date:
                    # Si tenemos datos recientes (menos de 2 días), usar periodo más corto
                    if last_date >= datetime.now().date() - timedelta(days=2):
                        period = "1mo"
                    elif last_date >= datetime.now().date() - timedelta(days=30):
                        period = "3mo"
            
            # Descargar datos
            ticker = yf.Ticker(symbol)
            data = ticker.history(period=period)
            
            if data.empty:
                logger.warning(f"⚠️ No se encontraron datos para {symbol}")
                return None
            
            # Preparar datos
            data.reset_index(inplace=True)
            data['symbol'] = symbol
            
            # Filtrar solo las columnas necesarias
            data = data[['Date', 'Open', 'High', 'Low', 'Close', 'Volume', 'symbol']]
            data.set_index('Date', inplace=True)
            
            # Guardar en base de datos
            success = self.db_manager.save_market_data(data)
            
            if success:
                logger.info(f"✅ {symbol}: {len(data)} registros descargados")
            else:
                logger.error(f"❌ Error guardando datos para {symbol}")
            
            return data if success else None
            
        except Exception as e:
            logger.error(f"❌ Error descargando {symbol}: {e}")
            return None
    
    def update_all_market_data(self, symbols=None):
        """Actualiza datos para todos los símbolos"""
        if symbols is None:
            symbols = self.db_manager.available_symbols
        
        successful_downloads = []
        failed_downloads = []
        
        logger.info(f"🔄 Iniciando descarga de datos para {len(symbols)} símbolos...")
        
        for symbol in symbols:
            try:
                data = self.fetch_symbol_data(symbol)
                if data is not None:
                    successful_downloads.append(symbol)
                else:
                    failed_downloads.append(symbol)
                
                # Delay para no sobrecargar Yahoo Finance
                time.sleep(self.download_delay)
                
            except Exception as e:
                logger.error(f"❌ Error procesando {symbol}: {e}")
                failed_downloads.append(symbol)
        
        # Reporte final
        logger.info("=" * 50)
        logger.info("📊 RESUMEN DE DESCARGA")
        logger.info("=" * 50)
        logger.info(f"✅ Exitosa: {len(successful_downloads)} símbolos")
        logger.info(f"❌ Fallida: {len(failed_downloads)} símbolos")
        
        if successful_downloads:
            logger.info(f"Símbolos exitosos: {', '.join(successful_downloads)}")
        if failed_downloads:
            logger.info(f"Símbolos fallidos: {', '.join(failed_downloads)}")
        
        return {
            'successful': successful_downloads,
            'failed': failed_downloads,
            'total_downloaded': len(successful_downloads)
        }
    
    def get_data_summary(self):
        """Obtiene resumen de datos disponibles"""
        conn = db_pool.getconn()
        try:
            with conn.cursor() as cur:
                # Conteo por símbolo
                cur.execute("""
                    SELECT symbol, COUNT(*) as record_count, 
                           MIN(date) as first_date, MAX(date) as last_date
                    FROM market_data 
                    GROUP BY symbol 
                    ORDER BY record_count DESC
                """)
                summary = cur.fetchall()
                
                return summary
        except Exception as e:
            logger.error(f"Error getting data summary: {e}")
            return []
        finally:
            db_pool.putconn(conn)