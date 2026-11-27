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
import Parametres as p
from Fonctions_IHM import spectre_xenon, schema_optique
from Fonctions_main import afficher_spectre_xenon, ajouter_miroirs, intersection_miroir, calcul_reflexion, tracer_rayon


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









''' AFFICHAGE DU SYSTÈME OPTIQUE '''
fig_schema, ax_schema = plt.subplots(figsize=(12, 7), constrained_layout=True)
# Détecteur
ax_schema.plot([p.detector_z, p.detector_z], [p.detector_x - p.detector_width / 2, p.detector_x + p.detector_width / 2], color="blue", linewidth=5, label="Détecteur")
# Affichage automatique des miroirs avec leur inclinaison
for miroir in p.miroirs:
    R = miroir["R"]
    z_vertex = miroir["z"]
    x_vertex = miroir.get("x", 0.0)
    aperture = miroir["aperture"]
    alpha = np.radians(miroir.get("angle_deg", 0.0))
    # Vecteur normal
    nx0 = np.sin(alpha)
    nz0 = np.cos(alpha)
    # Vecteur tangent
    tx = np.cos(alpha)
    tz = -np.sin(alpha)
    # Coordonnée locale sur le miroir
    u = np.linspace(-aperture, aperture, 300)
    if miroir["type"] == "parabole":
        sag = u**2 / (2 * R)
        couleur = "black"
    elif miroir["type"] == "sphere":
        sag = R - np.sqrt(R**2 - u**2)
        couleur = "darkorange"
    # Conversion des coordonnées locales en coordonnées globales
    x_profil = x_vertex + u * tx + sag * nx0
    z_profil = z_vertex + u * tz + sag * nz0
    ax_schema.plot(z_profil, x_profil, color=couleur, linewidth=4, label=miroir["name"], zorder=10)
# Source étendue
ax_schema.plot([p.angle_max, p.angle_max], [-p.source_width / 2, p.source_width / 2], color="red", linewidth=5, label="Source étendue", zorder=5)

''' GÉNÉRATION DES RAYONS '''
positions_x = np.linspace(-p.source_width / 2, p.source_width / 2, p.nb_positions_source)
angles = np.linspace(-p.angle_max, p.angle_max, p.nb_rayons)
# Compteurs généraux
nombre_rayons = 0
nombre_reflexions = {miroir["name"]: 0 for miroir in p.miroirs}
nombre_detecteur = 0
rayons_observateur = []
nombre_rayons_valides = 0
rayons_3_reflexions = []
for source_x in positions_x:
    for angle in angles:
        theta = np.radians(angle)
        # Deux directions d'émission
        directions = [(-np.sin(theta), -np.cos(theta)), (np.sin(theta), np.cos(theta))]
        for direction in directions:
            nombre_rayons += 1
            nb_ref, compteur, touche_detecteur, historique, points, directions_ref = tracer_rayon(
                ax_schema,
                origine=(source_x, p.angle_max),
                direction=direction,
                miroirs=p.miroirs,
                detector_z=p.detector_z,
                detector_x=p.detector_x,
                detector_width=p.detector_width,
                z_observateur=p.z_observateur,
                longueur_libre=p.longueur_libre,
                max_reflexions=p.max_reflexions
            )  
            # Vérification du trajet optique complet
            if historique == ["Miroir parabolique", "Miroir convexe", "Miroir concave"]:
                nombre_rayons_valides += 1
                rayons_3_reflexions.append({"source_x": source_x, "points": points, "directions": directions_ref})
            # Mise à jour des compteurs généraux
            for nom in nombre_reflexions:
                nombre_reflexions[nom] += compteur[nom]
            if touche_detecteur:
                nombre_detecteur += 1

# Affichage final, après tous les rayons
resultats_rayons = (
    f"Nombre total de rayons : {nombre_rayons} \n"
    f"Nombre de rayons ayant atteint les trois miroirs : {nombre_rayons_valides} \n"
    f"Compteurs de réflexions : {nombre_reflexions} \n"
    f"Nombre de rayons reçus par le détecteur : {nombre_detecteur}"
)

zone_resultats = window.findChild(QPlainTextEdit, "resultats_rayons")
if zone_resultats is None:
    raise RuntimeError("Widget 'resultats_rayons' introuvable dans le fichier .ui")
zone_resultats.setReadOnly(True)
zone_resultats.setPlainText(resultats_rayons)

''' CALCUL DE LA TAILLE ANGULAIRE APPARENTE '''
if len(rayons_observateur) >= 2:
    # Position de l'observateur sur l'axe du troisième miroir
    x_observateur = p.miroirs[-1]["x"]
    p.z_observateur = p.z_observateur
    # Positions extrêmes des rayons dans le plan d'observation
    x_min = np.min(rayons_observateur)
    x_max = np.max(rayons_observateur)
    # Angles des deux rayons extrêmes vus depuis l'observateur
    theta_min = np.arctan2(x_min - x_observateur, D)
    theta_max = np.arctan2(x_max - x_observateur, D)
    # Taille angulaire en radians
    taille_angulaire_rad = abs(theta_max - theta_min)
    # Largeur du faisceau
    largeur_faisceau = x_max - x_min
    # Conversion
    taille_angulaire_deg = np.degrees(taille_angulaire_rad)
    taille_angulaire_mrad = taille_angulaire_rad * 1000
    texte_resultats = (
        "----- OBSERVATION EN SORTIE DU SYSTÈME -----\n"
        f"Position de l'observateur : X = {x_observateur:.3f} mm\n"
        f"Position de l'observateur : Z = {p.z_observateur:.3f} mm\n"
        f"Distance d'observation : {D:.1f} mm\n"
        f"Position minimale : {x_min:.3f} mm\n"
        f"Position maximale : {x_max:.3f} mm\n"
        f"Largeur du faisceau : {largeur_faisceau:.3f} mm\n"
        f"Taille angulaire : {taille_angulaire_deg:.5f} degrés\n"
        f"Taille angulaire : {taille_angulaire_mrad:.5f} mrad"
    )
else:
    texte_resultats = "Pas assez de rayons atteignent le plan d'observation."

zone_resultats = window.findChild(QPlainTextEdit, "resultats_text")
if zone_resultats is None:
    raise RuntimeError("Widget 'resultats_text' introuvable dans le fichier .ui")
zone_resultats.setReadOnly(True)
zone_resultats.setPlainText(texte_resultats)

''' PRÉSENTATION DU SCHÉMA '''
ax_schema.set_xlabel("Distance Z (mm)")
ax_schema.set_ylabel("Position X (mm)")
ax_schema.set_title("Schéma optique - source étendue et miroirs")
ax_schema.set_xlim(-100, 2000)
ax_schema.set_ylim(-800, 200)
ax_schema.grid(True)
ax_schema.legend()
ax_schema.set_aspect("equal", adjustable="box")

canvas_schema = schema_optique(window, "Schema_optique", fig_schema)
window.show()
app.exec()
