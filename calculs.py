

# Import bibliothèques
import numpy as np
# Import pour Optiland
from optiland.coordinate_system import CoordinateSystem
from optiland.nonsequential import MirrorConfig
# Import dossiers .py
import parametres as p


### --- Ajout des miroirs dans la scène Optiland --- ###
def ajouter_miroirs(scene, miroirs):
    # Définit les paramètres de courbure selon le type de miroir
    for miroir in miroirs:
        if miroir["type"] == "parabole":
            conic = -1.0
            rayon = miroir["R"]
        elif miroir["type"] == "sphere":
            conic = 0.0
            rayon = -abs(miroir["R"])
        else:
            raise ValueError(f"Type de miroir inconnu : {miroir['type']}")
        # Convertit l'angle en degrés en radians
        alpha = np.radians(miroir.get("angle_deg", 0.0))
        # Crée la configuration du miroir
        config = MirrorConfig(radius=rayon, conic=conic, aperture_radius=miroir["aperture"], reflectance=miroir["reflectance"])
        # Ajoute le miroir à la scène à sa position et son orientation
        scene.add_mirror(miroir["name"], CoordinateSystem(x=miroir["x"], z=miroir["z"], ry=alpha), config)
    return scene


### --- Calcul de l'intersection rayon / miroir --- ###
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


### --- Calcul de la réflecxion --- ###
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