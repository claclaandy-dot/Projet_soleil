

# Import bibliothèques
import numpy as np
import matplotlib.pyplot as plt
# Import dossiers .py
from calculs import intersection_miroir, calcul_reflexion


### --- Affiche le spectre mesuré de la lampe à arc xénon --- ###
def afficher_spectre_xenon():
    # Longueurs d'onde mesurées (nm)
    wavelengths_nm = np.array([
        300.35, 320.08, 340.38, 360.06, 380.29,
        400.50, 420.07, 440.21, 460.31, 479.79,
        499.81, 520.39, 540.35, 560.26, 580.14,
        599.97, 620.34, 640.09, 659.80, 680.05,
        700.24, 719.82, 739.92, 759.98, 779.98,
        799.94, 819.84, 839.69, 860.06, 879.80,
        900.06, 919.69, 939.83, 959.91, 979.93,
        999.89, 1019.78, 1039.61, 1059.93, 1079.63,
        1099.82
    ])
    # Conversion nm -> µm
    wavelengths_um = wavelengths_nm / 1000.0
    # Irradiances correspondantes, reprises du spectre mesurés
    intensities = np.array([
        0.0, 0.81964, 7.12693, 28.44904, 43.79499,
        62.83945, 75.26373, 81.55128, 99.97820, 104.74586,
        101.39287, 102.19542, 102.89247, 102.83420, 103.85486,
        101.86402, 99.58065, 94.03224, 91.86696, 94.37215,
        86.47614, 84.15572, 83.61456, 76.75688, 56.03077,
        56.15153, 97.27597, 69.03714, 34.85684, 131.39841,
        76.34452, 93.66313, 80.49639, 49.05040, 121.66156,
        49.52674, 34.61846, 24.93645, 21.82880, 25.08806,
        0.0
    ])
    weights = intensities.copy()
    # Création du spectre, ajout des étiquettes
    fig_spectre, ax_spectre = plt.subplots(constrained_layout=True)
    ax_spectre.plot(wavelengths_nm, intensities, color="blue")
    ax_spectre.set_xlabel("Longueur d'onde (nm)")
    ax_spectre.set_ylabel("Irradiance spectrale")
    ax_spectre.set_title("Spectre mesuré de la lampe à arc xénon")
    # Retourne la figure et les axes si on veut les réutiliser
    return fig_spectre, ax_spectre, wavelengths_um, intensities, weights


