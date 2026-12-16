import pytest
import trimesh
from pypdf import PdfReader
from reportlab.platypus import SimpleDocTemplate

from fabricacao.fluxo import segmentar_metade, orientar_metade
from relatorios.pdf_unificado import adicionar_segmentacao, criar_estilos
from tests.test_uniao import configuracao


def test_resumo_e_pdf_da_segmentacao(tmp_path):
    config = configuracao((100, 100, 100))
    _, grande = segmentar_metade(
        trimesh.creation.box((20, 20, 150)), 1, config
    )
    _, pequena = orientar_metade(
        trimesh.creation.box((20, 20, 40)), config
    )

    resumo = grande["resumo"]
    conectores = resumo["conectores"]
    assert resumo["segmentacao_necessaria"]
    assert resumo["depois"]["volume_cm3"] == pytest.approx(
        resumo["antes"]["volume_cm3"]
        + conectores["volume_adicionado_pinos_cm3"]
        - conectores["volume_removido_furos_cm3"]
    )
    assert not pequena["resumo"]["segmentacao_necessaria"]
    assert pequena["resumo"]["conectores"] is None

    arquivo = tmp_path / "secao.pdf"
    elementos = []
    adicionar_segmentacao(
        elementos,
        {"metade_1": grande, "metade_2": pequena},
        {},
        criar_estilos()
    )
    SimpleDocTemplate(str(arquivo)).build(elementos)
    texto = "".join(p.extract_text() for p in PdfReader(str(arquivo)).pages)
    assert "Volume adicional dos pinos" in texto
    assert "metade_1_segmento_01" in texto
