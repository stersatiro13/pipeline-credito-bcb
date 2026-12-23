"""Uso:
    python pipeline.py               roda tudo localmente
    python pipeline.py --aws         também envia ao S3 e consulta no Athena
    python pipeline.py --limpar-aws  apaga o que o projeto criou na AWS
"""
import argparse

from credito import analise, config, extracao, qualidade, transformacao


def main():
    opcoes = argparse.ArgumentParser(description="Pipeline de crédito e juros do Banco Central")
    opcoes.add_argument("--aws", action="store_true", help="envia ao S3 e consulta no Athena")
    opcoes.add_argument("--limpar-aws", action="store_true", help="apaga os recursos do projeto na AWS")
    args = opcoes.parse_args()

    if args.limpar_aws:
        from credito import nuvem
        nuvem.Nuvem().limpar()
        print("Recursos do projeto apagados da AWS.")
        return

    dados, resultados = config.RAIZ / "dados", config.RAIZ / "resultados"
    print("1. Extraindo do Banco Central")
    fato = extracao.extrair(dados / "bruto")
    print("2. Verificando a qualidade")
    qualidade.exigir_qualidade(fato)
    print("3. Transformando com SQL")
    painel, consultas = transformacao.transformar(fato, dados / "tratado")
    print("4. Testando hipóteses e gerando o relatório")
    analise.relatorio(painel, analise.testar_defasagens(painel), resultados)
    for nome, tabela in consultas.items():
        tabela.to_csv(resultados / f"{nome}.csv", index=False)
    if args.aws:
        from credito import nuvem
        print("5. Enviando à AWS")
        nuvem.executar(dados, resultados, consultas)
    print("Pronto! Abra resultados/RESULTADOS.md")


if __name__ == "__main__":
    main()
