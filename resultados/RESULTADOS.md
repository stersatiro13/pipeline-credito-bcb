# Resultados

Gerado por `pipeline.py`. Dados de 03/2011 a 10/2026.

No último mês, a inadimplência foi de **6,13%** e a Selic, de **13,65% ao ano**.

![Inadimplência e Selic](grafico.png)

## A Selic antecede a inadimplência?

A associação significativa com maior R² é a de **6 meses**: cada 1 ponto percentual a mais na variação da Selic está associado a uma variação 0,11 p.p. maior da inadimplência (IC 95%: 0,07 a 0,15; p ajustado < 0,001; R² 0,40).

| Defasagem | n | Coeficiente | IC 95% | p ajustado (Holm) | R² |
|---|---|---|---|---|---|
| 0 meses | 176 | 0,056 | 0,010 a 0,102 | 0,018 | 0,10 |
| 3 meses | 176 | 0,092 | 0,050 a 0,134 | < 0,001 | 0,27 |
| 6 meses | 176 | 0,111 | 0,071 a 0,151 | < 0,001 | 0,40 |
| 9 meses | 176 | 0,108 | 0,066 a 0,151 | < 0,001 | 0,38 |
| 12 meses | 176 | 0,084 | 0,037 a 0,132 | 0,001 | 0,23 |

**Limites:** associação não prova causa. O modelo não controla emprego, renda nem mudanças nas regras de crédito, e a amostra cobre poucos ciclos de juros.
