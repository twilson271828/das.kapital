import psycopg2
from psycopg2 import OperationalError
from pathlib import Path
import glob
import os
import csv
import pandas as pd
import io



def connect_to_daskapital(db_name="daskapital", db_user="postgres", db_pass="271828", db_host="localhost", db_port="5432"):
    """
    Establishes a connection to the daskapital PostgreSQL database.
    """
    try:
        connection = psycopg2.connect(
            dbname=db_name,
            user=db_user,
            password=db_pass,
            host=db_host,
            port=db_port
        )
        print(f"Successfully connected to the '{db_name}' database on {db_host}:{db_port}!")
        return connection
    except OperationalError as e:
        print(f"An error occurred while connecting to the database:\n{e}")
        return None

def get_header(csv_file_path):
    with open(csv_file_path, mode="r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
    return header   # Read the first row as header

    try:
        connection = psycopg2.connect(
            dbname=db_name,
            user=db_user,
            password=db_pass,
            host=db_host,
            port=db_port
        )
        print(f"Successfully connected to the '{db_name}' database on {db_host}:{db_port}!")
        return connection
    except OperationalError as e:
        print(f"An error occurred while connecting to the database:\n{e}")
        return None

def ingest_csv2db(conn,csv_path,table_name,header):
    """
     Ingests a CSV file into the VX table using PostgreSQL's highly efficient COPY command.
     """
    if not os.path.exists(csv_path):
         print(f"Error: The file {csv_path} does not exist.")
         return
    df = pd.read_csv(csv_path)
 
     # 2. Convert the ISO8601 strings into Unix epoch nanoseconds (BigInt)
    
    df['ts_event'] = pd.to_datetime(df['ts_event'],format='mixed').astype('int64')
 
     # 3. Write transformed data to an in-memory buffer
    buffer = io.StringIO()
    df.to_csv(buffer, index=False, header=False)
    buffer.seek(0)
    cursor = conn.cursor()
    try:
     # Explicitly map the columns to bypass the auto-incrementing 'id' primary key[cite: 1, 4]
        columns = get_header(csv_path)
         
         # COPY is significantly faster than row-by-row inserts for high-frequency data[cite: 4]
        sql = f"COPY public.{table_name} ({', '.join(columns)}) FROM STDIN WITH CSV"
        cursor.copy_expert(sql, buffer)
        conn.commit()
        print(f"Successfully ingested {len(df)} rows.")
         
    except Exception as e:
        conn.rollback()
        print(f"Transaction failed: {e}")

def ingest_csv_to_vx(conn, csv_file_path, header):
    """
    Ingests a CSV file into the MES table using PostgreSQL's highly efficient COPY command.
    """
    if not os.path.exists(csv_file_path):
        print(f"Error: The file {csv_file_path} does not exist.")
        return

    # The COPY command tells Postgres to read from standard input and expects a CSV with a header row.
    # We specify the table name 'MES' here.
    #copy_sql = """
    #    COPY MES(ts_recv, ts_event, rtype, publisher_id, instrument_id, action, side, depth, price, size, flags, ts_in_delta, sequence, symbol)
    #    FROM STDIN WITH CSV HEADER
    #"""
    copy_sql = """
        COPY DX(ts_event,rtype,publisher_id,instrument_id,action,side,depth,price,size,flags,ts_in_delta,sequence,symbol)FROM STDIN WITH CSV HEADER
    """
    
    try:
        # Create a cursor object
        cursor = conn.cursor()
        
        print(f"Starting ingestion of '{csv_file_path}' into the VX table...")
        
        # Open the CSV file and execute the COPY command
        with open(csv_file_path, 'r', encoding='utf-8') as f:
            cursor.copy_expert(sql=copy_sql, file=f)
            
        # Commit the transaction to save changes to the database
        conn.commit()
        
        # Print how many rows were inserted
        print(f"Success! {cursor.rowcount} rows were inserted into the MES table.")
        
    except psycopg2.Error as e:
        print(f"Database error during ingestion:\n{e}")
        conn.rollback() # Rollback the transaction on error
    except Exception as e:
        print(f"An unexpected error occurred:\n{e}")
        conn.rollback()
    finally:
        if cursor:
            cursor.close()

if __name__ == "__main__":

    #header=['ts_event', 'rtype', 'publisher_id', 
    # 'instrument_id', 'action', 'side', 'depth', 
    # 'price', 'size', 'flags', 'ts_in_delta', 
    # 'sequence', 'symbol']
    # 1. Connect to the database

    table_name = "dx"  # Specify the target table name
    conn = connect_to_daskapital()
    
    if conn:
        # 2. Specify the path to your CSV file
        # Replace this with the actual path to your 'glbx-mdp3-20260126.trades.MESH6.csv' or 'small_mes.csv'
       
        files=glob.glob("*.csv")
        header = get_header(files[0])  # Assum ing all CSV files have the same header
        print(f"Header for ingestion: {header}")
        table_name = "dx"  # Specify the target table name

       

        for f in files:
        #    ingest_csv_to_vx(conn, f)       
        # 3. Run the ingestion function

            ingest_csv2db(conn,f,table_name,header)
        
        
        # 4. Safely close the connection
        conn.close()
        print("Connection safely closed.")
