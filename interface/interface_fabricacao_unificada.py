
import json

from pathlib import Path
from datetime import datetime
from copy import deepcopy

import numpy as np
import pyvista as pv

from gerenciamento.gerenciador_opengl import VisualizadorSeguro as QtInteractor

from PySide6.QtCore import (
    Qt,
    QThread,
    Signal
)

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QGroupBox,
    QDoubleSpinBox,
    QComboBox,
    QSpinBox,
    QPushButton,
    QLabel,
    QProgressBar,
    QPlainTextEdit,
    QSplitter,
    QScrollArea,
    QFileDialog,
    QMessageBox,
    QCheckBox
)

from fabricacao.preparacao import (
    analisar_suportes,
    exportar_para_impressao
)
from fabricacao.fluxo import orientar_metade, segmentar_metade


# ==========================================
# CONVERSAO PARA PYVISTA
# ==========================================

from utilitarios import converter_pyvista, converter_json




# ==========================================
# THREAD DE FABRICACAO
# ==========================================

class WorkerFabricacaoUnificada(QThread):

    progresso = Signal(int)

    mensagem = Signal(str)

    resultado = Signal(object)

    erro = Signal(str)

    def __init__(
        self,
        metade_1,
        metade_2,
        configuracao,
        revisao,
        anterior=None
    ):

        super().__init__()

        self.metade_1 = metade_1

        self.metade_2 = metade_2

        self.configuracao = deepcopy(
            configuracao
        )

        self.revisao = revisao

        # Resultado da etapa de orientacao; presente somente quando
        # o processamento e a segmentacao.
        self.anterior = anterior

    def run(self):

        try:

            pecas = []

            relatorios = []

            malhas = [
                self.metade_1,
                self.metade_2
            ]

            for indice, malha in enumerate(
                malhas,
                start=1
            ):

                if self.anterior is None:

                    self.mensagem.emit(
                        f"Orientando metade {indice}..."
                    )

                    modelo, dados = orientar_metade(
                        malha, self.configuracao
                    )

                    conjunto = [] if modelo is None else [{
                        "nome": f"metade_{indice}",
                        "malha": modelo,
                        "dados": dados
                    }]

                elif self.anterior["pecas"][indice - 1]:

                    conjunto = self.anterior["pecas"][indice - 1]

                    dados = self.anterior["relatorios"][indice - 1]

                else:

                    conjunto, dados = segmentar_metade(
                        malha,
                        indice,
                        self.configuracao,
                        callback=self.mensagem.emit
                    )

                pecas.append(conjunto)

                relatorios.append(dados)

                self.progresso.emit(
                    indice
                )

            self.resultado.emit({

                "pecas": pecas,

                "relatorios": relatorios,

                "configuracao": self.configuracao,

                "revisao": self.revisao
            })

        except Exception as erro:

            self.erro.emit(str(erro))


# ==========================================
# INTERFACE DE FABRICACAO
# ==========================================

