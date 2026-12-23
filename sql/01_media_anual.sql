-- Médias por ano: visão geral para um dashboard
SELECT
    YEAR(mes) AS ano,
    COUNT(*) AS meses,
    ROUND(AVG(inadimplencia_pf), 2) AS inadimplencia_media,
    ROUND(AVG(selic), 2) AS selic_media,
    ROUND(AVG(ipca_12m), 2) AS ipca_12m_medio
FROM painel_mensal
GROUP BY YEAR(mes)
ORDER BY ano
