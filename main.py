
# pyside6-designer

# Import bibliothèques
import numpy as np
# Import pour Optiland
from optiland.coordinate_system import CoordinateSystem
from optiland.nonsequential import (NSQScene, Spectrum, ExtendedSourceConfig, IrradianceDetectorConfig)
# Import pour l'IHM
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QFile, Qt
from PySide6.QtUiTools import QUiLoader
# Import dossiers .py
from IHM import spectre_xenon, schema_optique, afficher_resultats, afficher_irradiance, initialiser_parametres, initialiser_tableau_miroirs, recuperer_parametres, calcul_spot_diagram, afficher_spot_diagram
from simulation import afficher_spectre_xenon, tracer_rayon
from calculs import ajouter_miroirs
from schema import dessiner_schema_optique
from resultats import calculer_image_systeme, calculer_taille_angulaire_image, calculer_extremites_image, calculer_angle_apparent
import parametres as p


def reinitialiser_parametres(window):
    # Remettre les paramètres par défaut
    initialiser_parametres(window)
    initialiser_tableau_miroirs(window)


### --- FONCTION DE SIMULATION --- ###
def lancer_simulation(window, spectrum):
    # Fenêtre d'attente
    progression = QMessageBox(window)
    progression.setWindowTitle("Simulation")
    progression.setText("Simulation en cours...")
    progression.setStandardButtons(QMessageBox.StandardButton.NoButton)
    progression.setIcon(QMessageBox.Icon.Information)
    progression.setWindowModality(Qt.WindowModality.ApplicationModal)
    progression.show()
    QApplication.processEvents()
    try:
        # --- Récupération des paramètres actuels de l'IHM ---
        valeurs = recuperer_parametres(window)
        source_width = valeurs["source_width"]
        source_height = valeurs["source_height"]
        angle_max = valeurs["angle_max"]
        source_z = valeurs["source_z"]
        nb_positions_source = valeurs["nb_positions_source"]
        nb_rayons = valeurs["nb_rayons"]
        longueur_libre = valeurs["longueur_libre"]
        max_reflexions = valeurs["max_reflexions"]
        epsilon = valeurs["epsilon"]
        miroirs = valeurs["miroirs"]
        detector_x = valeurs["detector_x"]
        detector_z = valeurs["detector_z"]
        detector_width = valeurs["detector_width"]
        detector_height = valeurs["detector_height"]
        pixels_x = valeurs["pixels_x"]
        pixels_y = valeurs["pixels_y"]
        taille_image = valeurs["taille_image_parabolique"]
        position_image = valeurs["position_image_parabolique"]
        D = valeurs["D"]
        z_observateur = miroirs[-1]["z"] + D

        ### --- Création de la scène Optiland --- ###
        scene = NSQScene()
        ### --- Création de la source --- ###
        source_config = ExtendedSourceConfig(spectrum=spectrum, total_flux=1.0, width=source_width, height=source_height, half_angle_deg=angle_max)
        # scene.add_source("Lampe_Xenon", CoordinateSystem(z=angle_max, ry=np.pi), source_config)
        scene.add_source("Lampe_Xenon", CoordinateSystem(z=source_z, ry=np.pi), source_config)
        ### --- Création des miroirs --- ###
        scene = ajouter_miroirs(scene, miroirs)
        ### --- Création du détecteur (écran) --- ###
        detecteur = IrradianceDetectorConfig(width=detector_width, height=detector_height, num_pixels_x=pixels_x, num_pixels_y=pixels_y)
        scene.add_detector("Detecteur", CoordinateSystem(z=detector_z, x=detector_x), detecteur)

        ### --- CALCUL DE L'IRRADIANCE --- ###
        resultat_optiland = scene.trace(num_rays=200_000, max_depth=max_reflexions, seed=42)
        # Récupération des résultats du détecteur
        irradiance = resultat_optiland.detectors["Detecteur"]
        # Création de la figure d'irradiance
        fig_irradiance = irradiance.plot(cmap="Set3")
        ax = fig_irradiance.axes[0]
        ax.set_title("Distribution d'irradiance", fontsize=11)
        ax.set_xlabel("Position X (mm)")
        ax.set_ylabel("Position Y (mm)")
        fig_irradiance.set_size_inches(4, 6)
        fig_irradiance.tight_layout()

        ### --- Schéma optique --- ###
        fig_schema, ax_schema = dessiner_schema_optique(miroirs=miroirs, source_width=source_width, source_z=source_z, detector_x=detector_x, detector_z=detector_z, detector_width=detector_width)

        ### --- Traçage des rayons optiques --- ###
        # Positions de départ des rayons sur la source
        positions_x = np.linspace(-source_width / 2, source_width / 2, nb_positions_source)
        # Angles de départ des rayons
        angles = np.linspace(-angle_max, angle_max, nb_rayons)
        # Initialisation des compteurs
        nombre_rayons = 0
        nombre_reflexions = {miroir["name"]: 0 for miroir in miroirs}
        nombre_detecteur = 0
        nombre_rayons_valides = 0
        # Liste des rayons atteignant le plan d'observation
        rayons_observateur = []
        # Historiques des rayons après chaque miroir
        historiques_par_miroir = {
            miroir["name"]: []
            for miroir in miroirs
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
                        origine=(source_x, source_z),
                        direction=direction,
                        miroirs=miroirs,
                        detector_z=detector_z,
                        detector_x=detector_x,
                        detector_width=detector_width,
                        z_observateur=z_observateur,
                        rayons_observateur=rayons_observateur,
                        impacts_detecteur=impacts_detecteur,
                        longueur_libre=longueur_libre,
                        max_reflexions=max_reflexions,
                        epsilon=epsilon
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
                    if historique_miroirs == [miroir["name"] for miroir in miroirs]:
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
            # Calcul de la taille angulaire approchée
            resultats_angulaires = calculer_taille_angulaire_image(position_image=position_finale, taille_image=taille_finale, position_detecteur=(detector_x, detector_z))
            # Calcul des extrémités de l'image
            extremite_1, extremite_2 = calculer_extremites_image(position_image=position_finale, taille_image=taille_finale, angle_deg=miroirs[-1]["angle_deg"])
            # Calcul de l'angle apparent géométrique
            angle_rad, angle_deg = calculer_angle_apparent(extremite_1, extremite_2, (detector_x, detector_z))
            texte_angles = (f"Méthode approchée : {resultats_angulaires['angle_deg']:.6f}°\n" 
            f"Méthode géométrique : {angle_deg:.6f}°")
        else:
            texte_angles = "Impossible de calculer l'image finale."
        
        ### --- Affichage IHM --- ###
        # Schéma
        schema_optique(window, "Schema_optique", fig_schema)
        # Taille angulaire
        afficher_resultats(window, "Resultats_calculs", texte_angles)
        # Irradiance
        afficher_irradiance(window, "Irradiance", fig_irradiance)
        # Spot diagrame
        # Récupération du mode choisi dans l'IHM
        mode_spot = window.Spot_mode.currentText()
        # Création du Spot Diagram
        fig_spot = calcul_spot_diagram(impacts_detecteur, detector_width, mode_spot)
        # Affichage dans l'onglet Spot Diagram
        afficher_spot_diagram(window, "Spot_diagram", fig_spot)
        
        print("Simulation terminée !")

    finally:
        progression.close()
        progression.deleteLater()


### --- IHM : Lancement --- ###
app = QApplication([])      # Crée l'application Qt
loader = QUiLoader()        # Crée le chargeur 
ui_file = QFile("IHM.ui")   # Lecture du fichier .ui
if not ui_file.open(QFile.OpenModeFlag.ReadOnly):
    raise RuntimeError("Impossible d'ouvrir IHM.ui")
window = loader.load(ui_file)
ui_file.close()
if window is None:
    raise RuntimeError("Impossible de charger IHM.ui")


### --- Affichage dans l'IHM --- ###
# Paramètres
initialiser_parametres(window)
# Paramètres miroirs
initialiser_tableau_miroirs(window)
# Réccupération des paramètres modifiés dans l'IHM
valeurs = recuperer_parametres(window)
### --- Spectre --- ###
fig_spectre, ax_spectre, wavelengths_um, intensities, weights = afficher_spectre_xenon()
spectre_xenon(window, "Spectre_xenon", fig_spectre)
# Création du spectre pour optiland
spectrum = Spectrum(wavelengths=wavelengths_um, weights=weights)


# Bouton du lancement de la simulation
window.Bouton_lancer.setStyleSheet("""
    QPushButton {
        background-color: #28A745;
        color: white;
        font-weight: bold;
        border-radius: 6px;
        padding: 8px;
    }
    QPushButton:hover {
        background-color: #218838;
    }
    QPushButton:pressed {
        background-color: #1E7E34;
    }
""")
window.Bouton_reinitialiser.setStyleSheet("""
    QPushButton {
        background-color: #6C757D;
        color: white;
        font-weight: bold;
        border-radius: 6px;
        padding: 8px;
    }
    QPushButton:hover {
        background-color: #5A6268;
    }
    QPushButton:pressed {
        background-color: #495057;
    }
""")
window.Bouton_lancer.clicked.connect(lambda: lancer_simulation(window, spectrum))
window.Bouton_reinitialiser.clicked.connect(lambda: reinitialiser_parametres(window))


window.show()
app.exec()