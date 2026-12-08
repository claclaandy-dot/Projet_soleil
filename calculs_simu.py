

# Import bibliothèques
import numpy as np
import matplotlib.pyplot as plt
import parametres as p

'''
### --- Mise en forme des résultats des rayons --- ###
def formater_resultats_rayons(nombre_rayons, nombre_rayons_valides, nombre_reflexions, nombre_detecteur):
    texte = (
        f"----- RESULTATS DES RAYONS -----\n\n"
        f"Nombre total de rayons : {nombre_rayons}\n\n"
        f" \n"
        f"Nombre de rayons ayant atteint les trois miroirs : "
        f"{nombre_rayons_valides}\n\n"
        f"Compteurs de réflexions : \n\n"
    )
    for nom_miroir, nombre in nombre_reflexions.items():
        texte += f"{nom_miroir} : {nombre}\n\n"
        texte+=(
            f"\nNombre de rayons reçus par le détecteur : "
            f"{nombre_detecteur}")
    return texte


### --- Mise en forme des résultats d'observation --- ###
def formater_resultats_observation(resultats):
    if resultats is None:
        return "Pas assez de rayons atteignent le plan d'observation."
    texte = (
        "----- OBSERVATION EN SORTIE DU SYSTEME -----\n\n"
        f"Position de l'observateur X : "
        f"{resultats['x_observateur']:.3f} mm\n\n"
        f"Position de l'observateur Z : "
        f"{resultats['z_observateur']:.3f} mm\n\n"
        f"Distance d'observation : "
        f"{resultats['distance']:.1f} mm\n\n"
        f"Position minimale : "
        f"{resultats['x_min']:.3f} mm\n\n"
        f"Position maximale : "
        f"{resultats['x_max']:.3f} mm\n\n"
        f"Largeur du faisceau : "
        f"{resultats['largeur_faisceau']:.3f} mm"
        )
    return texte '''



####################################################
# CALCUL TAILLE ANGULAIRE #
####################################################

### --- Calcul de la focale d'un miroir --- ###
def calculer_focale(miroir):
    # Convention :
    # miroir concave : focale positive
    # miroir convexe : focale négative
    R = abs(miroir["R"])
    if miroir["type"] == "parabole":
        return R / 2
    elif miroir["type"] == "sphere":
        if miroir["name"] == "Miroir convexe":
            return -R / 2
        else:
            return R / 2
    else:
        raise ValueError(f"Type de miroir inconnu : {miroir['type']}")


### --- Calcule la position de l'image avec la relation de conjugaison des miroirs --- ###
def calculer_image_miroir(p_objet, focale):
    if np.isclose(p_objet, 0):
        return None
    # Cas où l'objet est au foyer : l'image se trouve à l'infini
    if np.isclose(p_objet, focale):
        return {
            "p_objet": p_objet,
            "p_image": np.inf,
            "grandissement": np.inf,
            "image_infinie": True
        }
    p_image = (focale * p_objet) / (p_objet - focale)
    grandissement = -p_image / p_objet
    return {
        "p_objet": p_objet,
        "p_image": p_image,
        "grandissement": grandissement,
        "image_infinie": False
    }


### --- Convertit la distance image locale en coordonnées globales --- ###
def calculer_position_image(p_image, miroir):
    # p_image : distance algébrique image-miroir (mm)
    # miroir : dictionnaire contenant x, z et angle_deg
    alpha = np.radians(miroir["angle_deg"])
    # Position de référence du miroir
    x_miroir = miroir["x"]
    z_miroir = miroir["z"]
    # Direction de l'axe optique local
    nx = np.sin(alpha)
    nz = np.cos(alpha)
    # Coordonnées globales de l'image
    x_image = x_miroir + p_image * nx
    z_image = z_miroir + p_image * nz
    return x_image, z_image


### --- Calcule les distances objet/image et la position globale de l'image --- ###
def calculer_image_complete(p_objet, miroir, focale):
    resultat = calculer_image_miroir(p_objet, focale)
    if resultat is None:
        return None
    if resultat["image_infinie"]:
        return resultat
    x_image, z_image = calculer_position_image(resultat["p_image"], miroir)
    resultat["x_image"] = x_image
    resultat["z_image"] = z_image
    return resultat


### --- Calcule la distance objet algébrique dans l'axe optique local du miroir --- ###
def calculer_distance_objet(position_objet, miroir):
    alpha = np.radians(miroir["angle_deg"])
    # Axe optique local
    axe = np.array([np.sin(alpha), np.cos(alpha)])
    # Sommet du miroir
    sommet = np.array([miroir["x"], miroir["z"]])
    # Position de l'objet
    objet = np.array(position_objet, dtype=float)
    # Distance algébrique projetée sur l'axe
    p_objet = np.dot(objet - sommet, axe)
    return p_objet


