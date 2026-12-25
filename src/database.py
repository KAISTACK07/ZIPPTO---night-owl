import sqlite3
from pathlib import Path
import pandas as pd


def write_database(tables, path):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(path) as connection:
        for name, frame in tables.items():
            frame.to_sql(name,connection,if_exists="replace",index=False)


def query(path, sql):
    with sqlite3.connect(path) as connection:
        return pd.read_sql_query(sql,connection)
