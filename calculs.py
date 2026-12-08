

# Import bibliothèques
import numpy as np
import matplotlib.pyplot as plt
# Import pour Optiland
from optiland.coordinate_system import CoordinateSystem
from optiland.nonsequential import MirrorConfig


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

''' OLD CALCUL
def calcul_spot_diagram(impacts_detecteur, detector_width, mode="Dispersion horizontale (X)"):
    fig, ax = plt.subplots(figsize=(6, 6))
    if not impacts_detecteur:
        ax.set_title("Aucun impact sur le détecteur")
        return fig
    # Extraction des positions horizontales
    x = np.array([impact["x"] for impact in impacts_detecteur])
    if mode == "Dispersion horizontale (X)":
        # Affichage des impacts
        y = np.zeros(len(x))
        ax.scatter(x, y, s=12, color="blue", alpha=0.6)
        ax.axvline(0, color="red", linestyle="--", label="Axe optique")
        ax.set_title("Dispersion horizontale des impacts")
        ax.set_xlabel("Position X (mm)")
        ax.set_ylabel("Impacts")
        ax.set_xlim(-detector_width / 2, detector_width / 2)
        ax.set_ylim(-1, 1)
        ax.set_yticks([])
        ax.grid(True, axis="x")
        ax.legend()
    elif mode == "Profil des impacts (histogramme)":
        # Histogramme de la position des impacts
        ax.hist(x, bins=30, color="royalblue", edgecolor="black")
        ax.axvline(0, color="red", linestyle="--", label="Axe optique")
        ax.set_title("Profil de répartition des impacts")
        ax.set_xlabel("Position X (mm)")
        ax.set_ylabel("Nombre d'impacts")
        ax.set_xlim(-detector_width / 2, detector_width / 2)
        ax.grid(True, axis="y")
        ax.legend()
    fig.tight_layout()
    return fig'''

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