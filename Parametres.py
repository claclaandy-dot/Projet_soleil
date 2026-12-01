

from optiland.nonsequential import (IrradianceDetectorConfig)

# Miroirs
miroirs = [
    # Nom du miroir : Permet de l'identifier dans les calculs et les historiques de réflexions
    # Type de surface du miroir : "parabole" : surface parabolique ou "sphere" : surface sphérique
    # R : Rayon de courbure du miroir (en mm) : Détermine la courbure de la surface
    # x : Position horizontale du sommet du miroir (en mm)
    # z : Position verticale du sommet du miroir (en mm)
    # aperture : Demi-ouverture du miroir (en mm)
    # angle_deg : Angle de rotation du miroir (en degrés)
    {"name": "Miroir parabolique", "type": "parabole", "z": -20.0, "x":0.0, "R": 40.0, "aperture": 5.0, "angle_deg": 0.0, "reflectance": 0.95},
    {"name": "Miroir convexe", "type": "sphere", "z": 570.0, "x":0.0, "R": abs(-1000.0), "aperture": 150.0, "angle_deg": 17.5, "reflectance": 0.95},
    {"name": "Miroir concave", "type": "sphere", "z": -45.0, "x":-430.0, "R": 2000.0, "aperture": 200.0, "angle_deg": 17.5, "reflectance": 0.95},
]


# Source
source_width = 2.0                                     # Largeur de la source
source_height = 1.0                                    # Hauteur de la source
nb_positions_source = 8                                # Nombre de positions de la source
taille_image_parabolique = 25.0                       # Taille de l'objet apparent en sortie du miroir parabolique (mm)
position_image_parabolique = {"x": 0.0, "z": 5.0}    # Position de cette image dans le repère global


# Rayons
nb_rayons = 100              # Nombre total de rayons lumineux simulés
longueur_libre = 1300       # Longueur libre de propagation (en mm)
max_reflexions = 10         # Nombre maximal de réflexions autorisées par rayon
epsilon = 1e-6              # Distance de décalage après une réflexion (en mm)
angle_max = 10.0            # Angle de divergence de la source
source_z = 0.0              # Placement de la source


# Détecteur
detector_x = -430.0                  # Selon axe x (horizontale)
detector_z = 2000.0                  # Selon axe z (verticale)
detector_width = 1000.0               # Largeur totale du détecteur (en mm)
D = 1300.0                           # Distance après la dernière surface (mm)
z_observateur = miroirs[-1]["z"] + D # Définit la position Z à laquelle on récupère la position des rayons après leur dernière réflexion
detecteur = IrradianceDetectorConfig(width=detector_width, height=detector_width, num_pixels_x=128, num_pixels_y=128)