

# Import bibliothèques
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT
# Import pour l'IHM
from PySide6.QtWidgets import QVBoxLayout, QHBoxLayout, QWidget, QSizePolicy, QPlainTextEdit, QPushButton, QDoubleSpinBox, QSpinBox, QTableWidget, QTableWidgetItem, QComboBox, QHeaderView
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDoubleSpinBox, QSpinBox
from PySide6.QtWidgets import QFileDialog, QMessageBox
# Import dossiers .py
import parametres as p
from simulation import afficher_spectre_xenon, tracer_rayon
from calculs import ajouter_miroirs
from schema import dessiner_schema_optique
from resultats import calculer_image_systeme, calculer_taille_angulaire_image, calculer_extremites_image, calculer_angle_apparent 
# Import pour Optiland
from optiland.coordinate_system import CoordinateSystem
from optiland.nonsequential import (NSQScene, Spectrum, ExtendedSourceConfig, IrradianceDetectorConfig)


### --- Fonction générale d'affichage des graphiques --- ###
def afficher_graphique(window, nom_widget, figure):
    zone = window.findChild(QWidget, nom_widget)
    if zone is None:
        raise RuntimeError(f"Widget '{nom_widget}' introuvable dans le fichier .ui")
    layout = zone.layout()
    if layout is None:
        layout = QVBoxLayout(zone)
        # Supprimer les anciens graphiques
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()
    layout.setContentsMargins(0, 0, 0, 0)
    # Ajustement automatique des marges de la figure
    #figure.tight_layout()
    # Ajouter le nouveau graphique
    canvas = FigureCanvasQTAgg(figure)
    canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    # Ajouter la barre d'outils (zoom, déplacement, retour initial)
    toolbar = NavigationToolbar2QT(canvas, zone)
    layout.addWidget(toolbar)
    layout.addWidget(canvas)
    canvas.draw()
    return canvas


### --- Affichage du spectre --- ###
def spectre_xenon(window, nom_widget, fig_spectre):
    return afficher_graphique(window, nom_widget, fig_spectre)


# --- Affichage de la distribution d'irradiance --- ###
def afficher_irradiance(window, nom_widget, fig_irradiance):
    return afficher_graphique(window, nom_widget, fig_irradiance)


def calcul_spot_diagram(impacts_detecteur, detector_width, mode="Dispersion horizontale (X)"):
    fig, ax = plt.subplots(figsize=(6, 6))
    if not impacts_detecteur:
        ax.set_title("Aucun impact sur le détecteur")
        return fig
    # Extraction des positions horizontales
    x = np.array([impact["x"] for impact in impacts_detecteur])
    if mode == "Dispersion horizontale (X)":
        # Affichage des impacts
        y = np.zeros(len(x))
        ax.scatter(x, y, s=12, color="blue", alpha=0.6)
        ax.axvline(0, color="red", linestyle="--", label="Axe optique")
        ax.set_title("Dispersion horizontale des impacts")
        ax.set_xlabel("Position X (mm)")
        ax.set_ylabel("Impacts")
        ax.set_xlim(-detector_width / 2, detector_width / 2)
        ax.set_ylim(-1, 1)
        ax.set_yticks([])
        ax.grid(True, axis="x")
        ax.legend()
    elif mode == "Profil des impacts (histogramme)":
        # Histogramme de la position des impacts
        ax.hist(x, bins=30, color="royalblue", edgecolor="black")
        ax.axvline(0, color="red", linestyle="--", label="Axe optique")
        ax.set_title("Profil de répartition des impacts")
        ax.set_xlabel("Position X (mm)")
        ax.set_ylabel("Nombre d'impacts")
        ax.set_xlim(-detector_width / 2, detector_width / 2)
        ax.grid(True, axis="y")
        ax.legend()
    fig.tight_layout()
    return fig

