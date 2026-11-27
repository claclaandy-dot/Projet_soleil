

# Import bibliothèques
import numpy as np
import parametres as p
# Import pour l'IHM
from PySide6.QtWidgets import QPlainTextEdit


### --- Calcul de la taille angulaire apparente --- ###
def calculer_taille_angulaire(rayons_observateur):
    # Vérification du nombre de rayons
    if len(rayons_observateur) < 2:
        return None
    # Position de l'observateur
    x_observateur = p.miroirs[-1]["x"]
    z_observateur = p.z_observateur
    # Positions extrêmes des rayons
    x_min = np.min(rayons_observateur)
    x_max = np.max(rayons_observateur)
    # Distance entre le sommet du dernier miroir et le plan d'observation
    D = p.z_observateur - p.miroirs[-1]["z"]
    # Angles extrêmes
    theta_min = np.arctan2(x_min - x_observateur, D)
    theta_max = np.arctan2(x_max - x_observateur, D)
    # Taille angulaire
    taille_angulaire_rad = abs(theta_max - theta_min)
    # Largeur du faisceau
    largeur_faisceau = x_max - x_min
    # Conversion des unités
    taille_angulaire_deg = np.degrees(taille_angulaire_rad)
    taille_angulaire_mrad = (taille_angulaire_rad * 1000)
    return {
        "x_observateur": x_observateur,
        "z_observateur": z_observateur,
        "distance": D,
        "x_min": x_min,
        "x_max": x_max,
        "largeur_faisceau": largeur_faisceau,
        "taille_angulaire_rad": taille_angulaire_rad,
        "taille_angulaire_deg": taille_angulaire_deg,
        "taille_angulaire_mrad": taille_angulaire_mrad
    }


### --- Mise en forme des résultats des rayons --- ###
def formater_resultats_rayons(nombre_rayons, nombre_rayons_valides, nombre_reflexions, nombre_detecteur):
    texte = (
        f"----- RESULTATS DES RAYONS -----\n"
        f"  \n"
        f"Nombre total de rayons : {nombre_rayons}\n"
        f"  \n"
        f"Nombre de rayons ayant atteint les trois miroirs : "
        f"{nombre_rayons_valides}\n"
        f"  \n"
        f"Compteurs de réflexions : \n")
    for nom_miroir, nombre in nombre_reflexions.items():
        texte += f"{nom_miroir} : {nombre}\n"
    texte+=(
    f"\nNombre de rayons reçus par le détecteur : "
    f"{nombre_detecteur}")
    return texte


### --- Mise en forme des résultats d'observation --- ###
def formater_resultats_observation(resultats):
    if resultats is None:
        return ("Pas assez de rayons atteignent le plan d'observation.")
    texte = (
        "----- OBSERVATION EN SORTIE DU SYSTÈME -----\n"
        f"  \n"
        f"Position de l'observateur : "
        f"X = {resultats['x_observateur']:.3f} mm\n"
        f"  \n"
        f"Position de l'observateur : "
        f"Z = {resultats['z_observateur']:.3f} mm\n"
        f"  \n"
        f"Distance d'observation : "
        f"{resultats['distance']:.1f} mm\n"
        f"  \n"
        f"Position minimale : "
        f"{resultats['x_min']:.3f} mm\n"
        f"  \n"
        f"Position maximale : "
        f"{resultats['x_max']:.3f} mm\n"
        f"  \n"
        f"Largeur du faisceau : "
        f"{resultats['largeur_faisceau']:.3f} mm\n"
        f"  \n"
        f"Taille angulaire : "
        f"{resultats['taille_angulaire_deg']:.5f} degrés\n"
        f"  \n"
        f"Taille angulaire : "
        f"{resultats['taille_angulaire_mrad']:.5f} mrad"
    )
    return texte


### --- Affichage dans l'interface QT --- ###
def afficher_resultats(window, nom_widget, texte):
    zone = window.findChild(QPlainTextEdit, nom_widget)
    if zone is None:
        raise RuntimeError(f"Widget '{nom_widget}' introuvable dans IHM.ui")
    zone.setReadOnly(True)
    zone.setPlainText(texte)