class InterfaceFabricacaoUnificada(QWidget):

    def __init__(self, gerenciador):

        super().__init__()

        self.gerenciador = gerenciador

        self.worker = None

        self.resultado = None

        self.controles = []

        self.criar_interface()

        self.gerenciador.modelo_atualizado.connect(
            self.modelo_alterado
        )

        self.gerenciador.modelo_invalidado.connect(
            self.modelo_alterado
        )

        self.modelo_alterado()
        self.alterar_metodo()

    # ======================================
    # CAMPOS NUMERICOS
    # ======================================

    def campo_decimal(
        self,
        valor,
        minimo,
        maximo,
        passo=1,
        sufixo=""
    ):

        campo = QDoubleSpinBox()

        campo.setDecimals(2)

        campo.setRange(
            minimo,
            maximo
        )

        campo.setSingleStep(passo)

        campo.setValue(valor)

        campo.setSuffix(sufixo)

        campo.valueChanged.connect(
            self.invalidar
        )

        self.controles.append(campo)

        return campo

    # ======================================
    # CONSTRUCAO DA INTERFACE
    # ======================================

    def criar_interface(self):

        layout = QVBoxLayout(self)

        titulo = QLabel(
            "Preparacao para fabricacao aditiva"
        )

        titulo.setStyleSheet(
            "font-size: 22px;"
            "font-weight: bold;"
        )

        layout.addWidget(titulo)

        self.status = QLabel(
            "Gere um modelo na aba Modelagem."
        )

        self.status.setWordWrap(True)

        layout.addWidget(self.status)

        painel = QSplitter(Qt.Horizontal)

        # ==================================
        # PAINEL ESQUERDO
        # ==================================

        esquerda = QWidget()

        layout_esquerda = QVBoxLayout(
            esquerda
        )

        grupo_impressora = QGroupBox(
            "1. Dimensoes da impressora"
        )

        formulario = QFormLayout(
            grupo_impressora
        )

        self.mesa_x = self.campo_decimal(
            220, 50, 1000, 10, " mm"
        )

        self.mesa_y = self.campo_decimal(
            220, 50, 1000, 10, " mm"
        )

        self.mesa_z = self.campo_decimal(
            250, 50, 1000, 10, " mm"
        )

        formulario.addRow(
            "Largura X:",
            self.mesa_x
        )

        formulario.addRow(
            "Profundidade Y:",
            self.mesa_y
        )

        formulario.addRow(
            "Altura Z:",
            self.mesa_z
        )

        layout_esquerda.addWidget(
            grupo_impressora
        )

        self.margem = self.campo_decimal(2, 0, 20, 0.5, " mm")
        formulario.addRow("Margem:", self.margem)

        # ==================================
        # 2. MATERIAL
        # ==================================

        grupo_material = QGroupBox("2. Material")
        form_material = QFormLayout(grupo_material)
        self.diametro_filamento = self.campo_decimal(
            1.75, 0.5, 4, 0.1, " mm"
        )
        self.preco_kg = self.campo_decimal(100, 0, 10000, 10, " R$/kg")
        self.material = QLabel("Material definido na modelagem.")
        form_material.addRow("Diametro do filamento:",
                             self.diametro_filamento)
        form_material.addRow("Preco do filamento:", self.preco_kg)
        form_material.addRow("Densidade:", self.material)
        layout_esquerda.addWidget(grupo_material)

        # ==================================
        # 3. ORIENTACAO
        # ==================================

        grupo_otimizacao = QGroupBox("3. Otimizacao de orientacao")
        form = QFormLayout(grupo_otimizacao)
        self.metodo = QComboBox()
        for texto, valor in [("Sem otimizacao", "original"),
                             ("Otimizacao rapida", "rapido"),
                             ("Otimizacao avancada", "avancado")]:
            self.metodo.addItem(texto, valor)
        self.metodo.setCurrentIndex(2)
        self.passo_global = QComboBox()
        for passo in (60, 30, 15):
            self.passo_global.addItem(f"{passo} graus", passo)
        self.passo_global.setCurrentIndex(1)
        self.controles.extend([self.metodo, self.passo_global])
        self.angulo_limite = self.campo_decimal(45, 1, 89, 5, " graus")
        self.peso_suporte = self.campo_decimal(80, 0, 100, 5, " %")
        self.label_peso_altura = QLabel("20%")
        form.addRow("Metodo:", self.metodo)
        form.addRow("Passo angular:", self.passo_global)
        form.addRow("Angulo limite:", self.angulo_limite)
        form.addRow("Peso dos suportes:", self.peso_suporte)
        form.addRow("Peso da altura:", self.label_peso_altura)
        self.metodo.currentIndexChanged.connect(self.alterar_metodo)
        self.metodo.currentIndexChanged.connect(self.invalidar)
        self.passo_global.currentIndexChanged.connect(self.invalidar)
        self.peso_suporte.valueChanged.connect(self.atualizar_pesos)
        self.botao_preparar = QPushButton("Otimizar orientacao")
        self.botao_preparar.clicked.connect(self.preparar)
        form.addRow(self.botao_preparar)
        layout_esquerda.addWidget(grupo_otimizacao)

        # ==================================
        # 4. VERIFICACAO DIMENSIONAL
        # ==================================

        self.verificacao = self.criar_etapa(
            layout_esquerda, "4. Compatibilidade dimensional"
        )

        # ==================================
        # 5. SEGMENTACAO  /  6. UNIOES
        # ==================================

        self.grupo_segmentacao = QGroupBox(
            "5. Segmentacao (somente se a peca nao couber)"
        )
        form_seg = QFormLayout(self.grupo_segmentacao)
        self.max_segmentos = QSpinBox()
        self.max_segmentos.setRange(2, 32)
        self.max_segmentos.setValue(12)
        self.max_segmentos.valueChanged.connect(self.invalidar)
        self.passo_segmentacao = QComboBox()
        self.passo_segmentacao.addItem("Rapida - 60 graus", 60)
        self.passo_segmentacao.addItem("Equilibrada - 30 graus", 30)
        self.passo_segmentacao.currentIndexChanged.connect(self.invalidar)
        self.controles.extend([self.max_segmentos, self.passo_segmentacao])
        form_seg.addRow("Max. segmentos:", self.max_segmentos)
        form_seg.addRow("Busca angular:", self.passo_segmentacao)
        layout_esquerda.addWidget(self.grupo_segmentacao)

        self.grupo_unioes = QGroupBox("6. Unioes entre segmentos")
        form_uniao = QFormLayout(self.grupo_unioes)
        self.diametro_pino = self.campo_decimal(1.0, 0.8, 6, 0.1, " mm")
        self.comprimento_pino = self.campo_decimal(6, 2, 20, 1, " mm")
        self.folga_pino = self.campo_decimal(0.15, 0.05, 1, 0.05, " mm")
        self.parede_pino = self.campo_decimal(0.4, 0.2, 3, 0.1, " mm")
        form_uniao.addRow("Diametro do pino:", self.diametro_pino)
        form_uniao.addRow("Comprimento do pino:", self.comprimento_pino)
        form_uniao.addRow("Folga do furo:", self.folga_pino)
        form_uniao.addRow("Parede minima:", self.parede_pino)
        self.botao_segmentar = QPushButton("Segmentar e gerar unioes")
        self.botao_segmentar.clicked.connect(self.segmentar)
        self.botao_segmentar.setEnabled(False)
        form_uniao.addRow(self.botao_segmentar)
        layout_esquerda.addWidget(self.grupo_unioes)

        self.progresso = QProgressBar()
        self.progresso.setRange(0, 2)
        self.progresso.setValue(0)
        layout_esquerda.addWidget(self.progresso)

        # ==================================
        # 7. VALIDACAO  /  8. EXPORTACAO
        # ==================================

        self.validacao_pecas = self.criar_etapa(
            layout_esquerda, "7. Validacao das pecas"
        )

        grupo_exportacao = QGroupBox("8. Exportacao STL")
        layout_exportacao = QVBoxLayout(grupo_exportacao)
        self.botao_exportar = QPushButton("Exportar STL para impressao")
        self.botao_exportar.clicked.connect(self.exportar)
        self.botao_exportar.setEnabled(False)
        layout_exportacao.addWidget(self.botao_exportar)
        self.botao_original = QPushButton("Exportar STL original")
        self.botao_original.setEnabled(False)
        self.botao_original.clicked.connect(self.exportar_original)
        layout_exportacao.addWidget(self.botao_original)
        layout_esquerda.addWidget(grupo_exportacao)

        # ==================================
        # INFORMACOES
        # ==================================

        self.informacoes = QPlainTextEdit()

        self.informacoes.setReadOnly(True)

        self.informacoes.setMinimumHeight(250)

        layout_esquerda.addWidget(
            self.informacoes
        )

        scroll = QScrollArea()

        scroll.setWidgetResizable(True)

        scroll.setWidget(esquerda)

        painel.addWidget(scroll)

        # ==================================
        # PAINEL DIREITO
        # ==================================

        direita = QWidget()

        layout_direita = QVBoxLayout(
            direita
        )

        controles = QHBoxLayout()

        self.modo = QComboBox()

        self.modo.addItems([

            "Metade 1",

            "Metade 2"
        ])

        self.modo.setMinimumWidth(260)

        self.modo.currentIndexChanged.connect(
            self.visualizar
        )

        controles.addWidget(
            self.modo
        )

        self.mostrar_suportes = QCheckBox(
            "Destacar regioes criticas"
        )

        self.mostrar_suportes.setChecked(True)

        self.mostrar_suportes.toggled.connect(
            self.visualizar
        )

        controles.addWidget(
            self.mostrar_suportes
        )

        botao_camera = QPushButton(
            "Restaurar camera"
        )

        botao_camera.clicked.connect(
            self.restaurar_camera
        )

        controles.addWidget(
            botao_camera
        )

        layout_direita.addLayout(
            controles
        )

        self.plotter = QtInteractor(
            direita
        )

        layout_direita.addWidget(
            self.plotter.interactor
        )

        painel.addWidget(direita)

        painel.setSizes([450, 950])

        layout.addWidget(painel, 1)

    def criar_etapa(self, layout, titulo):

        grupo = QGroupBox(titulo)
        rotulo = QLabel("Aguardando processamento.")
        rotulo.setWordWrap(True)
        QVBoxLayout(grupo).addWidget(rotulo)
        layout.addWidget(grupo)

        return rotulo

    # ======================================
    # CONFIGURACOES
    # ======================================

    def alterar_metodo(self, *_):
        metodo = self.metodo.currentData()
        self.passo_global.setEnabled(metodo == "avancado" and not self.ocupado())
        self.peso_suporte.setEnabled(metodo != "original" and not self.ocupado())

    def atualizar_pesos(self, *_):
        self.label_peso_altura.setText(f"{100 - self.peso_suporte.value():.0f}%")

    def obter_configuracao(self):

        if not self.gerenciador.disponivel():

            raise ValueError(
                "Modelo indisponivel."
            )

        densidade = float(

            self.gerenciador.dados.get(
                "densidade",
                1.24
            )
        )

        return {
            "metodo": self.metodo.currentData(),
            "passo_global": int(self.passo_global.currentData()),
            "peso_suporte": self.peso_suporte.value() / 100,
            "margem": self.margem.value(),

            "mesa": (

                self.mesa_x.value(),

                self.mesa_y.value(),

                self.mesa_z.value()
            ),

            "angulo_limite": (
                self.angulo_limite.value()
            ),

            "densidade": densidade,

            "diametro_filamento": (
                self.diametro_filamento.value()
            ),

            "preco_kg": (
                self.preco_kg.value()
            ),

            "max_segmentos": self.max_segmentos.value(),
            "passo_segmentacao": int(
                self.passo_segmentacao.currentData()
            ),
            "diametro_pino": self.diametro_pino.value(),
            "comprimento_pino": self.comprimento_pino.value(),
            "folga_pino": self.folga_pino.value(),
            "parede_pino": self.parede_pino.value()
        }

    # ======================================
    # CONTROLE DE ESTADO
    # ======================================

    def ocupado(self):

        return bool(

            self.worker is not None

            and self.worker.isRunning()
        )

    def modelo_alterado(self):

        self.invalidar()

        disponivel = (
            self.gerenciador.disponivel()
        )

        if disponivel:

            densidade = (
                self.gerenciador.dados.get(
                    "densidade",
                    1.24
                )
            )

            self.material.setText(

                f"{densidade:.2f} g/cm3"
            )

        else:

            self.material.setText(
                "Nao definido"
            )

        self.botao_original.setEnabled(self.gerenciador.aprovado())

        self.botao_preparar.setEnabled(

            self.gerenciador.aprovado()

            and not self.ocupado()
        )

    def invalidar(self, *_):

        self.resultado = None

        self.botao_exportar.setEnabled(False)

        self.botao_segmentar.setEnabled(False)

        self.verificacao.setText("Aguardando processamento.")

        self.validacao_pecas.setText("Aguardando processamento.")

        self.informacoes.clear()

        self.plotter.clear()

        self.gerenciador.invalidar_fabricacao()

        if not self.ocupado():

            self.progresso.setValue(0)

        if not self.gerenciador.disponivel():

            self.status.setText(

                "Gere um modelo atualizado "
                "na aba Modelagem."
            )

        elif not self.gerenciador.aprovado():

            self.status.setText(

                "Modelo nao aprovado ou "
                "validacao incompleta."
            )

        else:

            self.status.setText(

                "Modelo disponivel. "
                "Configure a impressora."
            )

    def resultado_atual(self):

        if self.resultado is None:

            return False

        if not self.gerenciador.aprovado():

            return False

        if self.resultado["revisao"] != (
            self.gerenciador.revisao
        ):

            return False

        return (

            self.resultado["configuracao"]

            == self.obter_configuracao()
        )

    def resultado_aprovado(self):
        if not self.resultado_atual():
            return False
        return all(
            r.get("aprovada", False)
            and r.get("volume_preservado", False)
            and r.get("validacao", {}).get("aprovada", False)
            for r in self.resultado["relatorios"]
        )

    # ======================================
    # INICIAR PROCESSAMENTO
    # ======================================

    def precisa_segmentar(self):

        return bool(
            self.resultado_atual()
            and not all(self.resultado["pecas"])
        )

    def preparar(self):

        if self.ocupado():

            return

        if not self.gerenciador.aprovado():

            QMessageBox.warning(

                self,

                "Modelo indisponivel",

                "A geometria precisa passar "
                "pela validacao completa."
            )

            return

        self.invalidar()

        self.iniciar_processamento()

    def segmentar(self):

        if self.ocupado() or not self.precisa_segmentar():

            return

        self.iniciar_processamento(self.resultado)

    def iniciar_processamento(self, anterior=None):

        metade_1, metade_2 = (
            self.gerenciador.obter_malhas()
        )

        configuracao = (
            self.obter_configuracao()
        )

        revisao = self.gerenciador.revisao

        self.botao_preparar.setEnabled(False)

        self.botao_exportar.setEnabled(False)

        self.botao_segmentar.setEnabled(False)

        for controle in self.controles:

            controle.setEnabled(False)

        self.progresso.setValue(0)

        self.worker = WorkerFabricacaoUnificada(

            metade_1,

            metade_2,

            configuracao,

            revisao,

            anterior
        )

        self.worker.progresso.connect(
            self.progresso.setValue
        )

        self.worker.mensagem.connect(
            self.status.setText
        )

        self.worker.resultado.connect(
            self.concluido
        )

        self.worker.erro.connect(
            self.tratar_erro
        )

        self.worker.finished.connect(
            self.liberar_interface
        )

        self.worker.start()

    # ======================================
    # RESULTADO DO PROCESSAMENTO
    # ======================================

    def concluido(self, resultado):

        if (

            resultado["revisao"]

            != self.gerenciador.revisao
        ):

            self.status.setText(

                "Resultado descartado: "
                "o modelo foi alterado."
            )

            return

        if not self.gerenciador.aprovado():

            return

        if resultado["configuracao"] != self.obter_configuracao():
            self.status.setText("Resultado descartado: configuracao alterada.")
            return

        self.resultado = resultado

        relatorios = resultado["relatorios"]

        resumo = {

            "configuracao": (
                resultado["configuracao"]
            ),

            "metade_1": relatorios[0],

            "metade_2": relatorios[1],

            "aprovada": self.resultado_aprovado()
        }

        self.gerenciador.definir_fabricacao(

            resumo,

            resultado["revisao"]
        )

        self.atualizar_etapas()

        self.atualizar_modos()

        self.atualizar_informacoes()

        self.visualizar()

        self.restaurar_camera()

        aprovada = self.resultado_aprovado()

        self.botao_exportar.setEnabled(
            aprovada
        )

        if aprovada:

            self.status.setText(
                "Preparacao geometrica concluida."
            )

        elif self.precisa_segmentar():

            self.status.setText(
                "Ha peca que nao cabe na impressora. "
                "Execute a segmentacao (etapas 5 e 6)."
            )

        else:

            self.status.setText(
                "Preparacao concluida com restricoes. "
                "Consulte a etapa 7."
            )

    def atualizar_etapas(self):

        verificacao, validacao = [], []

        for indice, (pecas, relatorio) in enumerate(
            zip(self.resultado["pecas"], self.resultado["relatorios"]), 1
        ):

            if not pecas:
                verificacao.append(
                    f"Metade {indice}: NAO cabe em nenhuma orientacao."
                )
                validacao.append(
                    f"Metade {indice}: aguardando segmentacao."
                )
                continue

            if not relatorio.get("segmentada"):
                verificacao.append(
                    f"Metade {indice}: cabe na impressora, sem cortes."
                )
                estado = "aprovada" if relatorio["aprovada"] else "REPROVADA"
                validacao.append(f"Metade {indice}: {estado}.")
                continue

            unioes = relatorio["unioes"]
            quantidade = relatorio["segmentacao"]["quantidade_segmentos"]
            reprovadas = [
                p["nome"] for p in pecas if not p["dados"]["aprovada"]
            ]
            verificacao.append(
                f"Metade {indice}: segmentada em {quantidade} parte(s), "
                f"{unioes['quantidade_pinos']} pino(s)."
            )

            if relatorio["aprovada"]:
                texto = "aprovada"
                if unioes["contatos_sem_uniao"]:
                    texto += (
                        f" ({unioes['contatos_sem_uniao']} contato(s) "
                        "sem pino)"
                    )
            elif reprovadas:
                texto = "REPROVADA: " + ", ".join(reprovadas)
            elif not unioes["todos_segmentos_unidos"]:
                texto = (
                    "REPROVADA: ha segmento sem uniao. Reduza o diametro, "
                    "o comprimento ou a parede minima do pino"
                )
            else:
                texto = "REPROVADA na validacao geometrica"

            validacao.append(f"Metade {indice}: {texto}.")

        self.verificacao.setText("\n".join(verificacao))
        self.validacao_pecas.setText("\n".join(validacao))

    def atualizar_modos(self):

        self.modo.blockSignals(True)
        self.modo.clear()

        for indice, pecas in enumerate(self.resultado["pecas"], 1):

            for posicao, peca in enumerate(pecas):
                self.modo.addItem(peca["nome"], (indice - 1, posicao))

            if any("montagem" in p for p in pecas):
                self.modo.addItem(
                    f"Metade {indice}: vista explodida", (indice - 1, None)
                )

        self.modo.blockSignals(False)

    # ======================================
    # INFORMACOES DE FABRICACAO
    # ======================================

    def atualizar_informacoes(self):

        if not self.resultado_atual():

            return

        linhas = [

            "RELATORIO DE FABRICACAO",

            "=" * 45,

            self.gerenciador.obter_nome(),

            ""
        ]

        massa_total = 0

        custo_total = 0

        filamento_total = 0

        for indice, relatorio in enumerate(

            self.resultado["relatorios"],

            start=1
        ):

            pecas = self.resultado["pecas"][indice - 1]

            filamento = relatorio.get(
                "filamento", {}
            )

            orientacao = relatorio.get(
                "melhor_orientacao", {}
            )

            massa = float(

                filamento.get(
                    "massa_g", 0
                )
            )

            custo = float(

                filamento.get(
                    "custo_estimado", 0
                )
            )

            comprimento = float(

                filamento.get(
                    "comprimento_filamento_m",
                    0
                )
            )

            massa_total += massa

            custo_total += custo

            filamento_total += comprimento

            linhas.extend([f"METADE {indice}", "-" * 45])

            if not pecas:
                linhas.extend([
                    "Nao cabe na impressora: segmentacao pendente.", ""
                ])
                continue

            for peca in pecas:
                x, y, z = peca["malha"].extents
                linhas.append(
                    f"{peca['nome']}: {x:.2f} x {y:.2f} x {z:.2f} mm"
                )

            linhas.extend([
                f"Massa: {massa:.2f} g",
                f"Filamento: {comprimento:.2f} m",
                f"Custo: R$ {custo:.2f}",
                "Aprovada: " + ("sim" if relatorio["aprovada"] else "nao")
            ])

            if not relatorio.get("segmentada"):
                suportes = analisar_suportes(
                    pecas[0]["malha"],
                    angulo_limite=self.angulo_limite.value()
                )
                linhas.extend([
                    "Superficie critica: "
                    f"{suportes['percentual_critico']:.2f}%",
                    "Metodo: " + str(relatorio.get("metodo", "")),
                    "Orientacao selecionada:",
                    json.dumps(
                        orientacao, indent=2, ensure_ascii=False,
                        default=converter_json
                    )
                ])

            linhas.append("")

        linhas.extend([

            "TOTAIS ESTIMADOS",

            "=" * 45,

            f"Massa total: {massa_total:.2f} g",

            f"Filamento total: {filamento_total:.2f} m",

            f"Custo total: R$ {custo_total:.2f}",

            "",

            "Estimativas geometricas teoricas.",

            "Nao incluem suportes, purga, "

            "perdas ou consumo de energia."
        ])

        self.informacoes.setPlainText(

            "\n".join(linhas)
        )

    # ======================================
    # VISUALIZACAO TRIDIMENSIONAL
    # ======================================

    def visualizar(self, *_):

        if not self.resultado_atual():

            return

        selecao = self.modo.currentData()

        if selecao is None:

            self.plotter.clear()

            return

        metade, posicao = selecao

        if posicao is None:

            self.visualizar_explodida(self.resultado["pecas"][metade])

            return

        modelo = self.resultado["pecas"][metade][posicao]["malha"].copy()

        mesa = self.resultado[
            "configuracao"
        ]["mesa"]

        self.plotter.clear()

        # Centraliza a peca na mesa.
        # Mantem a altura e a orientacao.

        limites = modelo.bounds

        centro_x = (

            limites[0][0]
            + limites[1][0]

        ) / 2

        centro_y = (

            limites[0][1]
            + limites[1][1]

        ) / 2

        modelo.apply_translation([

            mesa[0] / 2 - centro_x,

            mesa[1] / 2 - centro_y,

            -limites[0][2]
        ])

        # Representacao da mesa.

        superficie_mesa = pv.Plane(

            center=(

                mesa[0] / 2,

                mesa[1] / 2,

                -0.1
            ),

            direction=(0, 0, 1),

            i_size=mesa[0],

            j_size=mesa[1],

            i_resolution=10,

            j_resolution=10
        )

        self.plotter.add_mesh(

            superficie_mesa,

            color="gray",

            opacity=0.35,

            show_edges=True
        )

        # Volume disponivel de impressao.

        caixa = pv.Box(

            bounds=(

                0, mesa[0],

                0, mesa[1],

                0, mesa[2]
            )
        )

        self.plotter.add_mesh(

            caixa,

            style="wireframe",

            color="gray",

            opacity=0.25
        )

        superficie = converter_pyvista(
            modelo
        )

        if self.mostrar_suportes.isChecked():

            dados = analisar_suportes(

                modelo,

                angulo_limite=(
                    self.angulo_limite.value()
                )
            )

            mascara = np.asarray(

                dados["mascara"],

                dtype=np.int32
            )

            superficie.cell_data[
                "Regioes criticas"
            ] = mascara

            self.plotter.add_mesh(

                superficie,

                scalars="Regioes criticas",

                cmap=[

                    "#218e98",

                    "#e74c3c"
                ],

                clim=[0, 1],

                show_scalar_bar=False
            )

            self.plotter.add_legend([

                [
                    "Superficie regular",
                    "#218e98"
                ],

                [
                    "Regiao critica",
                    "#e74c3c"
                ]
            ])

        else:

            self.plotter.add_mesh(

                superficie,

                color="#218e98"
            )

        self.plotter.add_axes()

        self.plotter.show_grid()

        self.plotter.reset_camera()

        self.plotter.render()

    def visualizar_explodida(self, pecas):

        montagem = [p["montagem"] for p in pecas if "montagem" in p]
        centro = np.mean([m.bounds.mean(axis=0) for m in montagem], axis=0)
        cores = ["#218e98", "#668dc5", "#e4a34d",
                 "#9b72c5", "#d95340", "#68ad79"]

        self.plotter.clear()

        for i, original in enumerate(montagem):
            malha = original.copy()
            direcao = malha.bounds.mean(axis=0) - centro
            norma = np.linalg.norm(direcao)
            if norma > 1e-8:
                malha.apply_translation(20 * direcao / norma)
            self.plotter.add_mesh(
                converter_pyvista(malha), color=cores[i % len(cores)]
            )

        self.plotter.add_axes()
        self.plotter.reset_camera()
        self.plotter.render()

    def restaurar_camera(self):

        self.plotter.view_isometric()

        self.plotter.reset_camera()

    # ======================================
    # EXPORTACAO
    # ======================================

    def exportar_original(self):
        if self.ocupado() or not self.gerenciador.aprovado():
            QMessageBox.warning(self, "Exportacao bloqueada", "Gere e valide o modelo original.")
            return
        pasta = QFileDialog.getExistingDirectory(self, "Selecionar pasta de exportacao")
        if not pasta:
            return
        try:
            for indice, malha in enumerate(self.gerenciador.obter_malhas(), 1):
                arquivo = Path(pasta) / f"{self.gerenciador.tipo}_metade_{indice}.stl"
                with arquivo.open("wb") as destino:
                    malha.export(destino, file_type="stl")
            QMessageBox.information(self, "Exportacao concluida", "As duas metades foram exportadas.")
        except Exception as erro:
            QMessageBox.critical(self, "Erro de exportacao", str(erro))

    def exportar(self):

        if self.ocupado():

            return

        if not self.resultado_aprovado():

            QMessageBox.warning(

                self,

                "Exportacao bloqueada",

                "Prepare e valide o modelo "
                "antes de exportar."
            )

            return

        diretorio = QFileDialog.getExistingDirectory(

            self,

            "Selecionar pasta de exportacao"
        )

        if not diretorio:

            return

        nome_pasta = (

            self.gerenciador.tipo

            + "_"

            + datetime.now().strftime(
                "%Y%m%d_%H%M%S_%f"
            )
        )

        pasta = Path(diretorio) / nome_pasta

        try:

            pasta.mkdir(

                parents=True,

                exist_ok=False
            )

            for conjunto in self.resultado["pecas"]:

                for peca in conjunto:

                    exportar_para_impressao(
                        peca["malha"],
                        peca["dados"],
                        nome=peca["nome"],
                        pasta=str(pasta)
                    )

                    # Posicao de montagem, para conferir o encaixe.
                    if "montagem" in peca:
                        peca["montagem"].export(
                            pasta / f"{peca['nome']}_montagem.stl"
                        )

            relatorio = (
                self.gerenciador.obter_relatorio()
            )

            with open(

                pasta / "relatorio_fabricacao.json",

                "w",

                encoding="utf-8"

            ) as f:

                json.dump(

                    relatorio,

                    f,

                    indent=4,

                    ensure_ascii=False,

                    default=converter_json
                )

            (pasta / "relatorio_fabricacao.txt").write_text(

                self.informacoes.toPlainText(),

                encoding="utf-8"
            )

            QMessageBox.information(

                self,

                "Exportacao concluida",

                f"Arquivos salvos em:\n{pasta}"
            )

        except Exception as erro:

            QMessageBox.critical(

                self,

                "Erro na exportacao",

                str(erro)
            )

    # ======================================
    # FINALIZACAO DA THREAD
    # ======================================

    def tratar_erro(self, mensagem):

        self.status.setText(

            "Erro na preparacao."
        )

        QMessageBox.critical(

            self,

            "Erro de fabricacao",

            mensagem
        )

    def liberar_interface(self):

        for controle in self.controles:

            controle.setEnabled(True)

        if self.worker is not None:

            self.worker.deleteLater()

            self.worker = None

        self.botao_preparar.setEnabled(

            self.gerenciador.aprovado()
        )

        self.botao_exportar.setEnabled(

            self.resultado_aprovado()
        )

        self.botao_segmentar.setEnabled(

            self.precisa_segmentar()
        )


        self.alterar_metodo()
