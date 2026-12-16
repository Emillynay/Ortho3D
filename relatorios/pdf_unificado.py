
from pathlib import Path
from datetime import datetime
from xml.sax.saxutils import escape

import numpy as np

from reportlab.lib import colors

from reportlab.lib.pagesizes import A4

from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)

from reportlab.lib.enums import (
    TA_CENTER,
    TA_JUSTIFY
)

from reportlab.lib.units import cm

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Image,
    Table,
    TableStyle,
    PageBreak
)


# ==========================================
# IDENTIDADE VISUAL
# ==========================================

AZUL_ESCURO = colors.HexColor("#173344")

VERDE = colors.HexColor("#218E98")

CINZA = colors.HexColor("#F1F4F6")

CINZA_TEXTO = colors.HexColor("#52616B")

BRANCO = colors.white


# ==========================================
# NOMES DOS PARAMETROS
# ==========================================

ROTULOS = {

    "comprimento": "Comprimento",

    "comprimento_braco": "Comprimento do braço",

    "comprimento_antebraco":
        "Comprimento do antebraço",

    "comprimento_palmar":
        "Comprimento palmar",

    "largura_superior":
        "Largura superior",

    "profundidade_superior":
        "Profundidade superior",

    "largura_pulso":
        "Largura do pulso",

    "profundidade_pulso":
        "Profundidade do pulso",

    "largura_punho":
        "Largura do punho",

    "profundidade_punho":
        "Profundidade do punho",

    "largura_palma":
        "Largura da palma",

    "profundidade_palma":
        "Profundidade da palma",

    "largura_braco":
        "Largura do braço",

    "profundidade_braco":
        "Profundidade do braço",

    "largura_cotovelo":
        "Largura do cotovelo",

    "profundidade_cotovelo":
        "Profundidade do cotovelo",

    "largura_antebraco":
        "Largura do antebraço",

    "profundidade_antebraco":
        "Profundidade do antebraço",

    "lateralidade": "Lateralidade",

    "raio_curvatura":
        "Raio de curvatura",

    "angulo_flexao":
        "Ângulo de flexão",

    "folga": "Folga",

    "espessura": "Espessura nominal",

    "n_pontos": "Pontos de Voronoi",

    "parede": "Parede do Voronoi",

    "margem": "Margem",

    "separacao": "Separação angular",

    "area_maxima":
        "Área máxima de triangulação",

    "semente": "Semente aleatória",

    "densidade": "Densidade",

    "com_fechamento":
        "Sistema de fechamento",

    "com_fixacao": "Sistema de fixação",

    "quantidade_fixacoes":
        "Quantidade de fixações",

    "altura_polegar":
        "Altura da abertura do polegar",

    "abertura_angular_polegar":
        "Abertura angular do polegar",

    "centro_angular_polegar":
        "Centro angular do polegar",

    "largura_fenda": "Largura da fenda",

    "altura_fenda": "Altura da fenda",

    "reforco_minimo":
        "Reforço mínimo nominal"
}


# ==========================================
# FORMATACAO DOS VALORES
# ==========================================

def formatar(valor, casas=2):

    if valor is None:
        return "Não disponível"

    if isinstance(valor, (bool, np.bool_)):
        return "Sim" if valor else "Não"

    if isinstance(valor, (int, np.integer)):
        return str(valor)

    if isinstance(valor, (float, np.floating)):

        if not np.isfinite(valor):
            return "Não disponível"

        return f"{valor:.{casas}f}".replace(
            ".", ","
        )

    if isinstance(valor, (list, tuple)):

        return " x ".join(
            formatar(v) for v in valor
        )

    return str(valor)


def valor_unidade(valor, unidade="", casas=2):

    if valor is None:
        return "Não disponível"

    texto = formatar(valor, casas)

    if texto == "Não disponível":
        return texto

    if unidade:
        return f"{texto} {unidade}"

    return texto


