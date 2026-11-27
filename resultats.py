

# Import bibliothèques
import numpy as np
import parametres as p
# Import pour l'IHM
from PySide6.QtWidgets import QPlainTextEdit


### --- Calcul des positions des nouvelles positions de l'objet --- ###
### --- Passage dans le repère local d'un miroir --- ###
def coordonnees_locales(position, miroir):
    x, z = position
    alpha = np.radians(miroir["angle_deg"])
    dx = x - miroir["x"]
    dz = z - miroir["z"]
    u = dx * np.cos(alpha) - dz * np.sin(alpha)
    v = dx * np.sin(alpha) + dz * np.cos(alpha)
    return u, v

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
    # Cas où l'objet est au foyer : ,l'image se trouve à l'infini.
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

### --- Estime le point de convergence d'un ensemble de rayons par la méthode des moindres carrés --- ###
def calculer_convergence_rayons(donnees_rayons):
    if len(donnees_rayons) < 2:
        return None
    A = np.zeros((2, 2))
    b = np.zeros(2)
    for rayon in donnees_rayons:
        point = np.asarray(rayon["point"], dtype=float)
        direction = np.asarray(rayon["direction"], dtype=float)
        norme = np.linalg.norm(direction)
        if norme == 0:
            continue
        direction = direction / norme
        # Matrice de projection perpendiculaire au rayon
        P = np.eye(2) - np.outer(direction, direction)
        A += P
        b += P @ point
    if np.linalg.matrix_rank(A) < 2:
        return None
    position_image = np.linalg.solve(A, b)
    return {"x_image": position_image[0], "z_image": position_image[1]}

def diagnostiquer_convergence(donnees_rayons, position_image):
    if len(donnees_rayons) < 2:
        return None
    image = np.array([position_image["x_image"], position_image["z_image"]])
    distances = []
    parametres = []
    for rayon in donnees_rayons:
        point = np.asarray(rayon["point"], dtype=float)
        direction = np.asarray(rayon["direction"], dtype=float).copy()
        norme = np.linalg.norm(direction)
        if norme < 1e-12:
            continue
        direction /= norme
        vecteur = image - point
        distance = abs(direction[0] * vecteur[1] - direction[1] * vecteur[0])
        t = np.dot(vecteur, direction)
        distances.append(distance)
        parametres.append(t)
    if not distances:
        return None
    return {
        "distance_moyenne": np.mean(distances),
        "distance_max": np.max(distances),
        "rayons_convergents": sum(t > 0 for t in parametres),
        "rayons_divergents": sum(t < 0 for t in parametres)
    }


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
    return texte

### --- Mise en forme de la taille angulaire --- ###
def formater_taille_angulaire(resultats):
    if resultats is None:
        return "Taille angulaire indisponible."
    texte = (
        "----- TAILLE ANGULAIRE -----\n\n"
        f"Taille angulaire : "
        f"{resultats['taille_angulaire_rad']:.6f} rad\n\n"
        f"Taille angulaire : "
        f"{resultats['taille_angulaire_deg']:.5f} degrés\n\n"
        f"Taille angulaire : "
        f"{resultats['taille_angulaire_mrad']:.5f} mrad"
    )
    return texte