import numpy as np
import pytest
import trimesh

from fabricacao.fluxo import orientar_metade, segmentar_metade
from fabricacao.segmentacao import cortar_por_plano, verificar_solido
from fabricacao.uniao import gerar_unioes


def configuracao(mesa):

    return {
        "metodo": "avancado", "mesa": mesa, "margem": 2,
        "angulo_limite": 45, "peso_suporte": 0.8, "passo_global": 30,
        "densidade": 1.24, "diametro_filamento": 1.75, "preco_kg": 100,
        "max_segmentos": 8, "passo_segmentacao": 60,
        "diametro_pino": 3.0, "comprimento_pino": 8.0,
        "folga_pino": 0.15, "parede_pino": 0.8
    }


def segmentos_de(caixa):

    partes = cortar_por_plano(caixa, (0, 0, 0), (0, 0, 1))

    return [
        {"id": str(i), "original": p, "impressao": p.copy()}
        for i, p in enumerate(partes)
    ]


def test_unioes_abrem_furos_alinhados_e_criam_pinos():

    segmentos = segmentos_de(trimesh.creation.box((20, 20, 40)))
    volumes = [s["original"].volume for s in segmentos]

    pinos, relatorio = gerar_unioes(
        segmentos, [{"origem": (0, 0, 0), "normal": (0, 0, 1)}],
        diametro_pino=3, comprimento_pino=8
    )

    assert len(pinos) == 2
    assert relatorio["todos_segmentos_unidos"]
    assert all(verificar_solido(p) for p in pinos)

    for segmento, volume in zip(segmentos, volumes):
        assert verificar_solido(segmento["original"])
        assert verificar_solido(segmento["impressao"])
        furos = 2 * np.pi * (3 / 2 + 0.15) ** 2 * (8 / 2 + 0.15)
        assert volume - segmento["original"].volume == pytest.approx(
            furos, rel=0.03
        )


def test_parede_fina_nao_recebe_pino():

    segmentos = segmentos_de(trimesh.creation.box((20, 2, 40)))

    pinos, relatorio = gerar_unioes(
        segmentos, [{"origem": (0, 0, 0), "normal": (0, 0, 1)}],
        diametro_pino=3, comprimento_pino=8
    )

    assert pinos == []
    assert relatorio["contatos_sem_uniao"] == 1
    assert not relatorio["todos_segmentos_unidos"]


def test_peca_que_cabe_nao_precisa_de_segmentacao():

    modelo, relatorio = orientar_metade(
        trimesh.creation.box((20, 20, 40)), configuracao((100, 100, 100))
    )

    assert modelo is not None
    assert relatorio["aprovada"]


def test_peca_grande_e_segmentada_unida_e_validada():

    caixa = trimesh.creation.box((20, 20, 150))
    config = configuracao((100, 100, 100))

    assert orientar_metade(caixa, config)[0] is None

    pecas, relatorio = segmentar_metade(caixa, 1, config)

    assert relatorio["aprovada"]
    assert relatorio["unioes"]["quantidade_pinos"] >= 1
    assert len(pecas) == (
        relatorio["segmentacao"]["quantidade_segmentos"]
        + relatorio["unioes"]["quantidade_pinos"]
    )
    assert all(p["dados"]["aprovada"] for p in pecas)