def unidade_parametro(chave):

    if chave.startswith((
        "comprimento",
        "largura",
        "profundidade",
        "altura",
        "raio"
    )):
        return "mm"

    if chave in [
        "folga",
        "espessura",
        "parede",
        "margem",
        "reforco_minimo",
        "protecao_polegar"
    ]:
        return "mm"

    if chave in [
        "angulo_flexao",
        "separacao",
        "abertura_angular_polegar",
        "centro_angular_polegar"
    ]:
        return "graus"

    if chave == "area_maxima":
        return "mm²"

    if chave == "densidade":
        return "g/cm³"

    return ""


# ==========================================
# ESTILOS
# ==========================================

def criar_estilos():

    estilos = getSampleStyleSheet()

    estilos.add(

        ParagraphStyle(

            name="TituloOrtho",

            fontName="Helvetica-Bold",

            fontSize=30,

            leading=36,

            textColor=AZUL_ESCURO,

            alignment=TA_CENTER,

            spaceAfter=18
        )
    )

    estilos.add(

        ParagraphStyle(

            name="SubtituloOrtho",

            fontName="Helvetica",

            fontSize=15,

            leading=21,

            textColor=VERDE,

            alignment=TA_CENTER,

            spaceAfter=12
        )
    )

    estilos.add(

        ParagraphStyle(

            name="SecaoOrtho",

            fontName="Helvetica-Bold",

            fontSize=15,

            leading=19,

            textColor=AZUL_ESCURO,

            spaceBefore=16,

            spaceAfter=10,

            keepWithNext=True
        )
    )

    estilos.add(

        ParagraphStyle(

            name="TextoOrtho",

            fontName="Helvetica",

            fontSize=10,

            leading=15,

            alignment=TA_JUSTIFY,

            spaceAfter=8
        )
    )

    estilos.add(

        ParagraphStyle(

            name="LegendaOrtho",

            fontName="Helvetica-Oblique",

            fontSize=9,

            leading=12,

            textColor=CINZA_TEXTO,

            alignment=TA_CENTER,

            spaceAfter=10
        )
    )

    estilos.add(

        ParagraphStyle(

            name="CelulaOrtho",

            fontName="Helvetica",

            fontSize=9,

            leading=12
        )
    )

    estilos.add(

        ParagraphStyle(

            name="CabecalhoTabelaOrtho",

            fontName="Helvetica-Bold",

            fontSize=9,

            leading=12,

            textColor=BRANCO
        )
    )

    return estilos


# ==========================================
# COMPONENTES DO DOCUMENTO
# ==========================================

def adicionar_secao(
    elementos,
    titulo,
    estilos
):

    elementos.append(

        Paragraph(

            escape(titulo),

            estilos["SecaoOrtho"]
        )
    )


def adicionar_texto(
    elementos,
    texto,
    estilos
):

    elementos.append(

        Paragraph(

            escape(str(texto)),

            estilos["TextoOrtho"]
        )
    )


def criar_tabela(
    linhas,
    larguras,
    estilos
):

    dados = []

    for indice, linha in enumerate(linhas):

        estilo = (

            estilos["CabecalhoTabelaOrtho"]

            if indice == 0

            else estilos["CelulaOrtho"]
        )

        dados.append([

            Paragraph(
                escape(str(valor)),
                estilo
            )

            for valor in linha
        ])

    tabela = Table(

        dados,

        colWidths=larguras,

        repeatRows=1,

        hAlign="LEFT"
    )

    tabela.setStyle(

        TableStyle([

            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                AZUL_ESCURO
            ),

            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [BRANCO, CINZA]
            ),

            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),

            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                7
            ),

            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                7
            ),

            (
                "LINEBELOW",
                (0, 0),
                (-1, 0),
                1,
                VERDE
            )
        ])
    )

    return tabela


