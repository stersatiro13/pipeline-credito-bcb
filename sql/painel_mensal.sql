-- Uma linha por mês, com variações em 12 meses e a Selic defasada.
-- O mesmo SQL roda no DuckDB (local) e no Amazon Athena.
WITH largo AS (
    SELECT
        mes,
        MAX(CASE WHEN indicador = 'inadimplencia_pf' THEN valor END) AS inadimplencia_pf,
        MAX(CASE WHEN indicador = 'selic' THEN valor END) AS selic,
        MAX(CASE WHEN indicador = 'ipca_mensal' THEN valor END) AS ipca_mensal
    FROM fato_indicadores
    GROUP BY mes
),
variacoes AS (
    SELECT
        mes,
        inadimplencia_pf,
        selic,
        -- inflação composta: multiplica (1 + taxa) dos últimos 12 meses
        (EXP(SUM(LN(1 + ipca_mensal / 100)) OVER (
            ORDER BY mes ROWS BETWEEN 11 PRECEDING AND CURRENT ROW)) - 1) * 100 AS ipca_12m,
        inadimplencia_pf - LAG(inadimplencia_pf, 12) OVER (ORDER BY mes) AS inad_var12,
        selic - LAG(selic, 12) OVER (ORDER BY mes) AS selic_var12_lag0
    FROM largo
),
defasado AS (
    SELECT
        *,
        LAG(selic_var12_lag0, 3) OVER (ORDER BY mes) AS selic_var12_lag3,
        LAG(selic_var12_lag0, 6) OVER (ORDER BY mes) AS selic_var12_lag6,
        LAG(selic_var12_lag0, 9) OVER (ORDER BY mes) AS selic_var12_lag9,
        LAG(selic_var12_lag0, 12) OVER (ORDER BY mes) AS selic_var12_lag12
    FROM variacoes
)
SELECT *
FROM defasado
WHERE inadimplencia_pf IS NOT NULL
