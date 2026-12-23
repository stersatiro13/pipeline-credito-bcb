-- A variação da inadimplência acompanha a variação da Selic de quantos meses atrás?
SELECT
    COUNT(inad_var12) AS meses,
    ROUND(CORR(inad_var12, selic_var12_lag0), 3) AS corr_0m,
    ROUND(CORR(inad_var12, selic_var12_lag3), 3) AS corr_3m,
    ROUND(CORR(inad_var12, selic_var12_lag6), 3) AS corr_6m,
    ROUND(CORR(inad_var12, selic_var12_lag9), 3) AS corr_9m,
    ROUND(CORR(inad_var12, selic_var12_lag12), 3) AS corr_12m
FROM painel_mensal
