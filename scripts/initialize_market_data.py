# scripts/initialize_market_data.py
from data_sources.external_data import MarketDataFetcher
from data_sources.database_manager import DatabaseManager
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def initialize_system():
    """Script para inicializar el sistema de datos de mercado"""
    print("🚀 INICIALIZANDO SISTEMA DE DATOS DE MERCADO")
    print("=" * 50)
    
    # Verificar conexión a base de datos
    db_manager = DatabaseManager()
    symbols = db_manager.get_available_symbols()
    print(f"📊 Símbolos configurados: {', '.join(symbols)}")
    
    # Descargar datos iniciales
    fetcher = MarketDataFetcher()
    result = fetcher.update_all_market_data()
    
    # Mostrar resumen
    summary = fetcher.get_data_summary()
    print("\n📈 RESUMEN DE DATOS DESCARGADOS:")
    print("=" * 30)
    for symbol, count, first_date, last_date in summary:
        print(f"{symbol:10} | {count:4} registros | {first_date} a {last_date}")
    
    print(f"\n✅ Inicialización completada: {result['total_downloaded']} símbolos procesados")

if __name__ == "__main__":
    initialize_system()