def calcul_spot_diagram_optiland(rayons_spot, detector_x, detector_width, detector_height):
    fig, ax = plt.subplots(figsize=(6, 6))
    # Récupération des impacts individuels
    x = np.asarray(rayons_spot.x)
    y = np.asarray(rayons_spot.y)
    if len(x) == 0:
        ax.set_title("Aucun rayon détecté")
        return fig
    # Passage au repère centré sur le détecteur
    x = x - detector_x
    # Affichage des impacts
    ax.scatter(x, y, s=0.5, color="blue", alpha=0.5)
    ax.set_title("Spot Diagram")
    ax.set_xlabel("Position X (mm)")
    ax.set_ylabel("Position Y (mm)")
    ax.set_xlim(-detector_width / 2, detector_width / 2)
    ax.set_ylim(-detector_height / 2, detector_height / 2)
    ax.set_aspect("equal")
    ax.grid(True)
    fig.set_size_inches(4, 6)
    fig.tight_layout()
    return fig

# --- Affichage du spot diagram --- ###
def afficher_spot_diagram(window, nom_widget, fig_spot):
    afficher_graphique(window, "Spot_diagram", fig_spot)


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


    '''# Layout principal : horizontal
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(5, 5, 5, 5)
    layout.setSpacing(8)'''

    layout = widget.layout()
    if layout is None:
        layout = QVBoxLayout(widget)
    else:
        vider_layout(layout)
    layout.setContentsMargins(5, 5, 5, 5)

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


def enregistrer_schema_optique(window, figure):
    chemin, _ = QFileDialog.getSaveFileName(window, "Enregistrer le schéma optique", "schema_optique.png", "Image PNG (*.png);;Image JPEG (*.jpg);;Fichier PDF (*.pdf)")
    if chemin:
        try:
            figure.savefig(chemin, dpi=300, bbox_inches="tight")
            QMessageBox.information(window, "Enregistrement réussi", "Le schéma optique a été enregistré.")
        except Exception as e:
            QMessageBox.critical(window, "Erreur", f"Impossible d'enregistrer le schéma : {e}")


### --- Affichage des résultats --- ###
def afficher_resultats(window, nom_widget, texte):
    zone = window.findChild(QPlainTextEdit, nom_widget)
    if zone is None:
        raise RuntimeError(f"Widget '{nom_widget}' introuvable dans IHM.ui")
    zone.setReadOnly(True)
    zone.setPlainText(texte)


### --- Remplissage des paramètres automatique dans l'IHM --- ###
def initialiser_parametres(window):
    # Paramètres de la source
    valeurs = {
        "Source_largeur": p.source_width,
        "Source_hauteur": p.source_height,
        "Source_divergence": p.angle_max,
        "Source_position_z": p.source_z,
        "Source_nb_positions": p.nb_positions_source,
        # Paramètres des rayons
        "Rayons_nombre": p.nb_rayons,
        "Rayons_longueur": p.longueur_libre,
        "Rayons_reflexions": p.max_reflexions,
        "Rayons_epsilon": p.epsilon,
        # Paramètres du détecteur
        "Detecteur_x": p.detector_x,
        "Detecteur_z": p.detector_z,
        "Detecteur_largeur": p.detector_width,
        "Detecteur_hauteur": p.detector_width,
        "Detecteur_pixels_x": 128,
        "Detecteur_pixels_y": 128,
        # Paramètres de l'image
        "Image_taille": p.taille_image_parabolique,
        "Image_x": p.position_image_parabolique["x"],
        "Image_z": p.position_image_parabolique["z"],
        "Image_distance_D": p.D,
    }
    # Remplissage automatique des widgets
    for nom_widget, valeur in valeurs.items():
        widget = window.findChild(QDoubleSpinBox, nom_widget)
        if widget is None:
            widget = window.findChild(QSpinBox, nom_widget)
        if widget is None:
            raise RuntimeError(f"Widget '{nom_widget}' introuvable dans l'interface.")
        widget.setValue(valeur)


