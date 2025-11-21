import matplotlib.pyplot as plt
import numpy as np
from visualization import plot_experimental_polar_plot

def test_plot():
    # Create dummy data
    results = []
    
    # Case 1: Lambertian-like
    theta = np.linspace(0, 90, 91)
    intensity = np.cos(np.deg2rad(theta))
    results.append({
        'meta': {'height_um': 25.0, 'aspect_ratio': 0.5},
        'centers_deg': theta,
        'intensity_norm': intensity
    })
    
    # Case 2: Narrower
    intensity2 = np.cos(np.deg2rad(theta))**5
    results.append({
        'meta': {'height_um': 45.0, 'aspect_ratio': 1.0},
        'centers_deg': theta,
        'intensity_norm': intensity2
    })
    
    # Create figure with polar axes
    fig = plt.figure(figsize=(8, 6))
    ax = fig.add_subplot(111, projection='polar')
    
    print("Simulating GUI behavior: Clearing axes...")
    ax.clear()
    
    print("Calling plot_experimental_polar_plot...")
    plot_experimental_polar_plot(ax, results)
    
    print("Saving figure...")
    fig.savefig('test_polar_plot_cleared.png')
    print("Done.")

if __name__ == "__main__":
    test_plot()
