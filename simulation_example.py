#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
microlens_raytracer.py

Simple Monte Carlo ray-tracing tool for a microlens-encapsulated micro-LED pixel.
Geometry and parameters are chosen to be consistent with
the device structure reported in:
T.-H. Su et al., "Synchronous microlens transfer-printing packaging
for high-efficiency micro-LED arrays".

The script:
  1) Generates Lambertian rays inside the LED chip,
  2) Traces them through a planar chip/lens interface and a spherical microlens surface,
  3) Collects the output angular distribution in air for different lens heights h,
  4) Computes the normalized forward collection vs. aspect ratio h/w.

Dependencies: numpy, matplotlib
Tested on: Python 3.x (Windows / Linux / macOS)
"""

import numpy as np
import matplotlib.pyplot as plt
from dataclasses import dataclass

# ----------------------------------------------------------------------
# Global constants and data classes
# ----------------------------------------------------------------------

DEG2RAD = np.pi / 180.0
RAD2DEG = 180.0 / np.pi


@dataclass
class Materials:
    """Refractive indices of the three media."""
    n_chip: float = 2.45   # GaN, blue region (approx.)
    n_lens: float = 1.60   # silicone microlens
    n_air: float = 1.00    # ambient


# ----------------------------------------------------------------------
# Geometry utilities
# ----------------------------------------------------------------------

def spherical_cap_parameters(height_um: float, aperture_um: float):
    """
    Given lens height h and aperture diameter w (both in μm),
    compute the radius R and sphere-center position z_c (in μm)
    for a spherical cap sitting on the plane z=0.

    The base circle lies in z=0 with radius a = w/2.
    The apex is at z = h.
    """
    h = float(height_um)
    a = float(aperture_um) / 2.0

    # Radius of the sphere generating the spherical cap
    # R = (h^2 + a^2) / (2h)
    R = (h * h + a * a) / (2.0 * h)

    # z-coordinate of sphere center (0, 0, z_c)
    # Apex at z = h satisfies: h = z_c + R  =>  z_c = h - R
    z_c = h - R

    return R, z_c


# ----------------------------------------------------------------------
# Basic ray and intersection utilities
# ----------------------------------------------------------------------

def sample_lambertian_directions(num_rays: int, rng=None):
    """
    Generate Lambertian-distributed directions over the +z hemisphere.
    Returns an array of shape (num_rays, 3).
    """
    if rng is None:
        rng = np.random.default_rng()

    u = rng.random(num_rays)
    v = rng.random(num_rays)

    # For Lambertian: CDF F(θ) = sin^2 θ  => θ = asin(sqrt(u))
    theta = np.arcsin(np.sqrt(u))          # polar angle from +z
    phi = 2.0 * np.pi * v                  # azimuth

    sin_theta = np.sin(theta)
    cos_theta = np.cos(theta)

    directions = np.zeros((num_rays, 3))
    directions[:, 0] = sin_theta * np.cos(phi)   # x
    directions[:, 1] = sin_theta * np.sin(phi)   # y
    directions[:, 2] = cos_theta                 # z (always ≥ 0)

    return directions


def intersect_plane_z(origin, direction, z_plane=0.0, eps=1e-9):
    """
    Intersect a ray with a horizontal plane z = z_plane.
    origin, direction: 1D numpy arrays of length 3.
    Returns (point, t) if t > 0; otherwise (None, None).
    """
    dz = direction[2]
    if np.abs(dz) < eps:
        return None, None

    t = (z_plane - origin[2]) / dz
    if t <= eps:
        return None, None

    point = origin + t * direction
    return point, t


def intersect_sphere(origin, direction, center, radius, eps=1e-9):
    """
    Intersect a ray with a sphere (x - cx)^2 + (y - cy)^2 + (z - cz)^2 = R^2.
    origin, direction, center: 1D numpy arrays of length 3.
    Returns (point, t) with the smallest positive t; otherwise (None, None).
    """
    oc = origin - center
    a = np.dot(direction, direction)        # should be 1 for normalized dir
    b = 2.0 * np.dot(direction, oc)
    c = np.dot(oc, oc) - radius * radius

    disc = b * b - 4.0 * a * c
    if disc <= 0.0:
        return None, None

    sqrt_disc = np.sqrt(disc)
    t1 = (-b - sqrt_disc) / (2.0 * a)
    t2 = (-b + sqrt_disc) / (2.0 * a)

    t_candidates = [t for t in (t1, t2) if t > eps]
    if not t_candidates:
        return None, None

    t_min = min(t_candidates)
    point = origin + t_min * direction
    return point, t_min


def snell_refraction(incident, normal, n1, n2, eps=1e-12):
    """
    Compute the refracted direction using Snell's law in vector form.

    incident: 3D unit vector pointing TOWARDS the interface, from medium n1.
    normal:   3D unit vector (any orientation); function will handle the sign.
    n1, n2:   refractive indices of incident and transmitted media.

    Returns:
        transmitted (3D unit vector) if refraction occurs,
        None if total internal reflection (TIR).
    """
    I = incident / np.linalg.norm(incident)
    N = normal / np.linalg.norm(normal)

    dotIN = np.dot(I, N)
    cos_i = np.abs(dotIN)
    sin_i2 = max(0.0, 1.0 - cos_i * cos_i)

    if sin_i2 < eps:
        # Normal incidence
        sin_t = 0.0
    else:
        sin_i = np.sqrt(sin_i2)
        sin_t = (n1 / n2) * sin_i

    # Check for total internal reflection
    if sin_t > 1.0:
        return None

    sin_t2 = sin_t * sin_t
    cos_t = np.sqrt(max(0.0, 1.0 - sin_t2))

    # Tangential direction (in the plane of the interface)
    if sin_i2 > eps:
        t_hat = (I - dotIN * N) / np.sqrt(sin_i2)  # unit vector in tangent plane
        T_tan = sin_t * t_hat
    else:
        T_tan = np.zeros(3)

    # Normal component of transmitted ray: keep same sign as incident
    sign_s = 1.0 if dotIN >= 0.0 else -1.0
    T_norm = sign_s * cos_t * N

    T = T_tan + T_norm
    T /= np.linalg.norm(T)
    return T


# ----------------------------------------------------------------------
# Core simulation
# ----------------------------------------------------------------------

def simulate_microlens(height_um,
                        aperture_um,
                        num_rays=50000,
                        theta_forward_deg=20.0,
                        materials=None,
                        rng=None):
    """
    Monte Carlo ray-tracing for one microlens height.

    Parameters
    ----------
    height_um : float
        Lens height h (μm).
    aperture_um : float
        Lens aperture diameter w (μm).
    num_rays : int
        Number of Monte Carlo rays inside the chip.
    theta_forward_deg : float
        Half-angle (deg) for "forward collection".
    materials : Materials
        Refractive index set. If None, defaults to Materials().
    rng : numpy Generator
        Random number generator for reproducibility.

    Returns
    -------
    theta_out : 1D array (radians)
        Output polar angles of all rays that escape into air.
    forward_fraction : float
        Fraction of escaping rays within the forward cone (<= theta_forward_deg).
    meta : dict
        Additional geometry and count information.
    """
    if materials is None:
        materials = Materials()

    if rng is None:
        rng = np.random.default_rng()

    n_chip = materials.n_chip
    n_lens = materials.n_lens
    n_air = materials.n_air

    # Geometry of spherical cap microlens
    R_um, zc_um = spherical_cap_parameters(height_um, aperture_um)

    # Emitter position: small distance below z=0 plane (inside the chip)
    z_emit = -0.5  # μm
    origin = np.array([0.0, 0.0, z_emit])

    # Generate Lambertian directions inside the chip (towards +z half-space)
    dirs_chip = sample_lambertian_directions(num_rays, rng)

    theta_forward_rad = theta_forward_deg * DEG2RAD
    theta_list = []

    num_escaped = 0
    num_forward = 0

    center = np.array([0.0, 0.0, zc_um])

    for i in range(num_rays):
        d1 = dirs_chip[i]

        # 1) Intersection with planar chip/lens interface z = 0
        hit_plane, t_plane = intersect_plane_z(origin, d1, z_plane=0.0)
        if hit_plane is None:
            continue

        # 2) Refraction: chip (n_chip) -> lens (n_lens)
        # For a horizontal plane z=0, normal can be any of ±z; snell_refraction handles sign.
        N_plane = np.array([0.0, 0.0, 1.0])
        d2 = snell_refraction(d1, N_plane, n_chip, n_lens)
        if d2 is None:
            # Total internal reflection at chip/lens interface (ignored in this simple model)
            continue

        # Move slightly into the lens to avoid numerical self-intersection
        P2 = hit_plane + 1e-3 * d2

        # 3) Intersection with spherical microlens surface
        hit_sphere, t_sphere = intersect_sphere(P2, d2, center, R_um)
        if hit_sphere is None:
            continue

        # 4) Refraction: lens (n_lens) -> air (n_air)
        # Surface normal at the sphere (outward from center)
        N_sphere = (hit_sphere - center)
        N_sphere /= np.linalg.norm(N_sphere)

        d3 = snell_refraction(d2, N_sphere, n_lens, n_air)
        if d3 is None:
            # Ray is totally internally reflected inside lens; not followed further
            continue

        # We only care about rays propagating into +z half-space
        cos_theta = d3[2] / np.linalg.norm(d3)
        if cos_theta <= 0.0:
            continue

        theta = np.arccos(np.clip(cos_theta, -1.0, 1.0))  # [0, pi/2]
        theta_list.append(theta)

        num_escaped += 1
        if theta <= theta_forward_rad:
            num_forward += 1

    if num_escaped == 0:
        raise RuntimeError("No rays escaped into air; check parameters.")

    theta_out = np.array(theta_list)
    forward_fraction = num_forward / num_escaped

    meta = {
        "height_um": height_um,
        "aperture_um": aperture_um,
        "aspect_ratio": height_um / aperture_um,
        "R_um": R_um,
        "z_center_um": zc_um,
        "num_rays_in": num_rays,
        "num_rays_escaped": num_escaped,
        "num_rays_forward": num_forward,
    }

    return theta_out, forward_fraction, meta


# ----------------------------------------------------------------------
# Post-processing and main entry point
# ----------------------------------------------------------------------

def compute_angular_histogram(theta_out,
                              max_theta_deg=90.0,
                              bin_size_deg=1.0):
    """
    Convert output polar angles (radians) into a normalized angular histogram.

    Returns:
        centers_deg: bin-center angles in degrees,
        intensity_norm: normalized counts (max = 1).
    """
    max_theta_rad = max_theta_deg * DEG2RAD
    bins_deg = np.arange(0.0, max_theta_deg + bin_size_deg, bin_size_deg)
    bins_rad = bins_deg * DEG2RAD

    hist, edges = np.histogram(theta_out, bins=bins_rad)
    if hist.max() > 0:
        hist_norm = hist / hist.max()
    else:
        hist_norm = hist

    centers_rad = 0.5 * (edges[:-1] + edges[1:])
    centers_deg = centers_rad * RAD2DEG

    return centers_deg, hist_norm


def main():
    # -----------------------------
    # User-configurable parameters
    # -----------------------------
    materials = Materials()

    # Example geometry matching your experiments:
    heights_um = [25.0, 45.0, 75.0]   # h (μm)
    aperture_um = 80.0                # w (μm) – set to your actual microlens aperture
    num_rays = 80000                  # Monte Carlo rays per lens height
    theta_forward_deg = 20.0          # define "forward collection" half-angle

    rng = np.random.default_rng(seed=12345)

    # Storage for aspect ratio vs normalized forward intensity
    aspect_ratios = []
    forward_values = []

    # For plotting angular distributions
    plt.figure()
    colormap = ["tab:green", "tab:blue", "tab:red"]

    for idx, h_um in enumerate(heights_um):
        theta_out, fwd_frac, meta = simulate_microlens(
            height_um=h_um,
            aperture_um=aperture_um,
            num_rays=num_rays,
            theta_forward_deg=theta_forward_deg,
            materials=materials,
            rng=rng
        )

        aspect = meta["aspect_ratio"]
        aspect_ratios.append(aspect)
        forward_values.append(fwd_frac)

        print(f"Lens height h = {h_um:.1f} μm, h/w = {aspect:.3f}")
        print(f"  Escaped rays      = {meta['num_rays_escaped']}")
        print(f"  Forward fraction  (θ <= {theta_forward_deg:.1f}°) = {fwd_frac:.4f}")
        print("-" * 50)

        centers_deg, intensity_norm = compute_angular_histogram(theta_out,
                                                                max_theta_deg=90.0,
                                                                bin_size_deg=1.0)

        plt.plot(centers_deg,
                 intensity_norm,
                 label=f"h = {h_um:.0f} μm (h/w = {aspect:.2f})",
                 color=colormap[idx % len(colormap)])

        # Optionally, save histogram to CSV for later use (e.g. Origin / Excel)
        data = np.column_stack((centers_deg, intensity_norm))
        csv_name = f"theta_hist_h{int(h_um)}um.csv"
        np.savetxt(csv_name,
                   data,
                   delimiter=",",
                   header="theta_deg,normalized_intensity",
                   comments="")
        print(f"  Angular histogram saved to: {csv_name}")

    # Plot angular distributions
    plt.xlabel("Polar angle θ (deg)")
    plt.ylabel("Normalized intensity (a.u.)")
    plt.title("Angular intensity distribution for different microlens heights")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig("angular_distributions.png", dpi=300)
    print("Angular distribution plot saved to: angular_distributions.png")

    # Plot normalized forward intensity vs aspect ratio h/w
    aspect_ratios = np.array(aspect_ratios)
    forward_values = np.array(forward_values)

    # Normalize to the smallest aspect ratio, similar to Fig. S2
    forward_norm = forward_values / forward_values.min()

    plt.figure()
    plt.plot(aspect_ratios, forward_norm, "o-", linewidth=1.5)
    plt.xlabel("Microlens aspect ratio h/w")
    plt.ylabel("Normalized forward intensity (a.u.)")
    plt.title(f"Forward collection vs. aspect ratio (θ <= {theta_forward_deg:.1f}°)")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("forward_vs_aspect_ratio.png", dpi=300)
    print("Forward vs aspect ratio plot saved to: forward_vs_aspect_ratio.png")

    # Also save aspect ratio data to CSV
    data_fw = np.column_stack((aspect_ratios, forward_values, forward_norm))
    np.savetxt("forward_vs_aspect_ratio.csv",
               data_fw,
               delimiter=",",
               header="h_over_w,forward_fraction,forward_norm",
               comments="")
    print("Forward vs aspect ratio data saved to: forward_vs_aspect_ratio.csv")


if __name__ == "__main__":
    main()
