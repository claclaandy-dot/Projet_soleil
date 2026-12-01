

# Import pour l'IHM
from PySide6.QtWidgets import QVBoxLayout, QHBoxLayout, QWidget, QSizePolicy, QPlainTextEdit, QPushButton
from PySide6.QtCore import Qt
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
    # Ajustement automatique des marges de la figure
    #figure.tight_layout()
    canvas = FigureCanvasQTAgg(figure)
    canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    layout.addWidget(canvas)
    canvas.draw()
    return canvas


### --- Affichage du spectre --- ###
def spectre_xenon(window, nom_widget, fig_spectre):
    return afficher_graphique(window, nom_widget, fig_spectre)


# --- Affichage de la distribution d'irradiance --- ###
def afficher_irradiance(window, nom_widget, fig_irradiance):
    return afficher_graphique(window, nom_widget, fig_irradiance)

'''
### --- Affichage du schéma optique --- ###
def schema_optique(window, nom_widget, fig_schema):
    return afficher_graphique(window, nom_widget, fig_schema)'''


def schema_optique(window, nom_widget, fig_schema):
    widget = window.findChild(QWidget, nom_widget)
    if widget is None:
        raise RuntimeError(f"Widget {nom_widget} introuvable")
    # Canvas Matplotlib
    canvas = FigureCanvasQTAgg(fig_schema)
    ax = fig_schema.axes[0]
    # Limites initiales
    x_initial = ax.get_xlim()
    y_initial = ax.get_ylim()
    # Boutons
    bouton_plus = QPushButton("+")
    bouton_moins = QPushButton("-")
    bouton_reset = QPushButton("Réinitialiser")
    # Personnalisation
    bouton_plus.setStyleSheet("background-color: #7400AB; color: white; font-size: 18px; font-weight: bold;")
    bouton_moins.setStyleSheet("background-color: #7400AB; color: white; font-size: 18px; font-weight: bold;")
    bouton_reset.setStyleSheet("background-color: #FF0000; color: white; font-weight: bold;")

    # Layout principal : horizontal
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(5, 5, 5, 5)
    layout.setSpacing(8)

    # Schéma optique
    layout.addWidget(canvas, 1)

    # À droite : boutons verticaux
    layout_boutons = QHBoxLayout()
    layout_boutons.setSpacing(8)

    layout_boutons.addStretch()
    layout_boutons.addWidget(bouton_plus)
    layout_boutons.addWidget(bouton_moins)
    layout_boutons.addWidget(bouton_reset)

    # Ajouter les boutons au layout principal
    layout.addLayout(layout_boutons)

    # Largeur des boutons
    bouton_plus.setFixedWidth(50)
    bouton_moins.setFixedWidth(50)
    bouton_reset.setFixedWidth(80)

    # Fonction de zoom
    # Mémorisation de la position de la souris
    position_souris = {"x": None, "y": None}
    # Récupération de la position de la souris
    def memoriser_position(event):
        if event.inaxes == ax:
            position_souris["x"] = event.xdata
            position_souris["y"] = event.ydata
    # Fonction de zoom centrée sur la souris
    def zoom(facteur, x=None, y=None):
        x_min, x_max = ax.get_xlim()
        y_min, y_max = ax.get_ylim()
        # Si aucune position n'est fournie, utiliser la dernière position de la souris
        if x is None or y is None:
            x = position_souris["x"]
            y = position_souris["y"]
        # Si la souris n'est jamais passée sur le graphique
        if x is None or y is None:
            x = (x_min + x_max) / 2
            y = (y_min + y_max) / 2
        largeur = (x_max - x_min) * facteur
        hauteur = (y_max - y_min) * facteur
        rel_x = (x - x_min) / (x_max - x_min)
        rel_y = (y - y_min) / (y_max - y_min)
        ax.set_xlim(x - largeur * rel_x, x + largeur * (1 - rel_x))
        ax.set_ylim(y - hauteur * rel_y, y + hauteur * (1 - rel_y))
        canvas.draw_idle()
    # Mémoriser la position de la souris
    canvas.mpl_connect("motion_notify_event", memoriser_position)
    # Bouton zoom +
    bouton_plus.clicked.connect(lambda checked=False: zoom(0.8))
    # Bouton zoom -
    bouton_moins.clicked.connect(lambda checked=False: zoom(1.25))
    # Zoom à la molette
    def zoom_molette(event):
        if event.inaxes != ax:
            return
        if event.button == "up":
            zoom(0.8, event.xdata, event.ydata)
        elif event.button == "down":
            zoom(1.25, event.xdata, event.ydata)
    canvas.mpl_connect("scroll_event", zoom_molette)
    def reset_zoom(checked=False):
        ax.set_xlim(x_initial)
        ax.set_ylim(y_initial)
        canvas.draw_idle()
    bouton_reset.clicked.connect(reset_zoom)
    return canvas


### --- Affichage des résultats --- ###
def afficher_resultats(window, nom_widget, texte):
    zone = window.findChild(QPlainTextEdit, nom_widget)
    if zone is None:
        raise RuntimeError(f"Widget '{nom_widget}' introuvable dans IHM.ui")
    zone.setReadOnly(True)
    zone.setPlainText(texte)