### --- Remplissage des paramètres des miroirs automatique dans l'IHM --- ###
def initialiser_tableau_miroirs(window):
    # Récupération du tableau dans l'interface
    tableau = window.findChild(QTableWidget, "Tableau_miroirs")
    if tableau is None:
        raise RuntimeError("Tableau_miroirs introuvable dans IHM.ui")
    # En-têtes
    colonnes = [miroir["name"] for miroir in p.miroirs]
    lignes = ["Type", "Position X", "Position Z", "Rayon R", "Ouverture", "Angle (°)", "Réflectance"]
    tableau.setColumnCount(len(p.miroirs))
    tableau.setRowCount(len(lignes))
    tableau.setHorizontalHeaderLabels(colonnes)
    tableau.setVerticalHeaderLabels(lignes)
    # Ajustement automatique des colonnes
    tableau.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    # Remplissage des cellules
    for colonne, miroir in enumerate(p.miroirs):
        # Type de miroir : liste déroulante
        combo_type = QComboBox()
        combo_type.addItems(["parabole", "sphere"])
        combo_type.setCurrentText(miroir["type"])
        tableau.setCellWidget(0, colonne, combo_type)
        # Autres paramètres
        valeurs = [miroir["x"], miroir["z"], miroir["R"], miroir["aperture"], miroir["angle_deg"], miroir["reflectance"]]
        for ligne, valeur in enumerate(valeurs, start=1):
            cellule = QTableWidgetItem(str(valeur))
            tableau.setItem(ligne, colonne, cellule)


### --- Récupération des paramètres modifiés dans l'IHM pour les transmettre au programme de simulation --- ###
def recuperer_parametres(window):
    parametres = {}
    # Paramètres de la source
    parametres["source_width"] = window.Source_largeur.value()
    parametres["source_height"] = window.Source_hauteur.value()
    parametres["angle_max"] = window.Source_divergence.value()
    parametres["source_z"] = window.Source_position_z.value()
    parametres["nb_positions_source"] = int(window.Source_nb_positions.value())
    # Paramètres des rayons
    parametres["nb_rayons"] = int(window.Rayons_nombre.value())
    parametres["longueur_libre"] = window.Rayons_longueur.value()
    parametres["max_reflexions"] = int(window.Rayons_reflexions.value())
    parametres["epsilon"] = window.Rayons_epsilon.value()
    # Paramètres du détecteur
    parametres["detector_x"] = window.Detecteur_x.value()
    parametres["detector_z"] = window.Detecteur_z.value()
    parametres["detector_width"] = window.Detecteur_largeur.value()
    parametres["detector_height"] = window.Detecteur_hauteur.value()
    parametres["pixels_x"] = int(window.Detecteur_pixels_x.value())
    parametres["pixels_y"] = int(window.Detecteur_pixels_y.value())
    # Paramètres de l'image
    parametres["taille_image_parabolique"] = window.Image_taille.value()
    parametres["position_image_parabolique"] = {"x": window.Image_x.value(), "z": window.Image_z.value()}
    parametres["D"] = window.Image_distance_D.value()
    # Paramètres des miroirs
    tableau = window.findChild(QTableWidget, "Tableau_miroirs")
    miroirs = []
    for colonne in range(tableau.columnCount()):
        combo_type = tableau.cellWidget(0, colonne)
        miroir = {
            "name": tableau.horizontalHeaderItem(colonne).text(),
            "type": combo_type.currentText(),
            "x": float(tableau.item(1, colonne).text()),
            "z": float(tableau.item(2, colonne).text()),
            "R": float(tableau.item(3, colonne).text()),
            "aperture": float(tableau.item(4, colonne).text()),
            "angle_deg": float(tableau.item(5, colonne).text()),
            "reflectance": float(tableau.item(6, colonne).text())
        }
        miroirs.append(miroir)
    parametres["miroirs"] = miroirs
    return parametres


def vider_layout(layout):
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()
        elif item.layout() is not None:
            vider_layout(item.layout())

