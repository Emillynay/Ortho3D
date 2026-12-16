"""
Sistema de uniao entre segmentos: furos cegos alinhados nas faces
de corte e pinos cilindricos impressos separadamente.

Os furos sao construidos diretamente na triangulacao da face de corte,
sem depender de um motor de operacoes booleanas.
"""

from itertools import combinations

import numpy as np
import triangle
import trimesh

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from fabricacao.preparacao import verificar_fabricacao
from fabricacao.segmentacao import verificar_solido


LADOS = 24
TOLERANCIA_PLANO = 1e-5


def _base_do_plano(normal):

    normal = normal / np.linalg.norm(normal)
    auxiliar = np.eye(3)[np.argmin(np.abs(normal))]
    u = np.cross(normal, auxiliar)
    u /= np.linalg.norm(u)

    return u, np.cross(normal, u)


def _faces_no_plano(malha, origem, normal):
    """Retorna as mascaras das faces de corte voltadas para +n e -n."""

    distancia = (malha.vertices - origem) @ normal
    no_plano = np.all(
        np.abs(distancia[malha.faces]) < TOLERANCIA_PLANO, axis=1
    )
    alinhamento = malha.face_normals @ normal

    return no_plano & (alinhamento > 0.99), no_plano & (alinhamento < -0.99)


def _regiao(pontos_2d, faces):
    """Regiao plana (poligonos) coberta pelas faces de corte."""

    poligonos = [Polygon(pontos_2d[face]) for face in faces]

    return unary_union(
        [p.buffer(1e-7) for p in poligonos if p.area > 1e-10]
    )


def _partes(geometria):

    if geometria.is_empty:
        return []

    return [
        g for g in getattr(geometria, "geoms", [geometria])
        if isinstance(g, Polygon) and not g.is_empty
    ]


def _posicoes_candidatas(area_livre, amostras=80):
    """Pontos ao longo do contorno da area livre da face de contato."""

    pontos = []

    for parte in _partes(area_livre):
        quantidade = max(8, min(amostras, int(parte.exterior.length)))
        pontos.extend(
            np.array(parte.exterior.interpolate(t, normalized=True).coords[0])
            for t in np.linspace(0, 1, quantidade, endpoint=False)
        )

    return pontos


