"""LOAD: write tables into DuckDB and build SQL marts."""
import duckdb
from config import DB, ROOT


def load(quakes, sensors_feat):
    con = duckdb.connect(str(DB))
    con.register("q", quakes)
    con.register("s", sensors_feat)
    con.execute("CREATE OR REPLACE TABLE silver_quakes AS SELECT * FROM q")
    con.execute("CREATE OR REPLACE TABLE gold_sensor_features AS SELECT * FROM s")
    con.execute((ROOT / "sql" / "marts.sql").read_text())
    return con
