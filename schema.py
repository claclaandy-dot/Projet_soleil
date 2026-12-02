

# Import bibliothèques
import numpy as np
import matplotlib.pyplot as plt
# Import dossiers .py
import parametres as p

### --- Dessin des miroirs --- ###
def dessiner_miroirs(ax, miroirs):
    for miroir in miroirs:
        R = miroir["R"]
        z_vertex = miroir["z"]
        x_vertex = miroir.get("x", 0.0)
        aperture = miroir["aperture"]
        # Angle du miroir
        alpha = np.radians(miroir.get("angle_deg", 0.0))
        # Vecteur normal
        nx0 = np.sin(alpha)
        nz0 = np.cos(alpha)
        # Vecteur tangent
        tx = np.cos(alpha)
        tz = -np.sin(alpha)
        # Coordonnée locale
        u = np.linspace(-aperture, aperture, 300)
        # Calcul du profil selon le type
        if miroir["type"] == "parabole":
            sag = u**2 / (2 * R)
            couleur = "black"
        elif miroir["type"] == "sphere":
            if abs(R) < aperture:
                raise ValueError("Le rayon de courbure doit être supérieur à l'ouverture.")
            sag = R - np.sqrt(R**2 - u**2)
            couleur = "purple"
        else:
            raise ValueError(f"Type de miroir inconnu : {miroir['type']}")
        # Conversion vers les coordonnées globales
        x_profil = (x_vertex + u * tx + sag * nx0)
        z_profil = (z_vertex + u * tz + sag * nz0)
        # Affichage
        ax.plot(z_profil, x_profil, color=couleur, linewidth=4, label=miroir["name"], zorder=10)


### --- Dessin de la source --- ###
def dessiner_source(ax, source_width, source_z):
    ax.plot([source_z, source_z], [-source_width / 2, source_width / 2], color="red", linewidth=5, label="Source étendue", zorder=5)


### --- Dessin du détecteur --- ###
def dessiner_detecteur(ax, detector_x, detector_z, detector_width):
    ax.plot([detector_z, detector_z], [detector_x - detector_width / 2, detector_x + detector_width / 2], color="blue", linewidth=5, label="Détecteur")


### --- Création du schéma complet --- ###
def dessiner_schema_optique(miroirs, source_width, source_z, detector_x, detector_z, detector_width):
    fig, ax = plt.subplots(figsize=(12, 7), constrained_layout=True)
    # Dessin des différents éléments
    dessiner_source(ax, source_width, source_z)
    dessiner_miroirs(ax, miroirs)
    dessiner_detecteur(ax, detector_x, detector_z, detector_width)
    # Présentation du graphique
    ax.set_xlabel("Distance Z (mm)")
    ax.set_ylabel("Position X (mm)")
    ax.set_title("Schéma optique - source étendue et miroirs")
    ax.set_xlim(-100, 2000)
    ax.set_ylim(-800, 200)
    ax.grid(True)
    ax.legend()
    ax.set_aspect("equal", adjustable="box")
    return fig, ax


