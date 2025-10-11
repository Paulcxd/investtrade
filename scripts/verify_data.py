# scripts/verify_data.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import db_pool

def verify_market_data():
    """Verifica que los datos se hayan guardado correctamente"""
    conn = db_pool.getconn()
    try:
        with conn.cursor() as cur:
            # Conteo total
            cur.execute("SELECT COUNT(*) as total FROM market_data")
            total = cur.fetchone()[0]
            print(f"📊 TOTAL REGISTROS: {total}")
            
            # Por símbolo
            cur.execute("""
                SELECT symbol, COUNT(*) as records, 
                       MIN(date) as first_date, MAX(date) as last_date
                FROM market_data 
                GROUP BY symbol 
                ORDER BY records DESC
            """)
            results = cur.fetchall()
            
            print("\n📈 DATOS POR SÍMBOLO:")
            print("=" * 60)
            for symbol, count, first_date, last_date in results:
                print(f"{symbol:12} | {count:4} registros | {first_date} a {last_date}")
                
            # Últimos registros de AAPL como ejemplo
            print(f"\n🔍 ÚLTIMOS 3 REGISTROS DE AAPL:")
            cur.execute("""
                SELECT date, open, high, low, close, volume 
                FROM market_data 
                WHERE symbol = 'AAPL' 
                ORDER BY date DESC 
                LIMIT 3
            """)
            aapl_data = cur.fetchall()
            for date, open_price, high, low, close, volume in aapl_data:
                print(f"  {date}: {open_price:.2f} -> {close:.2f} (Vol: {volume:,})")
                
    except Exception as e:
        print(f"❌ Error verificando datos: {e}")
    finally:
        db_pool.putconn(conn)

if __name__ == "__main__":
    verify_market_data()