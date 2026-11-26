import numpy as np
import matplotlib.pyplot as plt
from optiland.coordinate_system import CoordinateSystem
from optiland.nonsequential import (NSQScene, Spectrum, ExtendedSourceConfig, IrradianceDetectorConfig, MirrorConfig)
from Parametres import source_width, source_height, nb_positions_source, nb_rayons, angle_max, source_z, miroirs, detector_x, detector_z, detector_width, miroirs, z_observateur, longueur_libre, max_reflexions, epsilon
# A mettre import Parameters as p


''' Fonctions du code principal '''

def afficher_spectre_xenon():
    ''' Affiche le spectre mesuré de la lampe à arc xénon '''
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
    #plt.figure(figsize=(12, 5))
    ax_spectre.plot(wavelengths_nm, intensities, '-o')
    ax_spectre.set_xlabel("Longueur d'onde (nm)")
    ax_spectre.set_ylabel("Irradiance spectrale")
    ax_spectre.set_title("Spectre mesuré de la lampe à arc xénon")
    # Retourne la figure et les axes si on veut les réutiliser
    return fig_spectre, ax_spectre, wavelengths_um, intensities, weights



def ajouter_miroirs(scene, miroirs):
    ''' Ajout des miroirs dans la scène Optiland '''
    # Définit les paramètres de courbure selon le type de miroir
    for miroir in miroirs:
        if miroir["type"] == "parabole":
            conic = -1.0
            rayon = miroir["R"]
        elif miroir["type"] == "sphere":
            conic = 0.0
            rayon = -abs(miroir["R"])
        # Convertit l'angle en degrés en radians
        alpha = np.radians(miroir.get("angle_deg", 0.0))
        # Crée la configuration du miroir
        config = MirrorConfig(radius=rayon, conic=conic, aperture_radius=miroir["aperture"], reflectance=miroir["reflectance"])
        # Ajoute le miroir à la scène à sa position et son orientation
        scene.add_mirror(miroir["name"], CoordinateSystem(x=miroir["x"], z=miroir["z"], ry=alpha), config)
    return scene


''' CALCUL DE L'INTERSECTION RAYON / MIROIR '''
def intersection_miroir(origin, direction, miroir):
    x0, z0 = origin
    dx, dz = direction
    R = miroir["R"]
    z_vertex = miroir["z"]
    x_vertex = miroir["x"]
    aperture = miroir["aperture"]
    # Angle de rotation du miroir
    alpha = np.radians(miroir["angle_deg"])
    # Vecteur normal au sommet
    nx0 = np.sin(alpha)
    nz0 = np.cos(alpha)
    # Vecteur tangent au miroir
    tx = np.cos(alpha)
    tz = -np.sin(alpha)
    # Passage dans le repère local du miroir
    u0 = (x0 - x_vertex) * tx + (z0 - z_vertex) * tz
    v0 = (x0 - x_vertex) * nx0 + (z0 - z_vertex) * nz0
    du = dx * tx + dz * tz
    dv = dx * nx0 + dz * nz0
    intersections = []

    # MIROIR PARABOLIQUE
    if miroir["type"] == "parabole":
        a = -du**2 / (2 * R)
        b = dv - u0 * du / R
        c = v0 - u0**2 / (2 * R)
        if abs(a) < 1e-12:
            if abs(b) < 1e-12:
                return None
            racines = [-c / b]
        else:
            racines = np.roots([a, b, c])
        for racine in racines:
            if abs(racine.imag) > 1e-9:
                continue
            t = racine.real
            if t <= 1e-9:
                continue
            u = u0 + t * du
            if abs(u) > aperture:
                continue
            # Normale locale à la parabole
            nl_u = -u / R
            nl_v = 1.0
            norme = np.sqrt(nl_u**2 + nl_v**2)
            nl_u /= norme
            nl_v /= norme
            # Retour dans le repère global
            nx = nl_u * tx + nl_v * nx0
            nz = nl_u * tz + nl_v * nz0
            x_hit = x0 + t * dx
            z_hit = z0 + t * dz
            intersections.append((t, (x_hit, z_hit), (nx, nz)))

    # MIROIR SPHÉRIQUE
    elif miroir["type"] == "sphere":
        # Centre de courbure dans le repère global
        xc = x_vertex + R * nx0
        zc = z_vertex + R * nz0
        a = dx**2 + dz**2
        b = 2 * (dx * (x0 - xc) + dz * (z0 - zc))
        c = ((x0 - xc)**2 + (z0 - zc)**2 - R**2)
        delta = b**2 - 4 * a * c
        if delta < 0:
            return None
        racines = [(-b - np.sqrt(delta)) / (2 * a), (-b + np.sqrt(delta)) / (2 * a)]
        for t in racines:
            if t <= 1e-9:
                continue
            x_hit = x0 + t * dx
            z_hit = z0 + t * dz
            # Coordonnée tangentielle locale
            u = ((x_hit - x_vertex) * tx + (z_hit - z_vertex) * tz)
            if abs(u) > aperture:
                continue
            # On conserve la calotte située devant le centre
            radial_normal = ((x_hit - xc) * nx0 + (z_hit - zc) * nz0)
            if radial_normal > 0:
                continue
            # Normale à la sphère
            nx = (x_hit - xc) / R
            nz = (z_hit - zc) / R
            intersections.append((t, (x_hit, z_hit), (nx, nz)))
    if not intersections:
        return None
    # Première intersection rencontrée
    return min(intersections, key=lambda p: p[0])

''' CALCUL DE LA RÉFLEXION '''
def calcul_reflexion(direction, normale):
# Calcule la direction réfléchie avec la loi de Descartes.
    dx, dz = direction
    nx, nz = normale
    produit = dx * nx + dz * nz
    dx_ref = dx - 2 * produit * nx
    dz_ref = dz - 2 * produit * nz
    # Normalisation
    norme = np.sqrt(dx_ref**2 + dz_ref**2)
    return (dx_ref / norme, dz_ref / norme)

''' TRACER DE RAYONS '''
def tracer_rayon(ax, origine, direction, miroirs, detector_z, detector_x, detector_width, z_observateur=None, longueur_libre=longueur_libre, max_reflexions=max_reflexions):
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
    rayons_observateur = []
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
        if (t_detecteur is not None and ( prochaine_intersection is None or t_detecteur < prochaine_intersection[0])):
            couleur = ("blue" if dernier_miroir == "Miroir convexe"
                else "red"
            )
            ax.plot([position[1], detector_z], [position[0], point_detecteur[0]], color=couleur, alpha=0.65, linewidth=0.8)
            touche_detecteur = True
            break

        # CAS 2 : AUCUN MIROIR NI DÉTECTEUR RENCONTRÉ
        if prochaine_intersection is None:
            couleur = "blue" if dernier_miroir == "Miroir concave" else "red"
            if z_observateur is not None and abs(direction[1]) > 1e-12:
                t_obs = (z_observateur - position[1]) / direction[1]
                if t_obs > 1e-9:
                    # Le rayon atteint le plan d'observation
                    point_fin = position + t_obs * direction
                    ax.plot([position[1], point_fin[1]], [position[0], point_fin[0]], color=couleur, alpha=0.65, linewidth=0.8)
                    # On conserve les rayons réfléchis par le miroir 3
                    if dernier_miroir == miroirs[-1]["name"]:
                        rayons_observateur.append(point_fin[0])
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
        couleur = ( "purple" if dernier_miroir == "Miroir convexe" else "red")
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