def adicionar_imagem(
    elementos,
    arquivo,
    legenda,
    estilos,
    largura_maxima=16 * cm,
    altura_maxima=11 * cm
):

    if not arquivo:
        return

    arquivo = Path(arquivo)

    if not arquivo.is_file():
        return

    imagem = Image(str(arquivo))

    proporcao = min(

        largura_maxima / imagem.imageWidth,

        altura_maxima / imagem.imageHeight
    )

    imagem.drawWidth = (
        imagem.imageWidth * proporcao
    )

    imagem.drawHeight = (
        imagem.imageHeight * proporcao
    )

    imagem.hAlign = "CENTER"

    elementos.append(imagem)

    elementos.append(Spacer(1, 6))

    elementos.append(

        Paragraph(

            escape(legenda),

            estilos["LegendaOrtho"]
        )
    )


# ==========================================
# CABECALHO E RODAPE
# ==========================================

def decorar_pagina(canvas, documento):

    largura, altura = A4

    canvas.saveState()

    canvas.setFillColor(AZUL_ESCURO)

    canvas.setFont(
        "Helvetica-Bold",
        10
    )

    canvas.drawString(

        2 * cm,

        altura - 1.2 * cm,

        "Ortho3D"
    )

    canvas.setFillColor(CINZA_TEXTO)

    canvas.setFont(
        "Helvetica",
        8
    )

    canvas.drawRightString(

        largura - 2 * cm,

        altura - 1.2 * cm,

        "Relatório técnico experimental"
    )

    canvas.setStrokeColor(VERDE)

    canvas.line(

        2 * cm,

        altura - 1.5 * cm,

        largura - 2 * cm,

        altura - 1.5 * cm
    )

    canvas.setStrokeColor(CINZA_TEXTO)

    canvas.line(

        2 * cm,

        1.5 * cm,

        largura - 2 * cm,

        1.5 * cm
    )

    canvas.setFont(
        "Helvetica",
        8
    )

    canvas.drawString(

        2 * cm,

        1 * cm,

        "Projeto acadêmico - IFMA"
    )

    canvas.drawRightString(

        largura - 2 * cm,

        1 * cm,

        f"Página {documento.page}"
    )

    canvas.restoreState()


# ==========================================
# TABELA DE PARAMETROS
# ==========================================

def tabela_parametros(parametros):

    linhas = [

        ["Parâmetro", "Valor"]
    ]

    def percorrer(dicionario):

        for chave, valor in dicionario.items():

            if isinstance(valor, dict):

                percorrer(valor)

                continue

            rotulo = ROTULOS.get(

                chave,

                chave.replace(
                    "_", " "
                ).capitalize()
            )

            unidade = unidade_parametro(
                chave
            )

            linhas.append([

                rotulo,

                valor_unidade(
                    valor,
                    unidade
                )
            ])

    percorrer(parametros)

    return linhas


# ==========================================
# RESULTADOS GEOMETRICOS
# ==========================================

def tabela_geometria(dados):

    indicadores = [

        ("vertices", "Vértices", ""),

        ("faces", "Faces", ""),

        ("volume", "Volume da órtese", "cm³"),

        (
            "volume_solido",
            "Volume de referência",
            "cm³"
        ),

        (
            "massa_vazada",
            "Massa estimada",
            "g"
        ),

        (
            "massa_solida",
            "Massa de referência",
            "g"
        ),

        (
            "reducao_massa",
            "Redução de massa",
            "g"
        ),

        (
            "economia",
            "Economia de material",
            "%"
        ),

        (
            "area_vazada",
            "Área vazada no plano",
            "%"
        ),

        (
            "qualidade_media",
            "Qualidade média",
            ""
        ),

        (
            "tempo_geracao",
            "Tempo de geração",
            "s"
        ),

        (
            "tempo_validacao",
            "Tempo de validação",
            "s"
        )
    ]

    linhas = [

        ["Indicador", "Resultado"]
    ]

    for chave, rotulo, unidade in indicadores:

        linhas.append([

            rotulo,

            valor_unidade(

                dados.get(chave),

                unidade,

                casas=4 if chave == (
                    "qualidade_media"
                ) else 2
            )
        ])

    return linhas


