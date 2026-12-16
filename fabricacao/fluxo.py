"""
Fluxo de fabricacao, sem dependencia da interface grafica:
orientacao, verificacao dimensional, segmentacao, uniao e validacao.
"""
from geometria.validation import (
    analisar_malha,
    mostrar_relatorio
)
from fabricacao.otimizacao_unificada import otimizar_modelo
from fabricacao.preparacao import (
    cabe_na_impressora,
    estimar_filamento,
    verificar_fabricacao
)
from fabricacao.segmentacao import SegmentadorOrtese, verificar_solido
from fabricacao.uniao import gerar_unioes


CHAVES_ORIENTACAO = (
    "metodo", "mesa", "margem", "angulo_limite", "peso_suporte",
    "passo_global", "densidade", "diametro_filamento", "preco_kg"
)


def orientar_metade(malha, configuracao):
    """
    Procura uma orientacao que acomode a metade inteira.

    Retorna (modelo, relatorio); modelo e None quando nenhuma
    orientacao cabe e a segmentacao passa a ser necessaria.
    """

    parametros = {c: configuracao[c] for c in CHAVES_ORIENTACAO}
    modelo, relatorio = otimizar_modelo(malha, **parametros)

    # Antes de declarar que a peca nao cabe, esgota a busca avancada.
    if modelo is None and parametros["metodo"] != "avancado":
        parametros["metodo"] = "avancado"
        modelo, relatorio = otimizar_modelo(malha, **parametros)

    return modelo, relatorio


def _somar_filamento(malhas, configuracao):

    total = {}

    for malha in malhas:
        estimativa = estimar_filamento(
            malha,
            densidade=configuracao["densidade"],
            diametro_filamento=configuracao["diametro_filamento"],
            preco_kg=configuracao["preco_kg"]
        )
        for chave in ("volume_mm3", "volume_cm3", "massa_g",
                      "comprimento_filamento_m", "custo_estimado"):
            total[chave] = total.get(chave, 0.0) + estimativa[chave]

    return total


def validar_peca(nome, malha, mesa, margem):
    """Validacao de uma peca resultante, segmento ou pino."""

    validacao = verificar_fabricacao(malha)
    cabe = cabe_na_impressora(malha, mesa=mesa, margem=margem)
    aprovada = bool(
        verificar_solido(malha) and validacao["aprovada"] and cabe
    )

    return {
        "nome": nome,
        "malha": malha,
        "dados": {
            "validacao": validacao,
            "cabe_na_impressora": cabe,
            "mesa_mm": list(mesa),
            "margem_mm": margem,
            "aprovada": aprovada
        }
    }


def segmentar_metade(malha, indice, configuracao, callback=None):
    """
    Segmenta uma metade, gera as unioes e valida as pecas.

    Retorna (pecas, relatorio).
    """

    mesa = configuracao["mesa"]
    margem = configuracao["margem"]

    # O segmentador desconta a margem uma unica vez em Z; a exportacao
    # desconta duas. Reduz a altura para usar o mesmo criterio.
    segmentador = SegmentadorOrtese(
        mesa=(mesa[0], mesa[1], mesa[2] - margem),
        margem=margem,
        max_segmentos=configuracao["max_segmentos"],
        passo_angular=configuracao["passo_segmentacao"],
        angulo_limite=configuracao["angulo_limite"],
        peso_suporte=configuracao["peso_suporte"]
    )

    segmentos, segmentacao = segmentador.segmentar(
        malha, callback=callback
    )

    if callback:
        callback(f"Gerando unioes da metade {indice}...")

    # Relatorio detalhado de cada segmento
    for peca in segmentos:
        dados_validacao = analisar_malha(
            peca["original"]
        )

        mostrar_relatorio(
            dados_validacao,
            titulo=f"VALIDACAO {peca['id']}"
        )

    pinos, unioes = gerar_unioes(
        segmentos,
        segmentacao["cortes"],
        diametro_pino=configuracao["diametro_pino"],
        comprimento_pino=configuracao["comprimento_pino"],
        folga=configuracao["folga_pino"],
        parede_minima=configuracao["parede_pino"]
    )

    # VARIACAO DE VOLUME APOS AS UNIOES

    volume_original_mm3 = (
        segmentacao["volume_original_cm3"] * 1000
    )

    volume_apos_unioes_mm3 = (

        sum(
            segmento["original"].volume
            for segmento in segmentos
        )

        + sum(
            pino.volume
            for pino in pinos
        )
    )

    variacao_volume_percentual = (

        abs(
            volume_apos_unioes_mm3
            - volume_original_mm3
        )

        / volume_original_mm3

    ) * 100

    if callback:
        callback(f"Validando as pecas da metade {indice}...")

    pecas = [
        validar_peca(
            f"metade_{indice}_segmento_{n:02d}",
            segmento["impressao"], mesa, margem
        )
        for n, segmento in enumerate(segmentos, start=1)
    ]

    for n, segmento in enumerate(segmentos):
        pecas[n]["montagem"] = segmento["original"]

    pecas += [
        validar_peca(f"metade_{indice}_pino_{n:02d}", pino, mesa, margem)
        for n, pino in enumerate(pinos, start=1)
    ]

    # A aprovacao considera as pecas finais (apos furos e limpeza de
    # lascas), e nao as malhas intermediarias do corte.
    segmentacao["aprovada"] = bool(
        segmentacao["volume_conservado"]
        and all(p["dados"]["aprovada"] for p in pecas[:len(segmentos)])
    )

    aprovada = bool(
        segmentacao["aprovada"]
        and unioes["todos_segmentos_unidos"]
        and all(p["dados"]["aprovada"] for p in pecas)
    )

    # Os dados por segmento passam a refletir as pecas ja perfuradas.
    for dados, peca in zip(segmentacao["segmentos"], pecas):
        dados["volume_mm3"] = float(peca["malha"].volume)
        dados["validacao"] = peca["dados"]["validacao"]

    relatorio = {
        "metodo": "segmentacao",
        "encontrou_orientacao": False,
        "segmentada": True,
        "segmentacao": segmentacao,
        "unioes": unioes,
        "filamento": _somar_filamento(
            [p["malha"] for p in pecas], configuracao
        ),
        "validacao": {
            "aprovada": all(p["dados"]["aprovada"] for p in pecas)
        },
        "volume_preservado": segmentacao["volume_conservado"],
        "volume_apos_unioes_cm3": float(
        volume_apos_unioes_mm3 / 1000
        ),

        "variacao_volume_percentual": float(
        variacao_volume_percentual
        ),
        "aprovada": aprovada
    }

    return pecas, relatorio
