"""Inferência estatística, gráfico e relatório."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

from .config import DEFASAGENS


def testar_defasagens(painel):
    """Uma regressão por defasagem: inad_var12 = a + b * selic_var12(t - k).

    As variações em 12 meses se sobrepõem, então os erros são autocorrelacionados.
    Por isso uso erros-padrão HAC (Newey-West) e, como são 5 testes, corrijo os
    p-valores pelo método de Holm.
    """
    colunas = [f"selic_var12_lag{k}" for k in DEFASAGENS]
    base = painel.dropna(subset=["inad_var12"] + colunas)  # mesma amostra em todos
    linhas = []
    for k, coluna in zip(DEFASAGENS, colunas):
        x = sm.add_constant(base[[coluna]])
        modelo = sm.OLS(base["inad_var12"], x).fit(
            cov_type="HAC", cov_kwds={"maxlags": 12, "use_correction": True}, use_t=True)
        inferior, superior = modelo.conf_int().loc[coluna]
        linhas.append({
            "defasagem_meses": k, "n": int(modelo.nobs), "coeficiente": modelo.params[coluna],
            "ic95_inf": inferior, "ic95_sup": superior,
            "p_valor": modelo.pvalues[coluna], "r2": modelo.rsquared,
        })
    tabela = pd.DataFrame(linhas)
    tabela["p_ajustado"] = multipletests(tabela["p_valor"], method="holm")[1]
    return tabela


def grafico(painel, destino):
    fig, eixos = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    for eixo, coluna, titulo, cor in [
        (eixos[0], "inadimplencia_pf", "Inadimplência do crédito a pessoas físicas (%)", "#B3261E"),
        (eixos[1], "selic", "Taxa Selic (% ao ano)", "#1F4E79"),
    ]:
        eixo.plot(painel["mes"], painel[coluna], color=cor, linewidth=2)
        eixo.set_title(titulo, loc="left", fontsize=11, fontweight="bold")
        eixo.grid(axis="y", alpha=0.3)
        eixo.spines[["top", "right"]].set_visible(False)
    fig.text(0.01, 0.005, "Fonte: Banco Central do Brasil (SGS 21084 e 4189).", fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(destino, dpi=130)
    plt.close(fig)


def num(valor, casas=2):
    return f"{valor:.{casas}f}".replace(".", ",")


def p_texto(p):
    return "< 0,001" if p < 0.001 else num(p, 3)


def conclusao(testes):
    significativos = testes[testes["p_ajustado"] < 0.05]
    if significativos.empty:
        return ("Nenhuma defasagem foi estatisticamente significativa a 5% após a correção. "
                "Com estes dados, **não há evidência suficiente** de associação linear entre a "
                "variação da Selic e a da inadimplência.")
    melhor = significativos.loc[significativos["r2"].idxmax()]
    sentido = "maior" if melhor["coeficiente"] > 0 else "menor"
    return (f"A associação significativa com maior R² é a de **{int(melhor['defasagem_meses'])} meses**: "
            f"cada 1 ponto percentual a mais na variação da Selic está associado a uma variação "
            f"{num(abs(melhor['coeficiente']))} p.p. {sentido} da inadimplência "
            f"(IC 95%: {num(melhor['ic95_inf'])} a {num(melhor['ic95_sup'])}; "
            f"p ajustado {p_texto(melhor['p_ajustado'])}; R² {num(melhor['r2'])}).")


def relatorio(painel, testes, pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    grafico(painel, pasta / "grafico.png")
    testes.to_csv(pasta / "testes_estatisticos.csv", index=False)
    ultimo = painel.iloc[-1]
    linhas = [
        "# Resultados", "",
        f"Gerado por `pipeline.py`. Dados de {painel['mes'].min():%m/%Y} a {painel['mes'].max():%m/%Y}.", "",
        f"No último mês, a inadimplência foi de **{num(ultimo['inadimplencia_pf'])}%** "
        f"e a Selic, de **{num(ultimo['selic'])}% ao ano**.", "",
        "![Inadimplência e Selic](grafico.png)", "",
        "## A Selic antecede a inadimplência?", "", conclusao(testes), "",
        "| Defasagem | n | Coeficiente | IC 95% | p ajustado (Holm) | R² |",
        "|---|---|---|---|---|---|",
    ]
    for t in testes.itertuples():
        linhas.append(f"| {t.defasagem_meses} meses | {t.n} | {num(t.coeficiente, 3)} | "
                      f"{num(t.ic95_inf, 3)} a {num(t.ic95_sup, 3)} | {p_texto(t.p_ajustado)} | {num(t.r2)} |")
    linhas += ["", "**Limites:** associação não prova causa. O modelo não controla emprego, renda nem "
               "mudanças nas regras de crédito, e a amostra cobre poucos ciclos de juros.", ""]
    (pasta / "RESULTADOS.md").write_text("\n".join(linhas), encoding="utf-8")