# ==========================================
# VALIDACAO GEOMETRICA
# ==========================================

def tabela_validacao(validacao):

    metade_1 = validacao.get(
        "metade_1", {}
    )

    metade_2 = validacao.get(
        "metade_2", {}
    )

    dados_1 = {

        **metade_1.get("analise", {}),

        **metade_1.get(
            "validacao_avancada", {}
        )
    }

    dados_2 = {

        **metade_2.get("analise", {}),

        **metade_2.get(
            "validacao_avancada", {}
        )
    }

    indicadores = [

        ("malha_fechada", "Malha fechada"),

        (
            "orientacao_consistente",
            "Orientação consistente"
        ),

        ("volume_valido", "Volume válido"),

        ("componentes", "Componentes"),

        ("arestas_abertas", "Arestas abertas"),

        (
            "arestas_nao_manifold",
            "Arestas não manifold"
        ),

        (
            "vertices_duplicados",
            "Vértices duplicados"
        ),

        (
            "faces_degeneradas",
            "Faces degeneradas"
        ),

        (
            "autointersecoes",
            "Autointerseções"
        ),

        (
            "vertices_manifold",
            "Vértices manifold"
        ),

        (
            "qualidade_minima",
            "Qualidade mínima"
        ),

        (
            "qualidade_media",
            "Qualidade média"
        ),

        (
            "qualidade_maxima",
            "Qualidade máxima"
        ),

        (
            "percentual_triangulos_bons",
            "Triângulos bons (%)"
        )
    ]

    linhas = [

        ["Indicador", "Metade 1", "Metade 2"]
    ]

    for chave, rotulo in indicadores:

        linhas.append([

            rotulo,

            formatar(
                dados_1.get(chave),
                4
            ),

            formatar(
                dados_2.get(chave),
                4
            )
        ])

    return linhas


# ==========================================
# RESULTADOS DE FABRICACAO
# ==========================================