### --- Calcule successivement les images formées par les miroirs convexe et concave --- ###
def calculer_image_systeme(miroirs, position_image_initiale, taille_image_initiale):
    position_image = (position_image_initiale["x"], position_image_initiale["z"])
    taille_image = taille_image_initiale
    resultats = []
    # Le premier miroir a déjà formé l'image initiale
    # On poursuit donc avec les miroirs suivants
    for miroir in miroirs[1:]:
        # Distance objet dans l'axe local du miroir
        p_objet = calculer_distance_objet(position_image, miroir)
        # Focale du miroir
        focale = calculer_focale(miroir)
        # Calcul de la conjugaison
        resultat = calculer_image_complete(p_objet, miroir, focale)
        if resultat is None:
            return None
        if resultat["image_infinie"]:
            return None
        # Mise à jour de la taille de l'image
        grandissement = resultat["grandissement"]
        taille_image *= abs(grandissement)
        # Enregistrement des résultats
        resultat["nom_miroir"] = miroir["name"]
        resultat["taille_image"] = taille_image
        resultats.append(resultat)
        # L'image devient l'objet du miroir suivant
        position_image = (resultat["x_image"], resultat["z_image"])
        '''# Vérification des résultats
        print(f"\n--- {miroir['name']} ---")
        print(f"Distance objet p : {p_objet:.3f} mm")
        print(f"Focale f          : {focale:.3f} mm")
        if resultat is None:
            print("Image impossible à calculer.")
            return None
        print(f"Distance image p' : {resultat['p_image']:.3f} mm")
        print(f"Grandissement     : {resultat['grandissement']:.5f}")
        print(f"\nTaille initiale : {taille_image_initiale:.3f} mm")
        print(f"Taille après {miroir['name']} : {taille_image:.3f} mm")
        print(f"\n--- {miroir['name']} ---")
        print(f"Position du miroir : X = {miroir['x']:.3f} mm, "
            f"Z = {miroir['z']:.3f} mm")
        print(f"Position de l'image : "
            f"X = {resultat['x_image']:.3f} mm, "
            f"Z = {resultat['z_image']:.3f} mm")
        print(f"Distance objet p : {p_objet:.3f} mm")
        print(f"Distance image p' : {resultat['p_image']:.3f} mm")
        print(f"Angle du dernier miroir : "
            f"{miroirs[-1]['angle_deg']} degrés")
        print("Position détecteur :", p.detector_x, p.detector_z)'''
    return {
        "images_intermediaires": resultats,
        "position_image_finale": position_image,
        "taille_image_finale": taille_image
    }


### --- Calcule les deux extrémités de l'image dans le repère global. 
# L'image est supposée perpendiculaire à l'axe optique du dernier miroir --- ###
def calculer_extremites_image(position_image, taille_image, angle_deg):
    x_centre, z_centre = position_image
    alpha = np.radians(angle_deg)
    # Vecteur unitaire perpendiculaire à l'axe optique
    axe_transversal = np.array([np.cos(alpha), -np.sin(alpha)])
    centre = np.array([x_centre, z_centre])
    demi_taille = taille_image / 2
    extremite_1 = centre - demi_taille * axe_transversal
    extremite_2 = centre + demi_taille * axe_transversal
    return extremite_1, extremite_2


### --- Méthode géométrique --- ###
### --- Angle géométrique tenant compte de l'orientation de l'image --- ###
def calculer_angle_apparent(extremite_1, extremite_2, position_detecteur):
    detecteur = np.array(position_detecteur)
    vecteur_1 = extremite_1 - detecteur
    vecteur_2 = extremite_2 - detecteur
    norme_1 = np.linalg.norm(vecteur_1)
    norme_2 = np.linalg.norm(vecteur_2)
    produit_scalaire = np.dot(vecteur_1, vecteur_2)
    cos_angle = produit_scalaire / (norme_1 * norme_2)
    # Protection contre les petites erreurs numériques
    cos_angle = np.clip(cos_angle, -1.0, 1.0)
    angle_rad = np.arccos(cos_angle)
    angle_deg = np.degrees(angle_rad)
    return angle_rad, angle_deg


### --- Méthode approchée : angle_rad = 2 * np.arctan(taille_image / (2 * distance)) --- ###
### --- Calcule la taille angulaire de l'image finale vue depuis le détecteur --- ###
def calculer_taille_angulaire_image(position_image, taille_image, position_detecteur):
    x_image, z_image = position_image               # Position du centre de l'image en mm (x, z)
    x_detecteur, z_detecteur = position_detecteur   # Position du détecteur en mm
    # Distance entre le centre de l'image et le détecteur
    distance = np.sqrt((x_image - x_detecteur)**2 + (z_image - z_detecteur)**2)
    if distance == 0:
        raise ValueError("L'image et le détecteur sont au même endroit.")
    # Calcul de la taille angulaire en radians
    angle_rad = 2 * np.arctan(taille_image / (2 * distance))    # taille image : Largeur de l'image en mm
    # Conversion en degrés
    angle_deg = np.degrees(angle_rad)
    return {
        "distance": distance,
        "taille_image": taille_image,
        "angle_rad": angle_rad,
        "angle_deg": angle_deg
    }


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