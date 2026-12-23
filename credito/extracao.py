"""E do ETL: baixa as séries da API pública do Banco Central."""
import json
import time
from datetime import date

import pandas as pd
import requests

from .config import DATA_INICIAL, SERIES

URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"


def baixar_serie(codigo, tentativas=4):
    parametros = {
        "formato": "json",
        "dataInicial": DATA_INICIAL,
        "dataFinal": date.today().strftime("%d/%m/%Y"),
    }
    for tentativa in range(1, tentativas + 1):
        try:
            resposta = requests.get(URL.format(codigo=codigo), params=parametros, timeout=30)
            resposta.raise_for_status()
            return resposta.json()
        except (requests.RequestException, ValueError) as erro:
            if tentativa == tentativas:
                raise RuntimeError(f"Não consegui baixar a série {codigo}: {erro}") from erro
            time.sleep(2 ** tentativa)


def extrair(pasta_bruta):
    """Salva o JSON original (camada bruta) e devolve uma tabela longa."""
    pasta_bruta.mkdir(parents=True, exist_ok=True)
    partes = []
    for nome, info in SERIES.items():
        registros = baixar_serie(info["codigo"])
        (pasta_bruta / f"{nome}.json").write_text(json.dumps(registros), encoding="utf-8")
        partes.append(padronizar(nome, registros))
        print(f"  {nome}: {len(registros)} meses")
    return pd.concat(partes, ignore_index=True)


def padronizar(nome, registros):
    """Converte textos da API ('01/03/2024', '3.51') em data e número."""
    tabela = pd.DataFrame(registros)
    return pd.DataFrame({
        "mes": pd.to_datetime(tabela["data"], format="%d/%m/%Y"),
        "indicador": nome,
        "valor": pd.to_numeric(tabela["valor"], errors="coerce"),
    })