def adicionar_fabricacao(
    elementos,
    fabricacao,
    estilos
):

    adicionar_secao(

        elementos,

        "6. Preparação para fabricação aditiva",

        estilos
    )

    if not fabricacao:

        adicionar_texto(

            elementos,

            "O modelo ainda não foi preparado "
            "para impressão tridimensional.",

            estilos
        )

        return

    configuracao = fabricacao.get(
        "configuracao", {}
    )

    linhas = [

        ["Configuração", "Valor"],

        [

            "Volume disponível da impressora",

            valor_unidade(

                configuracao.get("mesa"),

                "mm"
            )
        ],

        [

            "Ângulo limite",

            valor_unidade(

                configuracao.get(
                    "angulo_limite"
                ),

                "graus"
            )
        ],

        [

            "Diâmetro do filamento",

            valor_unidade(

                configuracao.get(
                    "diametro_filamento"
                ),

                "mm"
            )
        ],

        [

            "Preço por quilograma",

            valor_unidade(

                configuracao.get("preco_kg"),

                "R$/kg"
            )
        ]
    ]

    elementos.append(

        criar_tabela(

            linhas,

            [9 * cm, 8 * cm],

            estilos
        )
    )

    elementos.append(Spacer(1, 12))

    linhas = [

        ["Indicador", "Metade 1", "Metade 2"]
    ]

    metade_1 = fabricacao.get(
        "metade_1", {}
    )

    metade_2 = fabricacao.get(
        "metade_2", {}
    )

    filamento_1 = metade_1.get(
        "filamento", {}
    )

    filamento_2 = metade_2.get(
        "filamento", {}
    )

    indicadores = [

        ("volume_cm3", "Volume", "cm³"),

        ("massa_g", "Massa", "g"),

        (
            "comprimento_filamento_m",
            "Filamento",
            "m"
        ),

        (
            "custo_estimado",
            "Custo estimado",
            "R$"
        )
    ]

    for chave, rotulo, unidade in indicadores:

        linhas.append([

            rotulo,

            valor_unidade(

                filamento_1.get(chave),

                unidade
            ),

            valor_unidade(

                filamento_2.get(chave),

                unidade
            )
        ])

    elementos.append(

        criar_tabela(

            linhas,

            [9 * cm, 4 * cm, 4 * cm],

            estilos
        )
    )

    for indice, metade in enumerate(

        [metade_1, metade_2],

        start=1
    ):

        adicionar_secao(

            elementos,

            f"Orientação da metade {indice}",

            estilos
        )

        if metade.get("segmentada"):

            adicionar_texto(
                elementos,
                "Metade segmentada: nenhuma orientação acomoda a peça "
                "inteira. Ver seção 8.",
                estilos
            )

            continue

        orientacao = metade.get(
            "melhor_orientacao", {}
        )

        linhas = [

            ["Indicador", "Resultado"]
        ]

        for chave, valor in orientacao.items():

            if isinstance(valor, dict):
                continue

            if isinstance(valor, np.ndarray):

                if valor.size > 16:
                    continue

                valor = valor.tolist()

            linhas.append([

                chave.replace(
                    "_", " "
                ).capitalize(),

                formatar(valor)
            ])

        elementos.append(

            criar_tabela(

                linhas,

                [9 * cm, 8 * cm],

                estilos
            )
        )

    adicionar_texto(

        elementos,

        "Preparação geométrica aprovada: "

        + formatar(
            fabricacao.get("aprovada")
        ),

        estilos
    )

    adicionar_texto(

        elementos,

        "As estimativas de material não incluem "
        "suportes, purga, desperdícios, energia "
        "ou parâmetros específicos do fatiador.",

        estilos
    )


# ==========================================
# GERACAO DO PDF
# ==========================================

