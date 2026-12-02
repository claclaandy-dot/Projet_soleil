

# Import bibliothèques
import numpy as np
# Import pour l'IHM
from PySide6.QtWidgets import QVBoxLayout, QHBoxLayout, QWidget, QSizePolicy, QPlainTextEdit, QPushButton, QDoubleSpinBox, QSpinBox, QTableWidget, QTableWidgetItem, QComboBox, QHeaderView
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDoubleSpinBox, QSpinBox
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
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


def lancer_simulation(window, spectrum):
    # Récupération des paramètres de l'IHM
    valeurs = recuperer_parametres(window)
    # Paramètres de la source
    source_width = valeurs["source_width"]
    source_height = valeurs["source_height"]
    angle_max = valeurs["angle_max"]
    source_z = valeurs["source_z"]
    nb_positions_source = valeurs["nb_positions_source"]
    # Paramètres des rayons
    nb_rayons = valeurs["nb_rayons"]
    longueur_libre = valeurs["longueur_libre"]
    max_reflexions = valeurs["max_reflexions"]
    epsilon = valeurs["epsilon"]
    # Paramètres des miroirs
    miroirs = valeurs["miroirs"]
    # Paramètres du détecteur
    detector_x = valeurs["detector_x"]
    detector_z = valeurs["detector_z"]
    detector_width = valeurs["detector_width"]
    detector_height = valeurs["detector_height"]
    pixels_x = valeurs["pixels_x"]
    pixels_y = valeurs["pixels_y"]
    # Paramètres de l'image
    taille_image = valeurs["taille_image_parabolique"]
    position_image = valeurs["position_image_parabolique"]
    D = valeurs["D"]
    # Position du plan d'observation
    z_observateur = miroirs[-1]["z"] + D

    # Création de la scène Optiland
    scene = NSQScene()
    # Création de la source
    source_config = ExtendedSourceConfig(spectrum=spectrum, total_flux=1.0, width=source_width, height=source_height, half_angle_deg=angle_max)
    scene.add_source("Lampe_Xenon", CoordinateSystem(z=source_z, ry=np.pi), source_config)
    # Ajout des miroirs
    scene = ajouter_miroirs(scene, miroirs)
    # Création du détecteur
    detecteur = IrradianceDetectorConfig(width=detector_width, height=detector_height, num_pixels_x=pixels_x, num_pixels_y=pixels_y)
    scene.add_detector("Detecteur", CoordinateSystem(z=detector_z, x=detector_x), detecteur)
    # Calcul de l'irradiance avec Optiland
    resultat_optiland = scene.trace(num_rays=200_000, max_depth=max_reflexions, seed=42)
    irradiance = resultat_optiland.detectors["Detecteur"]
    fig_irradiance = irradiance.plot(cmap="hot")
    fig_irradiance.axes[0].set_title("Distribution d'irradiance", fontsize=11)

    # Création du schéma optique
    fig_schema, ax_schema = dessiner_schema_optique(miroirs=miroirs, source_width=source_width, source_z=source_z, detector_x=detector_x, detector_z=detector_z, detector_width=detector_width)

    # Traçage des rayons optiques
    positions_x = np.linspace(-source_width / 2, source_width / 2, nb_positions_source)
    angles = np.linspace(-angle_max, angle_max, nb_rayons)
    # Initialisation des compteurs
    nombre_rayons = 0
    nombre_reflexions = {miroir["name"]: 0 for miroir in miroirs}
    nombre_detecteur = 0
    nombre_rayons_valides = 0
    rayons_observateur = []
    historiques_par_miroir = {miroir["name"]: [] for miroir in miroirs}
    rayons_parcours_complet = []
    impacts_detecteur = []

    # Traçage de chaque rayon
    for source_x in positions_x:
        for angle in angles:
            theta = np.radians(angle)
            directions = [(-np.sin(theta), -np.cos(theta)), (np.sin(theta), np.cos(theta))]
            for direction in directions:
                nombre_rayons += 1
                (
                    nb_reflexions,
                    compteur,
                    touche_detecteur,
                    historique_miroirs,
                    historique_points,
                    historique_directions
                ) = tracer_rayon(
                    ax=ax_schema,
                    origine=(source_x, source_z),
                    direction=direction,
                    miroirs=miroirs,
                    detector_z=detector_z,
                    detector_x=detector_x,
                    detector_width=detector_width,
                    z_observateur=z_observateur,
                    longueur_libre=longueur_libre,
                    max_reflexions=max_reflexions,
                    epsilon=epsilon,
                    rayons_observateur=rayons_observateur,
                    impacts_detecteur=impacts_detecteur
                )
                # Historique des réflexions
                for nom, point, direction_ref in zip(
                    historique_miroirs,
                    historique_points,
                    historique_directions
                ):
                    historiques_par_miroir[nom].append({
                        "point": point.copy(),
                        "direction": direction_ref.copy(),
                        "source_x": source_x
                    })
                # Comptabilisation des réflexions
                for nom_miroir, nombre in compteur.items():
                    nombre_reflexions[nom_miroir] += nombre
                # Comptabilisation des impacts
                if touche_detecteur:
                    nombre_detecteur += 1
                # Vérification du parcours complet
                if historique_miroirs == [
                    miroir["name"] for miroir in miroirs
                ]:
                    nombre_rayons_valides += 1
                    rayons_parcours_complet.append({
                        "point": historique_points[-1].copy(),
                        "direction": historique_directions[-1].copy(),
                        "source_x": source_x
                    })

    # Calcul théorique de l'image finale
    resultats_image = calculer_image_systeme(miroirs, position_image, taille_image)
    if resultats_image is not None:
        position_finale = resultats_image["position_image_finale"]
        taille_finale = resultats_image["taille_image_finale"]
        # Méthode approchée
        resultats_angulaires = calculer_taille_angulaire_image(position_image=position_finale, taille_image=taille_finale, position_detecteur=(detector_x, detector_z))
        # Extrémités de l'image
        extremite_1, extremite_2 = calculer_extremites_image(position_image=position_finale, taille_image=taille_finale, angle_deg=miroirs[-1]["angle_deg"])
        # Méthode géométrique
        angle_rad, angle_deg = calculer_angle_apparent(extremite_1, extremite_2, (detector_x, detector_z))
        texte_angles = (f"Méthode approchée : " f"{resultats_angulaires['angle_deg']:.6f}°\n" f"Méthode géométrique : {angle_deg:.6f}°")
    else:
        texte_angles = "Impossible de calculer l'image finale."

    # Affichage des résultats dans l'IHM
    schema_optique(window, "Schema_optique", fig_schema)
    afficher_resultats(window, "Resultats_calculs", texte_angles)
    afficher_irradiance(window, "Irradiance", fig_irradiance)
    print("Simulation terminée !")


def vider_layout(layout):
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()
        elif item.layout() is not None:
            vider_layout(item.layout())

