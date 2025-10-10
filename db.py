from psycopg2 import pool
from dotenv import load_dotenv
import os

load_dotenv()

db_pool = pool.SimpleConnectionPool(
    1, 20,
    dbname="investtrade",
    user="paulcxx",
    password=os.getenv('DATABASE_URL').split(':')[2].split('@')[0],
    host="localhost",
    port="5432"
)