def gerar_pdf_unificado(

    arquivo,

    relatorio,

    imagem_modelo=None,

    imagem_qualidade=None,

    imagem_histograma=None,

    imagem_economia=None,

    imagem_fabricacao=None,

    autor="",

    instituicao=(
        "Instituto Federal do Maranhão - IFMA"
    ),

    imagens_montagem=None
):

    estilos = criar_estilos()

    dados = relatorio["dados"]

    validacao = relatorio["validacao"]

    parametros = relatorio["parametros"]

    documento = SimpleDocTemplate(

        str(arquivo),

        pagesize=A4,

        rightMargin=2 * cm,

        leftMargin=2 * cm,

        topMargin=2 * cm,

        bottomMargin=2 * cm,

        title="Ortho3D - Relatório técnico",

        author=autor or "Ortho3D"
    )

    elementos = []

    # ======================================
    # CAPA
    # ======================================

    elementos.append(
        Spacer(1, 1.5 * cm)
    )

    elementos.append(

        Paragraph(

            escape(instituicao),

            estilos["SubtituloOrtho"]
        )
    )

    elementos.append(

        Paragraph(

            "Engenharia da Computação",

            estilos["LegendaOrtho"]
        )
    )

    elementos.append(
        Spacer(1, 1.5 * cm)
    )

    elementos.append(

        Paragraph(

            "Ortho3D",

            estilos["TituloOrtho"]
        )
    )

    elementos.append(

        Paragraph(

            "Relatório técnico de modelagem "
            "paramétrica de órteses",

            estilos["SubtituloOrtho"]
        )
    )

    elementos.append(

        Paragraph(

            escape(relatorio["nome"]),

            estilos["SubtituloOrtho"]
        )
    )

    adicionar_imagem(

        elementos,

        imagem_modelo,

        "Visualização tridimensional "
        "do modelo gerado.",

        estilos,

        altura_maxima=9 * cm
    )

    if autor:

        elementos.append(

            Paragraph(

                escape(autor),

                estilos["LegendaOrtho"]
            )
        )

    elementos.append(

        Paragraph(

            datetime.now().strftime(
                "%d/%m/%Y"
            ),

            estilos["LegendaOrtho"]
        )
    )

    elementos.append(

        Paragraph(

            "Protótipo acadêmico experimental. "
            "Não destinado ao uso clínico.",

            estilos["LegendaOrtho"]
        )
    )

    elementos.append(PageBreak())

    # ======================================
    # INTRODUCAO
    # ======================================

    adicionar_secao(

        elementos,

        "1. Identificação e objetivo",

        estilos
    )

    adicionar_texto(

        elementos,

        "O Ortho3D é um sistema computacional "
        "de modelagem paramétrica de órteses "
        "que utiliza geometria computacional, "
        "diagramas de Voronoi, triangulação "
        "e visualização tridimensional.",

        estilos
    )

    adicionar_texto(

        elementos,

        "Modelo analisado: "

        + relatorio["nome"],

        estilos
    )

    # ======================================
    # PARAMETROS
    # ======================================

    adicionar_secao(

        elementos,

        "2. Parâmetros de modelagem",

        estilos
    )

    elementos.append(

        criar_tabela(

            tabela_parametros(parametros),

            [10 * cm, 7 * cm],

            estilos
        )
    )

    # ======================================
    # GEOMETRIA
    # ======================================

    adicionar_secao(

        elementos,

        "3. Resultados geométricos",

        estilos
    )

    elementos.append(

        criar_tabela(

            tabela_geometria(dados),

            [10 * cm, 7 * cm],

            estilos
        )
    )

    adicionar_imagem(

        elementos,

        imagem_economia,

        "Comparação do volume do modelo "
        "com a geometria de referência.",

        estilos,

        altura_maxima=8 * cm
    )

    # ======================================
    # VALIDACAO
    # ======================================

    adicionar_secao(

        elementos,

        "4. Validação geométrica e topológica",

        estilos
    )

    elementos.append(

        criar_tabela(

            tabela_validacao(validacao),

            [9 * cm, 4 * cm, 4 * cm],

            estilos
        )
    )

    interferencia = validacao.get(
        "interferencia", {}
    )

    adicionar_texto(

        elementos,

        "Interferência entre as metades: "

        + formatar(

            interferencia.get(
                "interferencia"
            )
        ),

        estilos
    )

    adicionar_texto(

        elementos,

        "Verificação completa: "

        + formatar(

            validacao.get(
                "verificacao_completa"
            )
        ),

        estilos
    )

    adicionar_texto(

        elementos,

        "Aprovação geométrica: "

        + formatar(
            relatorio.get("aprovada")
        ),

        estilos
    )

    # ======================================
    # QUALIDADE
    # ======================================

    adicionar_secao(

        elementos,

        "5. Qualidade da triangulação",

        estilos
    )

    adicionar_texto(

        elementos,

        "A qualidade dos triângulos é "
        "avaliada por uma métrica normalizada "
        "entre zero e um. Valores próximos "
        "de um indicam triângulos mais "
        "regulares.",

        estilos
    )

    adicionar_imagem(

        elementos,

        imagem_qualidade,

        "Mapa de qualidade dos triângulos.",

        estilos
    )

    adicionar_imagem(

        elementos,

        imagem_histograma,

        "Distribuição da qualidade "
        "dos triângulos nas duas metades.",

        estilos,

        altura_maxima=8 * cm
    )

    # ======================================
    # FABRICACAO
    # ======================================

    adicionar_fabricacao(

        elementos,

        relatorio.get("fabricacao"),

        estilos
    )

    adicionar_imagem(

        elementos,

        imagem_fabricacao,

        "Visualização da metade selecionada "
        "na preparação para impressão.",

        estilos
    )

    # ======================================
    # CONCLUSAO
    # ======================================

    adicionar_secao(

        elementos,

        "7. Conclusões e limitações",

        estilos
    )

    if relatorio.get("aprovada"):

        conclusao = (

            "O modelo foi aprovado nas "
            "verificações geométricas "
            "implementadas pelo sistema."
        )

    elif not validacao.get(
        "verificacao_completa", False
    ):

        conclusao = (

            "A validação não foi concluída "
            "integralmente. Não é possível "
            "declarar aprovação geométrica."
        )

    else:

        conclusao = (

            "O modelo não foi aprovado "
            "nas verificações geométricas "
            "implementadas."
        )

    adicionar_texto(

        elementos,

        conclusao,

        estilos
    )

    economia = dados.get("economia")

    if economia is not None:

        adicionar_texto(

            elementos,

            "A economia de material calculada "
            "em relação à geometria de "
            "referência foi de "

            + valor_unidade(economia, "%")

            + ".",

            estilos
        )

    adicionar_texto(

        elementos,

        "Os resultados apresentados são "
        "computacionais e experimentais. "
        "Não comprovam resistência mecânica, "
        "biocompatibilidade, conforto, "
        "eficácia terapêutica ou segurança "
        "para utilização em pacientes.",

        estilos
    )

    adicionar_anexos_integrados(
        elementos, relatorio, estilos, imagens_montagem
    )

    documento.build(

        elementos,

        onFirstPage=decorar_pagina,

        onLaterPages=decorar_pagina
    )

    return str(arquivo)


