"""T e L do ETL: transforma com SQL (DuckDB) e grava em Parquet e CSV."""
import duckdb

from .config import CONSULTAS, SQL


def ler_sql(nome):
    return (SQL / f"{nome}.sql").read_text(encoding="utf-8").strip().rstrip(";")


def transformar(fato, pasta):
    """Devolve (painel mensal, resultados das consultas)."""
    pasta.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.register("entrada", fato)
    con.execute("""
        CREATE TABLE fato_indicadores AS
        SELECT CAST(mes AS DATE) AS mes, indicador, CAST(valor AS DOUBLE) AS valor
        FROM entrada ORDER BY indicador, mes
    """)
    parquet = str(pasta / "fato_indicadores.parquet").replace("'", "''")
    con.execute(f"COPY fato_indicadores TO '{parquet}' (FORMAT parquet)")

    con.execute("CREATE VIEW painel_mensal AS " + ler_sql("painel_mensal"))
    painel = con.execute("SELECT * FROM painel_mensal ORDER BY mes").df()
    painel.to_csv(pasta / "painel_mensal.csv", index=False)  # pronto para o Power BI
    return painel, {nome: con.execute(ler_sql(nome)).df() for nome in CONSULTAS}
