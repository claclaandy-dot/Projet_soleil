

# Import pour l'IHM
from PySide6.QtWidgets import QVBoxLayout, QWidget, QSizePolicy, QPlainTextEdit
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg


### --- Fonction générale d'affichage des graphiques --- ###
def afficher_graphique(window, nom_widget, figure):
    zone = window.findChild(QWidget, nom_widget)
    if zone is None:
        raise RuntimeError(f"Widget '{nom_widget}' introuvable dans le fichier .ui")
    layout = zone.layout()
    if layout is None:
        layout = QVBoxLayout(zone)
    layout.setContentsMargins(0, 0, 0, 0)
    canvas = FigureCanvasQTAgg(figure)
    canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    layout.addWidget(canvas)
    canvas.draw()
    return canvas


### --- Affichage du spectre --- ###
def spectre_xenon(window, nom_widget, fig_spectre):
    return afficher_graphique(window, nom_widget, fig_spectre)


### --- Affichage du schéma optique --- ###
def schema_optique(window, nom_widget, fig_schema):
    return afficher_graphique(window, nom_widget, fig_schema)


### --- Affichage des résultats --- ###
def afficher_resultats(window, nom_widget, texte):
    zone = window.findChild(QPlainTextEdit, nom_widget)
    if zone is None:
        raise RuntimeError(f"Widget '{nom_widget}' introuvable dans IHM.ui")
    zone.setReadOnly(True)
    zone.setPlainText(texte)
