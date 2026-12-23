# Selic e inadimplência: pipeline de dados do Banco Central

Pipeline em **Python** e **SQL** que coleta dados públicos de crédito e juros, valida a qualidade, transforma, carrega em um data lake na **AWS (S3 e Athena)** e testa uma pergunta de negócio:

> **Quando a Selic sobe, a inadimplência das pessoas físicas sobe depois? Quantos meses depois?**

Os resultados ficam em `resultados/RESULTADOS.md`, gerado pelo próprio pipeline.

## Como funciona

```mermaid
flowchart LR
    A[API do Banco Central] --> B[Camada bruta: JSON]
    B --> C{Testes de qualidade}
    C -->|reprovado| X[Pipeline para]
    C -->|aprovado| D[SQL: DuckDB e Parquet]
    D --> E[Inferência estatística e relatório]
    D --> F[Amazon S3]
    F --> G[Amazon Athena]
    G --> H[Confere com o resultado local]
    D --> I[CSV para Power BI]
```

| Etapa | Arquivo |
|---|---|
| Extração, com novas tentativas em caso de falha | `credito/extracao.py` |
| Qualidade: vazios, duplicados, meses faltando, faixa plausível | `credito/qualidade.py` |
| Transformação em SQL (CTEs, funções de janela) | `credito/transformacao.py`, `sql/` |
| Regressão com erros HAC e correção de Holm | `credito/analise.py` |
| S3 e Athena | `credito/nuvem.py` |

## Dados

Séries mensais do [SGS, Banco Central](https://dadosabertos.bcb.gov.br/): inadimplência da carteira de crédito de pessoas físicas (21084), Selic acumulada no mês anualizada (4189) e IPCA mensal (433).

## Como rodar

```bash
pip install -r requirements.txt
python pipeline.py
```

Sem instalar nada: na aba **Actions**, o fluxo `atualizar resultados` roda o pipeline e salva o relatório. Ele também roda sozinho todo mês.

Com credenciais da AWS configuradas (ou dentro do AWS CloudShell):

```bash
python pipeline.py --aws          # S3 e Athena
python pipeline.py --limpar-aws   # apaga o que o projeto criou
```

Testes, com dados sintéticos e AWS simulada:

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

## Decisões

- **Variação em 12 meses, não nível:** séries com tendência podem parecer relacionadas por coincidência.
- **Erros HAC (Newey-West):** as janelas de 12 meses se sobrepõem, o que faria o p-valor comum parecer melhor do que é.
- **Correção de Holm:** são cinco defasagens testadas, e testar várias aumenta a chance de falso positivo.
- **Mesmo SQL no DuckDB e no Athena:** os dois resultados são comparados automaticamente.

## Limites

Associação não prova causa. O modelo não controla emprego, renda nem mudanças nas regras de crédito.
