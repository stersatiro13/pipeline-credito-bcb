"""Parâmetros do projeto em um só lugar."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SQL = RAIZ / "sql"

# Séries mensais do SGS (Banco Central): código, nome e faixa plausível (em %)
SERIES = {
    "inadimplencia_pf": {"codigo": 21084, "descricao": "Inadimplência da carteira de crédito - PF (%)", "faixa": (0, 30)},
    "selic": {"codigo": 4189, "descricao": "Selic acumulada no mês, anualizada (% a.a.)", "faixa": (0, 50)},
    "ipca_mensal": {"codigo": 433, "descricao": "IPCA, variação mensal (%)", "faixa": (-5, 10)},
}

# Começa em 2009 para haver histórico suficiente para as defasagens
DATA_INICIAL = "01/01/2009"
DEFASAGENS = [0, 3, 6, 9, 12]
CONSULTAS = ["01_media_anual", "02_correlacao_defasada"]