def adicionar_segmentacao(elementos, fabricacao, imagens, estilos):
    """Secao 8: segmentacao, conectores, material, validacao e imagens."""

    adicionar_secao(elementos, "8. Segmentação e uniões", estilos)

    for indice in (1, 2):
        metade = fabricacao.get(f"metade_{indice}") or {}
        resumo = metade.get("resumo")
        adicionar_secao(elementos, f"Metade {indice}", estilos)

        if not resumo:
            adicionar_texto(
                elementos,
                "Dados indisponíveis: a preparação desta metade não foi "
                "concluída.",
                estilos
            )
            continue

        conectores = resumo["conectores"]
        linhas = [
            ["Indicador", "Resultado"],
            ["Necessita de segmentação",
             formatar(resumo["segmentacao_necessaria"])],
            ["Segmentos gerados", formatar(resumo["quantidade_segmentos"])]
        ]

        if conectores:
            dados = metade["segmentacao"]
            unioes = metade["unioes"]
            linhas += [
                ["Cortes realizados", formatar(dados["quantidade_cortes"])],
                ["Volume conservado nos cortes",
                 formatar(dados["volume_conservado"])],
                ["Tipo de conector", conectores["tipo"].replace(
                    "cilindricos", "cilíndricos")],
                ["Quantidade de pinos", formatar(conectores["quantidade"])],
                ["Pino (diâmetro x comprimento)",
                 f"{formatar(conectores['diametro_pino_mm'])} x "
                 f"{formatar(conectores['comprimento_pino_mm'])} mm"],
                ["Furo (diâmetro x profundidade)",
                 f"{formatar(conectores['diametro_furo_mm'])} x "
                 f"{formatar(conectores['profundidade_furo_mm'])} mm"],
                ["Volume adicional dos pinos", valor_unidade(
                    conectores["volume_adicionado_pinos_cm3"], "cm³", 3)],
                ["Volume removido pelos furos", valor_unidade(
                    conectores["volume_removido_furos_cm3"], "cm³", 3)],
                ["Contatos sem pino",
                 formatar(unioes["contatos_sem_uniao"])],
                ["Todos os segmentos unidos",
                 formatar(unioes["todos_segmentos_unidos"])]
            ]

        linhas.append(
            ["Preparação aprovada", formatar(metade.get("aprovada"))]
        )
        elementos.append(criar_tabela(linhas, [9 * cm, 8 * cm], estilos))
        elementos.append(Spacer(1, 0.3 * cm))

        linhas = [["Material", "Antes", "Depois", "Diferença"]]

        for chave, rotulo, casas in (
            ("volume_cm3", "Volume (cm³)", 3),
            ("massa_g", "Massa (g)", 2),
            ("custo_estimado", "Custo (R$)", 2)
        ):
            antes = resumo["antes"][chave]
            depois = resumo["depois"][chave]
            linhas.append([
                rotulo,
                formatar(antes, casas),
                formatar(depois, casas),
                formatar(round(depois - antes, casas) + 0.0, casas)
            ])

        elementos.append(
            criar_tabela(linhas, [5 * cm, 4 * cm, 4 * cm, 4 * cm], estilos)
        )
        elementos.append(Spacer(1, 0.3 * cm))

        linhas = [["Peça", "Dimensões finais (mm)", "Cabe", "Validação"]]

        for peca in resumo["pecas"]:
            linhas.append([
                peca["nome"],
                formatar(peca["dimensoes_mm"]),
                formatar(peca["cabe_na_impressora"]),
                "Aprovada" if peca["aprovada"] else "Reprovada"
            ])

        elementos.append(criar_tabela(
            linhas, [6 * cm, 6 * cm, 2 * cm, 3 * cm], estilos
        ))

        for chave, legenda in (
            ("montadas", "peças montadas"),
            ("separadas", "peças separadas e pinos")
        ):
            adicionar_imagem(
                elementos,
                imagens.get(indice, {}).get(chave),
                f"Metade {indice}: {legenda}.",
                estilos,
                altura_maxima=9 * cm
            )

    adicionar_texto(
        elementos,
        "Dimensões medidas na orientação de impressão. Massa e custo são "
        "estimativas teóricas. As uniões não comprovam resistência mecânica "
        "da montagem.",
        estilos
    )