def _escolher_posicoes(validos, separacao):
    """Ate dois furos afastados (evitam rotacao); senao, um so."""

    if not validos:
        return []

    if len(validos) > 1:
        a, b = max(
            combinations(validos, 2),
            key=lambda par: np.linalg.norm(par[0] - par[1])
        )
        if np.linalg.norm(a - b) >= separacao:
            return [a, b]

    return [validos[len(validos) // 2]]


def _cabe_o_furo(malha, centro, direcao, u, v, raio, profundidade):
    """Confere se ha material em volta e no fundo do furo."""

    angulos = np.linspace(0, 2 * np.pi, 12, endpoint=False)
    anel = np.outer(np.cos(angulos), u) + np.outer(np.sin(angulos), v)

    pontos = [
        centro + raio * anel + direcao * d
        for d in np.linspace(0.15, profundidade, 4)
    ]
    pontos.append(
        (centro + direcao * profundidade)[None, :]
    )

    return bool(np.all(malha.contains(np.vstack(pontos))))


def furar_face(malha, origem, normal_face, centros, raio, profundidade):
    """
    Abre furos cegos na face de corte contida no plano dado.

    normal_face aponta para fora do material; centros sao pontos 3D.
    """

    normal_face = normal_face / np.linalg.norm(normal_face)
    faces_corte, _ = _faces_no_plano(malha, origem, normal_face)

    if not faces_corte.any():
        raise ValueError("Face de corte nao encontrada.")

    u, v = _base_do_plano(normal_face)
    vertices = list(malha.vertices)
    selecionadas = malha.faces[faces_corte]

    # Arestas de contorno: usadas por uma unica face do corte.
    arestas = np.sort(
        selecionadas[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1
    )
    unicas, contagem = np.unique(arestas, axis=0, return_counts=True)
    contorno = unicas[contagem == 1]

    indices = list(np.unique(contorno))
    local = {global_: i for i, global_ in enumerate(indices)}
    segmentos = [[local[a], local[b]] for a, b in contorno]

    def projetar(ponto):
        d = np.asarray(ponto) - origem
        return [d @ u, d @ v]

    plano = [projetar(vertices[i]) for i in indices]
    projetados = np.column_stack([
        (malha.vertices - origem) @ u, (malha.vertices - origem) @ v
    ])
    regiao = _regiao(projetados, selecionadas)

    marcadores = [
        list(Polygon(anel).representative_point().coords[0])
        for parte in _partes(regiao)
        for anel in parte.interiors
        if Polygon(anel).area > 1e-6
    ]

    angulos = np.linspace(0, 2 * np.pi, LADOS, endpoint=False)
    aneis = []

    for centro in centros:

        topo, fundo = [], []

        for angulo in angulos:
            p = centro + raio * (np.cos(angulo) * u + np.sin(angulo) * v)
            topo.append(len(vertices))
            vertices.append(p)
            indices.append(topo[-1])
            plano.append(projetar(p))
            fundo.append(len(vertices))
            vertices.append(p - normal_face * profundidade)

        base = len(plano) - LADOS
        segmentos.extend(
            [base + i, base + (i + 1) % LADOS] for i in range(LADOS)
        )
        marcadores.append(projetar(centro))
        aneis.append((centro, topo, fundo))

    dados = {
        "vertices": np.array(plano),
        "segments": np.array(segmentos)
    }

    if marcadores:
        dados["holes"] = np.array(marcadores)

    resultado = triangle.triangulate(dados, "p")

    if len(resultado["vertices"]) != len(plano):
        raise ValueError("Contorno de corte inconsistente.")

    novas = []

    # (u, v, normal) e uma base direta: triangulos anti-horarios
    # no plano apontam para fora do material.
    for a, b, c in resultado["triangles"]:
        pa, pb, pc = resultado["vertices"][[a, b, c]]
        area = ((pb[0] - pa[0]) * (pc[1] - pa[1])
                - (pb[1] - pa[1]) * (pc[0] - pa[0]))
        face = [indices[a], indices[b], indices[c]]
        novas.append(face if area > 0 else face[::-1])

    for centro, topo, fundo in aneis:

        meio = len(vertices)
        vertices.append(centro - normal_face * profundidade)

        for i in range(LADOS):
            j = (i + 1) % LADOS
            # Parede do furo (normal voltada para o eixo).
            novas.append([topo[i], topo[j], fundo[j]])
            novas.append([topo[i], fundo[j], fundo[i]])
            # Fundo do furo.
            novas.append([meio, fundo[i], fundo[j]])

    faces = np.vstack([malha.faces[~faces_corte], novas])
    perfurada = trimesh.Trimesh(
        vertices=np.array(vertices), faces=faces, process=False
    )
    perfurada.remove_unreferenced_vertices()

    if not verificar_solido(perfurada):
        raise ValueError("A perfuracao produziu uma malha invalida.")

    return perfurada


def _transformacao_rigida(origem, destino):
    """Matriz que leva a malha original para a orientacao de impressao."""

    if len(origem.vertices) != len(destino.vertices):
        raise ValueError("Orientacao sem correspondencia de vertices.")

    a = origem.vertices - origem.vertices.mean(axis=0)
    b = destino.vertices - destino.vertices.mean(axis=0)
    u, _, vt = np.linalg.svd(a.T @ b)
    ajuste = np.diag([1, 1, np.sign(np.linalg.det(u @ vt))])
    rotacao = (u @ ajuste @ vt).T

    matriz = np.eye(4)
    matriz[:3, :3] = rotacao
    matriz[:3, 3] = (
        destino.vertices.mean(axis=0)
        - rotacao @ origem.vertices.mean(axis=0)
    )

    erro = np.abs(
        trimesh.transform_points(origem.vertices, matriz)
        - destino.vertices
    ).max()

    if erro > 1e-3:
        raise ValueError("Falha ao recuperar a orientacao de impressao.")

    return matriz


def limpar_arestas_curtas(malha, planos, tolerancia=0.01):
    """
    Colapsa arestas menores que a tolerancia (mm), muito abaixo da
    resolucao de impressao. O corte pode deixar triangulos em lasca
    na borda, acusados como autointersecao pela validacao.

    Vertices sobre um plano de corte sao mantidos no lugar. Retorna a
    malha original se a limpeza nao produzir um solido valido.
    """

    no_plano = np.zeros(len(malha.vertices), dtype=bool)

    for origem, normal in planos:
        distancia = (malha.vertices - origem) @ normal
        no_plano |= np.abs(distancia) < TOLERANCIA_PLANO

    destino = np.arange(len(malha.vertices))
    usado = np.zeros(len(malha.vertices), dtype=bool)

    for (a, b), comprimento in zip(
        malha.edges_unique, malha.edges_unique_length
    ):
        if comprimento >= tolerancia or usado[a] or usado[b]:
            continue
        if no_plano[b] and not no_plano[a]:
            a, b = b, a
        destino[b] = a
        usado[a] = usado[b] = True

    faces = destino[malha.faces]
    validas = (
        (faces[:, 0] != faces[:, 1])
        & (faces[:, 1] != faces[:, 2])
        & (faces[:, 2] != faces[:, 0])
    )
    limpa = trimesh.Trimesh(
        vertices=malha.vertices.copy(), faces=faces[validas], process=False
    )
    limpa.remove_unreferenced_vertices()

    return limpa if verificar_solido(limpa) else malha


def _grupos_conectados(ids, unioes):

    grupo = {i: i for i in ids}

    def raiz(i):
        while grupo[i] != i:
            i = grupo[i]
        return i

    for uniao in unioes:
        a, b = uniao["segmentos"]
        grupo[raiz(a)] = raiz(b)

    return len({raiz(i) for i in ids})


def gerar_unioes(
    segmentos,
    cortes,
    diametro_pino=1.0,
    comprimento_pino=6.0,
    folga=0.15,
    parede_minima=0.4
):
    """
    Perfura as faces de contato e cria os pinos.

    Atualiza as malhas "original" e "impressao" de cada segmento e
    retorna (pinos, relatorio).
    """

    if min(diametro_pino, comprimento_pino, folga, parede_minima) <= 0:
        raise ValueError("Parametros de uniao invalidos.")

    raio_furo = diametro_pino / 2 + folga
    profundidade = comprimento_pino / 2 + folga
    raio_livre = raio_furo + parede_minima
    # Folga numerica: os pontos de teste nao podem tocar a superficie.
    raio_teste = raio_furo + 0.75 * parede_minima

    matrizes = [
        _transformacao_rigida(s["original"], s["impressao"])
        for s in segmentos
    ]

    planos = [
        (
            np.asarray(c["origem"], dtype=float),
            np.asarray(c["normal"], dtype=float)
            / np.linalg.norm(c["normal"])
        )
        for c in cortes
    ]

    unioes = []
    sem_uniao = 0

    for numero, corte in enumerate(cortes, start=1):

        origem = np.asarray(corte["origem"], dtype=float)
        normal = np.asarray(corte["normal"], dtype=float)
        normal = normal / np.linalg.norm(normal)
        u, v = _base_do_plano(normal)

        negativos, positivos = [], []

        for indice, segmento in enumerate(segmentos):
            malha = segmento["original"]
            frente, verso = _faces_no_plano(malha, origem, normal)
            plano = np.column_stack([
                (malha.vertices - origem) @ u,
                (malha.vertices - origem) @ v
            ])
            if frente.any():
                negativos.append((indice, _regiao(plano, malha.faces[frente])))
            if verso.any():
                positivos.append((indice, _regiao(plano, malha.faces[verso])))

        furos = {}

        for a, regiao_a in negativos:
            for b, regiao_b in positivos:
                for contato in _partes(regiao_a.intersection(regiao_b)):

                    if contato.area < 0.5:
                        continue

                    validos = []

                    # Varias profundidades para dentro do contorno: a
                    # parede e inclinada e desloca-se ao longo do furo.
                    candidatos = [
                        ponto
                        for recuo in (0.0, 0.2, 0.4, 0.6)
                        for ponto in _posicoes_candidatas(
                            contato.buffer(-(raio_livre + recuo))
                        )
                    ]

                    for ponto in candidatos:
                        centro = origem + ponto[0] * u + ponto[1] * v
                        if (
                            _cabe_o_furo(segmentos[a]["original"], centro,
                                         -normal, u, v, raio_teste,
                                         profundidade + 0.75 * parede_minima)
                            and _cabe_o_furo(segmentos[b]["original"], centro,
                                             normal, u, v, raio_teste,
                                             profundidade + 0.75 * parede_minima)
                        ):
                            validos.append(centro)

                    validos = _escolher_posicoes(validos, 3 * raio_livre)

                    if not validos:
                        sem_uniao += 1

                    for centro in validos:
                        furos.setdefault((a, 1), []).append(centro)
                        furos.setdefault((b, -1), []).append(centro)
                        unioes.append({
                            "corte": numero,
                            "segmentos": [
                                segmentos[a]["id"], segmentos[b]["id"]
                            ],
                            "posicao_mm": centro.tolist()
                        })

        for (indice, sinal), centros in furos.items():
            segmentos[indice]["original"] = furar_face(
                segmentos[indice]["original"], origem, sinal * normal,
                centros, raio_furo, profundidade
            )

    for segmento, matriz in zip(segmentos, matrizes):
        # Aumenta a tolerancia somente enquanto a peca for reprovada.
        for tolerancia in (0.01, 0.03, 0.05):
            if not verificar_fabricacao(
                segmento["original"]
            )["autointersecoes"]:
                break
            segmento["original"] = limpar_arestas_curtas(
                segmento["original"], planos, tolerancia
            )
        malha = segmento["original"].copy()
        malha.apply_transform(matriz)
        segmento["impressao"] = malha

    pinos = [
        trimesh.creation.cylinder(
            radius=diametro_pino / 2,
            height=comprimento_pino,
            sections=LADOS
        )
        for _ in unioes
    ]

    for pino in pinos:
        pino.apply_translation(-pino.bounds[0])

    grupos = _grupos_conectados([s["id"] for s in segmentos], unioes)

    relatorio = {
        "tipo": "furos cegos com pinos cilindricos",
        "diametro_pino_mm": diametro_pino,
        "comprimento_pino_mm": comprimento_pino,
        "folga_mm": folga,
        "parede_minima_mm": parede_minima,
        "quantidade_pinos": len(pinos),
        "unioes": unioes,
        "contatos_sem_uniao": sem_uniao,
        "todos_segmentos_unidos": grupos == 1
    }

    return pinos, relatorio
