
# pyside6-designer

# Import bibliothèques
import numpy as np
import matplotlib.pyplot as plt
# Import pour Optiland
from optiland.coordinate_system import CoordinateSystem
from optiland.nonsequential import (NSQScene, Spectrum, ExtendedSourceConfig, IrradianceDetectorConfig)
# Import pour l'IHM
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QFile
from PySide6.QtUiTools import QUiLoader
# Import dossiers .py
import parametres as p
from IHM import spectre_xenon, schema_optique, afficher_resultats, afficher_irradiance, initialiser_parametres, initialiser_tableau_miroirs
from simulation import afficher_spectre_xenon, tracer_rayon
from calculs import ajouter_miroirs
from schema import dessiner_schema_optique
from resultats import calculer_image_systeme, calculer_taille_angulaire_image, calculer_extremites_image, calculer_angle_apparent 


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
#detecteur = IrradianceDetectorConfig(width=p.detector_width, height=p.detector_width, num_pixels_x=128, num_pixels_y=128)
scene.add_detector("Detecteur", CoordinateSystem(z=p.detector_z, x=p.detector_x), p.detecteur)


### --- Calcul de la distribution d'irradiance avec Optiland --- ###
resultat_optiland = scene.trace(num_rays=200_000, max_depth=p.max_reflexions, seed=42)
# Récupération des résultats du détecteur
irradiance = resultat_optiland.detectors["Detecteur"]
'''
# Informations sur la distribution
print("\n--- DISTRIBUTION D'IRRADIANCE ---")
print("Nombre de rayons détectés :", irradiance.num_rays_hit)
print("Irradiance maximale :", irradiance.irradiance.max(), "W/mm²")
print("Flux total détecté :", irradiance.total_flux, "W")
'''
# Création de la figure d'irradiance
fig_irradiance = irradiance.plot(cmap="hot")
# Modification du titre
fig_irradiance.axes[0].set_title("Distribution d'irradiance", fontsize=11)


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
# Historiques des rayons après chaque miroir
historiques_par_miroir = {
    miroir["name"]: []
    for miroir in p.miroirs
}
rayons_parcours_complet = []
impacts_detecteur = []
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
                rayons_observateur=rayons_observateur,
                impacts_detecteur=impacts_detecteur
            )
            # Enregistrement des positions et directions après réflexion
            for nom, point, direction_ref in zip(historique_miroirs, historique_points, historique_directions):
                historiques_par_miroir[nom].append({"point": point.copy(), "direction": direction_ref.copy(), "source_x": source_x})
            # Comptabilisation des réflexions
            for nom_miroir, nombre in compteur.items():
                nombre_reflexions[nom_miroir] += nombre
            # Comptabilisation des rayons atteignant le détecteur
            if touche_detecteur:
                nombre_detecteur += 1
            # Vérification du parcours optique complet
            if historique_miroirs == ["Miroir parabolique", "Miroir convexe", "Miroir concave"]:
                nombre_rayons_valides += 1
                rayons_parcours_complet.append({
                    "point": historique_points[-1].copy(),
                    "direction": historique_directions[-1].copy(),
                    "source_x": source_x
                })



# Calcul théorique de l'image finale
resultats_image = calculer_image_systeme(p.miroirs, p.position_image_parabolique, p.taille_image_parabolique)
if resultats_image is not None:
    position_finale = resultats_image["position_image_finale"]
    taille_finale = resultats_image["taille_image_finale"]

    # Calcul de la taille angulaire depuis le détecteur
    resultats_angulaires = calculer_taille_angulaire_image(position_image=position_finale, taille_image=taille_finale, position_detecteur=(p.detector_x, p.detector_z))
    # print("\n--- Méthode approchée ---")
    # print(f"Angle : {resultats_angulaires['angle_deg']:.6f} degrés")
extremite_1, extremite_2 = calculer_extremites_image(position_image=resultats_image["position_image_finale"], taille_image=resultats_image["taille_image_finale"], angle_deg=p.miroirs[-1]["angle_deg"])
angle_rad, angle_deg = calculer_angle_apparent(extremite_1, extremite_2, (p.detector_x, p.detector_z))
# print("\n--- Méthode géométrique ---")
# print(f"Angle apparent : {angle_deg:.6f} degrés")


### --- Affichage IHM --- ###
# Schéma
schema_optique(window, "Schema_optique", fig_schema)
# Taille angulaire
texte_angles = (f"Méthode approchée : {resultats_angulaires['angle_deg']:.6f}°\n" f"Méthode géométrique : {angle_deg:.6f}°")
afficher_resultats(window, "Resultats_calculs", texte_angles)
# Irradiance
afficher_irradiance(window, "Irradiance", fig_irradiance)
# Paramètres
initialiser_parametres(window)
# Paramètres miroirs
initialiser_tableau_miroirs(window)


window.show()
app.exec()