import psycopg2
from psycopg2.extras import RealDictCursor

def get_connection():
    return psycopg2.connect(
        dbname="amazon_hiring_db",
        user="postgres",
        password="YOUR_PASSWORD",
        host="localhost",
        port="5432"
    )
