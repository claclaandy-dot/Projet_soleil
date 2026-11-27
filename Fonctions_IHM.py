# Import pour l'IHM
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget, QSizePolicy, QPlainTextEdit
from PySide6.QtCore import QFile
from PySide6.QtUiTools import QUiLoader
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
# Import dossiers .py
from Fonctions_main import afficher_spectre_xenon

''' Ajout de dans l'IHM '''

def spectre_xenon(window, Spectre_xenon, fig_spectre):
    zone = window.findChild(QWidget, Spectre_xenon)
    if zone is None:
        raise RuntimeError(f"Widget '{Spectre_xenon}' introuvable dans le fichier .ui")
    layout = zone.layout()
    if layout is None:
        layout = QVBoxLayout(zone)
    layout.setContentsMargins(0, 0, 0, 0)
    canvas = FigureCanvasQTAgg(fig_spectre)
    canvas.setSizePolicy( QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    layout.addWidget(canvas)
    canvas.draw()
    return canvas

def schema_optique(window, Schema_optique, fig_schema):
    zone = window.findChild(QWidget, Schema_optique)
    if zone is None:
        raise RuntimeError(f"Widget '{Schema_optique}' introuvable dans le fichier .ui")
    layout = zone.layout()
    if layout is None:
        layout = QVBoxLayout(zone)
    layout.setContentsMargins(0, 0, 0, 0)
    canvas = FigureCanvasQTAgg(fig_schema)
    canvas.setSizePolicy( QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    layout.addWidget(canvas)
    canvas.draw()
    return canvas
