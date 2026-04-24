"""
Display SQLite database tables in clean tabular format using pandas.
"""

import sqlite3
import pandas as pd
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'turf_booking.db')

def view_database():
    """Connect to database and display all tables as DataFrames."""
    conn = sqlite3.connect(DB_PATH)
    
    # Get all table names
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    
    print("\n" + "="*120)
    print("TURF BOOKING DATABASE - TABULAR FORMAT")
    print("="*120 + "\n")
    
    for table_name in tables:
        table = table_name[0]
        
        # Read table into pandas DataFrame
        df = pd.read_sql_query(f"SELECT * FROM {table}", conn)
        
        print(f"\n📊 TABLE: {table.upper()}")
        print("-"*120)
        
        if len(df) > 0:
            print(df.to_string(index=False))
            print(f"\nTotal records: {len(df)}")
        else:
            print(f"No data in {table} table.")
        print()
    
    conn.close()
    print("="*120)

if __name__ == '__main__':
    view_database()
