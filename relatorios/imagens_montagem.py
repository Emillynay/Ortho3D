"""
Imagens das pecas segmentadas: montadas e separadas (vista explodida).
"""

import numpy as np
import pyvista as pv

from utilitarios import converter_pyvista


CORES = [
    "#218e98", "#668dc5", "#e4a34d",
    "#9b72c5", "#d95340", "#68ad79"
]
COR_PINO = "#333333"
AFASTAMENTO_MM = 25


def _deslocamentos(malhas):
    """Afasta cada segmento do centro do conjunto."""

    centros = [m.bounds.mean(axis=0) for m in malhas]
    centro = np.mean(centros, axis=0)
    deslocamentos = []

    for c in centros:
        direcao = c - centro
        norma = np.linalg.norm(direcao)
        deslocamentos.append(
            AFASTAMENTO_MM * direcao / norma
            if norma > 1e-8 else np.zeros(3)
        )

    return deslocamentos


def _pinos_separados(deslocamentos, relatorio):
    """Cada pino aparece entre os dois segmentos que ele une."""

    unioes = relatorio["unioes"]
    cortes = relatorio["segmentacao"]["cortes"]
    # Os dados dos segmentos seguem a mesma ordem das malhas.
    ordem = [s["id"] for s in relatorio["segmentacao"]["segmentos"]]
    pinos = []

    for uniao in unioes["unioes"]:
        a, b = (ordem.index(i) for i in uniao["segmentos"])
        posicao = (
            np.asarray(uniao["posicao_mm"], dtype=float)
            + (deslocamentos[a] + deslocamentos[b]) / 2
        )
        normal = cortes[uniao["corte"] - 1]["normal"]
        pinos.append(pv.Cylinder(
            center=posicao,
            direction=normal,
            radius=unioes["diametro_pino_mm"] / 2,
            height=unioes["comprimento_pino_mm"]
        ))

    return pinos


def gerar_imagem_montagem(pecas, relatorio, arquivo, separadas=False):

    malhas = [p["montagem"] for p in pecas if "montagem" in p]

    if not malhas:
        raise ValueError("Nao ha pecas segmentadas para desenhar.")

    deslocamentos = (
        _deslocamentos(malhas) if separadas
        else [np.zeros(3)] * len(malhas)
    )
    plotter = pv.Plotter(off_screen=True, window_size=(1400, 1000))

    try:
        plotter.set_background("white")

        for i, (malha, deslocamento) in enumerate(
            zip(malhas, deslocamentos)
        ):
            copia = malha.copy()
            copia.apply_translation(deslocamento)
            plotter.add_mesh(
                converter_pyvista(copia), color=CORES[i % len(CORES)]
            )

        if separadas:
            for pino in _pinos_separados(deslocamentos, relatorio):
                plotter.add_mesh(pino, color=COR_PINO)

        plotter.view_isometric()
        plotter.reset_camera()
        plotter.show(screenshot=str(arquivo), auto_close=False)

    finally:
        plotter.close()
