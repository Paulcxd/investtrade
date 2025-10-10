import os
from dotenv import load_dotenv
from psycopg2 import pool

load_dotenv()

def get_db_pool():
    try:
        return pool.SimpleConnectionPool(
            1, 20,
            dbname="investtrade",
            user="paulcxx",
            password=os.getenv('DB_PASSWORD'),
            host="localhost",
            port="5432"
        )
    except Exception as e:
        print(f"Error al conectar a la base de datos: {e}")
        raise

db_pool = get_db_pool()