def adicionar_anexos_integrados(elementos, relatorio, estilos,
                                imagens_montagem=None):
    fabricacao = relatorio.get("fabricacao") or {}
    elementos.append(PageBreak())
    adicionar_segmentacao(
        elementos, fabricacao, imagens_montagem or {}, estilos
    )
    adicionar_secao(elementos, "9. Resultados científicos", estilos)
    adicionar_texto(elementos, "Conjuntos experimentais independentes do modelo atual. A origem é indicada pela pasta de resultados; não se presume correspondência com a órtese deste relatório.", estilos)
    ciencia = relatorio.get("experimentos_cientificos", {})
    if not ciencia:
        adicionar_texto(elementos, "Nenhuma análise científica disponível nesta sessão.", estilos)
    for chave, dados in ciencia.items():
        adicionar_secao(elementos, chave.capitalize(), estilos)
        adicionar_texto(elementos, "Origem: " + str(dados["pasta"]), estilos)
        for nome, tabela in dados["tabelas"].items():
            if nome == "brutos" or not tabela["linhas"]:
                continue
            adicionar_texto(elementos, nome + " — dados completos nos CSVs de origem.", estilos)
            # Dividir colunas em grupos para manter a largura A4.
            colunas = tabela["colunas"]
            for inicio in range(0, len(colunas), 4):
                indices = list(range(inicio, min(inicio + 4, len(colunas))))
                linhas = [["Linha"] + [colunas[i] for i in indices]]
                for numero, linha in enumerate(tabela["linhas"], 1):
                    linhas.append([numero] + [format(linha[i], ".5g") if isinstance(linha[i], float) else str(linha[i]) if linha[i] is not None else "—" for i in indices])
                elementos.append(criar_tabela(linhas, [1.2 * cm] + [14.8 * cm / len(indices)] * len(indices), estilos))
                elementos.append(Spacer(1, 0.3 * cm))
        for arquivo in dados.get("graficos", []):
            adicionar_imagem(elementos, arquivo, Path(arquivo).stem, estilos)
