"""Data lake na AWS: Parquet no S3, consultas SQL no Athena."""
import time

import boto3
import pandas as pd

from .config import CONSULTAS
from .transformacao import ler_sql

BANCO = "credito_bcb"


class Nuvem:
    def __init__(self, regiao=None, espera=1.0):
        sessao = boto3.Session()
        self.regiao = regiao or sessao.region_name or "us-east-1"
        self.s3 = sessao.client("s3", region_name=self.regiao)
        self.athena = sessao.client("athena", region_name=self.regiao)
        conta = sessao.client("sts", region_name=self.regiao).get_caller_identity()["Account"]
        self.bucket = f"credito-bcb-{conta}-{self.regiao}"
        self.espera = espera

    def criar_bucket(self):
        existentes = [b["Name"] for b in self.s3.list_buckets()["Buckets"]]
        if self.bucket not in existentes:
            extra = {}
            if self.regiao != "us-east-1":
                extra["CreateBucketConfiguration"] = {"LocationConstraint": self.regiao}
            self.s3.create_bucket(Bucket=self.bucket, **extra)
        self.s3.put_public_access_block(Bucket=self.bucket, PublicAccessBlockConfiguration={
            "BlockPublicAcls": True, "IgnorePublicAcls": True,
            "BlockPublicPolicy": True, "RestrictPublicBuckets": True})

    def enviar(self, pasta_dados):
        for arquivo in sorted((pasta_dados / "bruto").glob("*.json")):
            self.s3.upload_file(str(arquivo), self.bucket, f"bruto/{arquivo.name}")
        self.s3.upload_file(str(pasta_dados / "tratado" / "fato_indicadores.parquet"),
                            self.bucket, "tratado/fato_indicadores/fato_indicadores.parquet")

    def consultar(self, sql, banco=BANCO):
        """Executa no Athena, espera terminar e devolve o id da execução."""
        pedido = {"QueryString": sql,
                  "ResultConfiguration": {"OutputLocation": f"s3://{self.bucket}/athena/"}}
        if banco:
            pedido["QueryExecutionContext"] = {"Database": banco}
        execucao = self.athena.start_query_execution(**pedido)["QueryExecutionId"]
        while True:
            status = self.athena.get_query_execution(
                QueryExecutionId=execucao)["QueryExecution"]["Status"]
            if status["State"] == "SUCCEEDED":
                return execucao
            if status["State"] in ("FAILED", "CANCELLED"):
                raise RuntimeError(f"Athena: {status.get('StateChangeReason', status['State'])}")
            time.sleep(self.espera)

    def resultado(self, execucao):
        linhas = self.athena.get_query_results(QueryExecutionId=execucao)["ResultSet"]["Rows"]
        valores = [[c.get("VarCharValue") for c in linha["Data"]] for linha in linhas]
        return pd.DataFrame(valores[1:], columns=valores[0]).apply(pd.to_numeric)

    def criar_tabelas(self):
        self.consultar(f"CREATE DATABASE IF NOT EXISTS {BANCO}", banco=None)
        self.consultar(f"""
            CREATE EXTERNAL TABLE IF NOT EXISTS fato_indicadores (
                mes date, indicador string, valor double)
            STORED AS PARQUET
            LOCATION 's3://{self.bucket}/tratado/fato_indicadores/'""")
        self.consultar("CREATE OR REPLACE VIEW painel_mensal AS " + ler_sql("painel_mensal"))

    def limpar(self):
        """Apaga só o que este projeto criou."""
        self.consultar(f"DROP DATABASE IF EXISTS {BANCO} CASCADE", banco=None)
        for pagina in self.s3.get_paginator("list_objects_v2").paginate(Bucket=self.bucket):
            for objeto in pagina.get("Contents", []):
                self.s3.delete_object(Bucket=self.bucket, Key=objeto["Key"])
        self.s3.delete_bucket(Bucket=self.bucket)


def comparar(nome, local, nuvem):
    """O Athena precisa devolver os mesmos números do DuckDB."""
    iguais = local.shape == nuvem.shape and list(local.columns) == list(nuvem.columns)
    if iguais:
        # tolerância de arredondamento na última casa decimal
        iguais = bool(((local.astype(float) - nuvem.astype(float)).abs() <= 0.0101).all().all())
    if not iguais:
        raise ValueError(f"{nome}: resultado do Athena difere do local")


def executar(pasta_dados, pasta_resultados, locais):
    nuvem = Nuvem()
    print(f"  região {nuvem.regiao}")
    nuvem.criar_bucket()
    nuvem.enviar(pasta_dados)
    nuvem.criar_tabelas()
    for nome in CONSULTAS:
        tabela = nuvem.resultado(nuvem.consultar(ler_sql(nome)))
        comparar(nome, locais[nome], tabela)
        tabela.to_csv(pasta_resultados / f"athena_{nome}.csv", index=False)
        print(f"  {nome}: Athena confere com o resultado local")