### --- Tracer et suivi de rayons --- ###
def tracer_rayon(ax, origine, direction, miroirs, detector_z, detector_x, detector_width, z_observateur=None, longueur_libre=1300, max_reflexions=10, epsilon=1e-6, rayons_observateur=None, impacts_detecteur=None):
# Suit un rayon et calcule automatiquement toutes ses intersections et réflexions
    position = np.array(origine, dtype=float)
    direction = np.array(direction, dtype=float)
    nb_reflexions = 0
    dernier_miroir = None
    compteur = {miroir["name"]: 0 for miroir in miroirs}
    touche_detecteur = False
    historique_miroirs = []
    historique_points = []
    historique_directions = []
    # Liste fournie par main.py pour récupérer les positions
    if rayons_observateur is None:
        rayons_observateur = []
    if impacts_detecteur is None:
        impacts_detecteur = []
    while nb_reflexions < max_reflexions:
        # Recherche du prochain miroir rencontré
        prochaine_intersection = None
        for miroir in miroirs:
            resultat = intersection_miroir(position, direction, miroir)
            if resultat is None:
                continue
            t, point, normale = resultat
            if (prochaine_intersection is None or t < prochaine_intersection[0]):
                prochaine_intersection = (t, point, normale, miroir)
        # Recherche du détecteur
        t_detecteur = None
        point_detecteur = None
        if direction[1] > 1e-12:
            t = (detector_z - position[1]) / direction[1]
            if t > 1e-9:
                x_det = position[0] + t * direction[0]
                if abs(x_det - detector_x) <= detector_width / 2:
                    t_detecteur = t
                    point_detecteur = (x_det, detector_z)
        
        # CAS 1 : LE DÉTECTEUR EST RENCONTRÉ EN PREMIER
        if (t_detecteur is not None and (prochaine_intersection is None or t_detecteur < prochaine_intersection[0])):
            ax.plot([position[1], detector_z], [position[0], point_detecteur[0]], color="blue", alpha=0.65, linewidth=0.8)
            touche_detecteur = True
            # Enregistrement de la position d'impact
            impacts_detecteur.append({"x": x_det,
                # Position du rayon sur le détecteur
                "point": np.array([x_det, detector_z], dtype=float),
                # Position du point d'où le rayon est parti sur la source
                "source_x": origine[0],
                # Historique des réflexions
                "nb_reflexions": nb_reflexions,
                "historique_miroirs": historique_miroirs.copy(),
                # Dernier point de réflexion
                "dernier_point_reflexion": (historique_points[-1].copy() if historique_points else None),
                # Direction du rayon après le dernier miroir
                "direction": direction.copy()})
            break

        # CAS 2 : AUCUN MIROIR NI DÉTECTEUR RENCONTRÉ
        if prochaine_intersection is None:
            couleur = "white" 
            #if dernier_miroir == "Detecteur" else "green"
            if z_observateur is not None and abs(direction[1]) > 1e-12:
                t_obs = (z_observateur - position[1]) / direction[1]
                if t_obs > 1e-9:
                    # Le rayon atteint le plan d'observation
                    point_fin = position + t_obs * direction
                    ax.plot([position[1], point_fin[1]], [position[0], point_fin[0]], color=couleur, alpha=0.65, linewidth=0.8)
                    # On conserve les rayons réfléchis par le miroir 3
                    if dernier_miroir == miroirs[-1]["name"]:
                        rayons_observateur.append({"point": point_fin.copy(), "direction": direction.copy(), "source_x": origine[0]})
                else:
                    # Le rayon ne se dirige pas vers le plan d'observation :
                    # on le trace quand même sur une longueur libre
                    point_fin = position + longueur_libre * direction
                    ax.plot([position[1], point_fin[1]], [position[0], point_fin[0]], color=couleur, alpha=0.65, linewidth=0.8)
            else:
                point_fin = position + longueur_libre * direction
                ax.plot([position[1], point_fin[1]], [position[0], point_fin[0]],  color=couleur, alpha=0.65, linewidth=0.8)
            break

        # CAS 3 : LE RAYON RENCONTRE UN MIROIR
        t, point, normale, miroir = prochaine_intersection
        x_hit, z_hit = point
        couleur = ("green") 
        #if dernier_miroir == "Miroir convexe" else "blue")
        # Tracé du segment incident
        ax.plot([position[1], z_hit], [position[0], x_hit], color=couleur, alpha=0.55, linewidth=0.8)
        # Calcul de la réflexion
        direction_ref = calcul_reflexion(direction, normale)
        # Enregistrer le miroir rencontré
        historique_miroirs.append(miroir["name"])
        # Enregistrer le point et la direction après réflexion
        historique_points.append(np.array(point).copy())
        historique_directions.append(np.array(direction_ref).copy())
        nb_reflexions += 1
        compteur[miroir["name"]] += 1
        dernier_miroir = miroir["name"]
        # Nouvelle position, légèrement décalée pour éviter de retrouver le même point
        position = (np.array(point) + epsilon * np.array(direction_ref))
        direction = np.array(direction_ref)

    return (nb_reflexions, compteur, touche_detecteur, historique_miroirs, historique_points, historique_directions)


def afficher_spot_diagram(impacts_detecteur):
    fig, ax = plt.subplots(figsize=(6, 6))
    if not impacts_detecteur:
        ax.set_title("Aucun rayon détecté")
        return fig
    x = [impact[0] for impact in impacts_detecteur]
    y = [impact[1] for impact in impacts_detecteur]
    ax.scatter(x, y, s=5, color="blue", alpha=0.5)
    ax.set_title("Spot Diagram")
    ax.set_xlabel("Position X (mm)")
    ax.set_ylabel("Position Y (mm)")
    ax.set_aspect("equal")
    ax.grid(True)
    fig.tight_layout()
    return fig