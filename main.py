
# pyside6-designer

# Import bibliothèques
import numpy as np
import matplotlib.pyplot as plt
# Import pour Optiland
from optiland.coordinate_system import CoordinateSystem
from optiland.nonsequential import (NSQScene, Spectrum, ExtendedSourceConfig, IrradianceDetectorConfig, MirrorConfig)
# Import pour l'IHM
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget, QSizePolicy, QPlainTextEdit
from PySide6.QtCore import QFile
from PySide6.QtUiTools import QUiLoader
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
# Import dossiers .py
import parametres as p
from IHM import spectre_xenon, schema_optique
from simulation import afficher_spectre_xenon, tracer_rayon
from calculs import ajouter_miroirs, intersection_miroir, calcul_reflexion
from schema import dessiner_schema_optique
from resultats import calculer_taille_angulaire, formater_resultats_rayons, formater_resultats_observation, afficher_resultats


### --- IHM --- ###
app = QApplication([])      # Crée l'application Qt
loader = QUiLoader()        # Crée le chargeur 
ui_file = QFile("IHM.ui")   # Lecture du fichier .ui
if not ui_file.open(QFile.OpenModeFlag.ReadOnly):
    raise RuntimeError("Impossible d'ouvrir IHM.ui")
window = loader.load(ui_file)
ui_file.close()
if window is None:
    raise RuntimeError("Impossible de charger IHM.ui")


### --- Spectre --- ###
fig_spectre, ax_spectre, wavelengths_um, intensities, weights = afficher_spectre_xenon()
spectre_xenon(window, "Spectre_xenon", fig_spectre)
# Création du spectre pour optiland
spectrum = Spectrum(wavelengths=wavelengths_um, weights=weights)
 

### --- Création de la scène Optiland --- ###
scene = NSQScene()


### --- Création de la source --- ###
source_config = ExtendedSourceConfig(spectrum=spectrum, total_flux=1.0, width=p.source_width, height=p.source_height, half_angle_deg=p.angle_max)
scene.add_source("Lampe_Xenon", CoordinateSystem(z=p.angle_max, ry=np.pi), source_config)


### --- Création des miroirs --- ###
scene = ajouter_miroirs(scene, p.miroirs)


### --- Création du détecteur (écran) --- ###
detecteur = IrradianceDetectorConfig(width=p.detector_width, height=p.detector_width, num_pixels_x=128, num_pixels_y=128)
scene.add_detector("Detecteur", CoordinateSystem(z=p.detector_z, x=p.detector_x), detecteur)


### --- Schéma optique --- ###
fig_schema, ax_schema = dessiner_schema_optique()


### --- Traçage des rayons optiques --- ###
# Positions de départ des rayons sur la source
positions_x = np.linspace(-p.source_width / 2, p.source_width / 2, p.nb_positions_source)
# Angles de départ des rayons
angles = np.linspace(-p.angle_max, p.angle_max, p.nb_rayons)
# Initialisation des compteurs
nombre_rayons = 0
nombre_reflexions = {miroir["name"]: 0 for miroir in p.miroirs}
nombre_detecteur = 0
nombre_rayons_valides = 0
# Liste des rayons atteignant le plan d'observation
rayons_observateur = []
# Traçage de chaque rayon
for source_x in positions_x:
    for angle in angles:
        theta = np.radians(angle)
        # Deux directions possibles
        directions = [(-np.sin(theta), -np.cos(theta)), (np.sin(theta), np.cos(theta))]
        for direction in directions:
            nombre_rayons += 1
            # Traçage du rayon
            (nb_reflexions, compteur, touche_detecteur, historique_miroirs, historique_points, historique_directions) = tracer_rayon(
                ax=ax_schema,
                origine=(source_x, p.source_z),
                direction=direction,
                miroirs=p.miroirs,
                detector_z=p.detector_z,
                detector_x=p.detector_x,
                detector_width=p.detector_width,
                z_observateur=p.z_observateur,
                rayons_observateur=rayons_observateur
            )
            # Comptabilisation des réflexions
            for nom_miroir, nombre in compteur.items():
                nombre_reflexions[nom_miroir] += nombre
            # Comptabilisation des rayons atteignant le détecteur
            if touche_detecteur:
                nombre_detecteur += 1
            # Vérification du parcours optique complet
            if historique_miroirs == ["Miroir parabolique", "Miroir convexe", "Miroir concave"]:
                nombre_rayons_valides += 1


### --- Schéma --- ###
schema_optique(window, "Schema_optique", fig_schema)


### --- Résultats --- ###
texte_rayons = formater_resultats_rayons(nombre_rayons, nombre_rayons_valides, nombre_reflexions, nombre_detecteur)
afficher_resultats(window, "resultats_rayons", texte_rayons)
resultats_observation = calculer_taille_angulaire(rayons_observateur)
texte_observation = formater_resultats_observation(resultats_observation)
afficher_resultats(window, "resultats_text", texte_observation)

window.show()
app.exec()
