"""Testes de qualidade: o pipeline para se os dados não forem confiáveis."""
import pandas as pd

from .config import SERIES


def validar(fato):
    """Devolve a lista de não conformidades encontradas (vazia = aprovado)."""
    problemas = []
    for nome, info in SERIES.items():
        serie = fato[fato["indicador"] == nome].sort_values("mes")
        if serie.empty:
            problemas.append(f"{nome}: sem dados")
            continue
        if serie["valor"].isna().any():
            problemas.append(f"{nome}: há valores vazios")
        if serie["mes"].duplicated().any():
            problemas.append(f"{nome}: há meses duplicados")
        esperados = pd.date_range(serie["mes"].min(), serie["mes"].max(), freq="MS")
        faltando = esperados.difference(serie["mes"])
        if len(faltando):
            problemas.append(f"{nome}: faltam {len(faltando)} meses")
        minimo, maximo = info["faixa"]
        if not serie["valor"].dropna().between(minimo, maximo).all():
            problemas.append(f"{nome}: há valores fora da faixa {minimo} a {maximo}")
    return problemas


def exigir_qualidade(fato):
    problemas = validar(fato)
    if problemas:
        raise ValueError("Dados reprovados:\n- " + "\n- ".join(problemas))
