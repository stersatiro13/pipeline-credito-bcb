"""Testes com dados SINTÉTICOS (nenhum número aqui é do Banco Central)."""
import numpy as np
import pandas as pd
import pytest

from credito import analise, extracao, nuvem, qualidade, transformacao

EFEITO = 0.20


@pytest.fixture
def fato():
    """Inadimplência reage à Selic de 9 meses antes, com efeito conhecido."""
    rng = np.random.default_rng(7)
    meses = pd.date_range("2009-01-01", periods=200, freq="MS")
    selic = pd.Series(10 + np.cumsum(rng.normal(0, 0.25, 200))).clip(1, 30)
    inad = 2 + EFEITO * selic.shift(9).bfill() + rng.normal(0, 0.05, 200)
    series = {"selic": selic, "inadimplencia_pf": inad,
              "ipca_mensal": pd.Series(rng.normal(0.4, 0.2, 200))}
    return pd.concat([pd.DataFrame({"mes": meses, "indicador": n, "valor": v})
                      for n, v in series.items()], ignore_index=True)


def test_padronizar_converte_formato_da_api():
    t = extracao.padronizar("selic", [{"data": "01/03/2024", "valor": "10.65"}])
    assert t.loc[0, "mes"] == pd.Timestamp("2024-03-01") and t.loc[0, "valor"] == 10.65


def test_qualidade_aprova_dados_bons(fato):
    assert qualidade.validar(fato) == []


def test_qualidade_reprova_dados_ruins(fato):
    ruim = pd.concat([fato.drop(index=50), fato.iloc[[10]]])
    ruim.loc[60, "valor"] = 999
    texto = " ".join(qualidade.validar(ruim))
    assert all(p in texto for p in ("faltam 1 meses", "duplicados", "fora da faixa"))
    with pytest.raises(ValueError):
        qualidade.exigir_qualidade(ruim)


def test_sql_confere_com_calculo_em_pandas(fato, tmp_path):
    painel, consultas = transformacao.transformar(fato, tmp_path)
    largo = fato.pivot(index="mes", columns="indicador", values="valor")
    ipca = ((1 + largo["ipca_mensal"] / 100).rolling(12).apply(np.prod) - 1) * 100
    assert np.allclose(painel["ipca_12m"][11:], ipca[11:])
    var = largo["selic"].diff(12).shift(9)
    assert np.allclose(painel["selic_var12_lag9"], var, equal_nan=True)
    assert consultas["01_media_anual"]["meses"].sum() == 200


def test_analise_encontra_o_efeito_plantado(fato, tmp_path):
    painel, _ = transformacao.transformar(fato, tmp_path)
    testes = analise.testar_defasagens(painel)
    melhor = testes.loc[testes["r2"].idxmax()]
    assert melhor["defasagem_meses"] == 9
    assert melhor["ic95_inf"] < EFEITO < melhor["ic95_sup"]
    analise.relatorio(painel, testes, tmp_path / "r")
    assert "9 meses" in (tmp_path / "r" / "RESULTADOS.md").read_text(encoding="utf-8")


def test_aws_simulada(fato, tmp_path, monkeypatch):
    moto = pytest.importorskip("moto")
    for v in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        monkeypatch.setenv(v, "teste")
    transformacao.transformar(fato, tmp_path / "tratado")
    (tmp_path / "bruto").mkdir()
    (tmp_path / "bruto" / "selic.json").write_text("[]")
    with moto.mock_aws():
        n = nuvem.Nuvem(regiao="sa-east-1", espera=0)
        n.criar_bucket()
        n.criar_bucket()  # rodar de novo não pode falhar
        n.enviar(tmp_path)
        n.criar_tabelas()
        chaves = [o["Key"] for o in n.s3.list_objects_v2(Bucket=n.bucket)["Contents"]]
        assert "tratado/fato_indicadores/fato_indicadores.parquet" in chaves
        n.limpar()
        assert n.s3.list_buckets()["Buckets"] == []


def test_comparar_detecta_diferenca():
    a = pd.DataFrame({"x": [1.0, 2.0]})
    nuvem.comparar("ok", a, a.copy())
    with pytest.raises(ValueError):
        nuvem.comparar("ruim", a, a + 1)
