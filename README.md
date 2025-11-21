# Microlens Ray-Tracing Simulation

A Monte Carlo ray-tracing tool for analyzing microlens-encapsulated micro-LED pixels. This simulation traces light rays through a planar chip/lens interface and spherical microlens surface to compute angular distribution and forward collection efficiency.

## Features

- **Modular Architecture**: Clean separation of concerns with dedicated modules for configuration, geometry, ray tracing, simulation, and visualization
- **Qt6 GUI**: Interactive graphical interface for parameter adjustment and real-time visualization
- **Command-Line Interface**: Batch processing and automation support
- **Comprehensive Analysis**: 
  - Angular intensity distribution plots (Cartesian)
  - Polar plot visualization (360° viewing angle pattern)
  - Forward collection vs. aspect ratio analysis
  - CSV data export for further analysis
  - High-resolution plot generation

## Project Structure

```
lens simulation/
├── main.py              # Main entry point (GUI or CLI mode)
├── config.py            # Configuration parameters and constants
├── geometry.py          # Spherical cap geometry calculations
├── raytracing.py        # Ray generation, intersection, and refraction
├── simulation.py        # Core Monte Carlo simulation engine
├── visualization.py     # Plotting and data export utilities
├── gui.py               # Qt6 graphical user interface
├── requirements.txt     # Python dependencies
├── README.md            # This file
└── simulation_example.py # Original monolithic implementation (reference)
```

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Install Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- `numpy` - Numerical computations
- `matplotlib` - Plotting and visualization
- `PyQt6` - GUI framework

## Usage

### GUI Mode (Default)

Launch the interactive graphical interface:

```bash
python main.py
```

**GUI Features:**
- Adjust all simulation parameters in real-time
- Material properties (refractive indices)
- Geometry settings (lens heights, aperture)
- Simulation settings (ray count, forward angle, random seed)
- Live visualization of results with three tabs:
  - Angular Distribution (Cartesian plot)
  - Polar View Angle (360° polar plot)
  - Forward vs Aspect Ratio
- Export plots and data to CSV

### Command-Line Mode

Run simulations from the command line:

```bash
# Run with default parameters
python main.py --cli

# Custom parameters
python main.py --cli --heights 20,40,60 --aperture 100 --rays 100000

# Full parameter specification
python main.py --cli \
  --heights 25,45,75 \
  --aperture 80 \
  --rays 80000 \
  --forward-angle 20 \
  --seed 12345
```

**Command-Line Arguments:**
- `--cli` - Enable command-line mode
- `--heights` - Comma-separated lens heights in μm (default: 25.0,45.0,75.0)
- `--aperture` - Lens aperture diameter in μm (default: 80.0)
- `--rays` - Number of Monte Carlo rays (default: 80000)
- `--forward-angle` - Forward collection half-angle in degrees (default: 20.0)
- `--seed` - Random seed for reproducibility (default: 12345)

## Configuration

### Module Parameters

All configurable parameters are centralized in `config.py`:

#### Material Properties
```python
@dataclass
class Materials:
    n_chip: float = 2.45   # GaN, blue region (approx.)
    n_lens: float = 1.60   # silicone microlens
    n_air: float = 1.00    # ambient
```

#### Simulation Configuration
```python
@dataclass
class SimulationConfig:
    heights_um: list = [25.0, 45.0, 75.0]  # Lens heights (μm)
    aperture_um: float = 80.0               # Aperture diameter (μm)
    num_rays: int = 80000                   # Monte Carlo rays
    theta_forward_deg: float = 20.0         # Forward angle (degrees)
    z_emit: float = -0.5                    # Emitter position (μm)
    random_seed: int = 12345                # Random seed
    max_theta_deg: float = 90.0             # Max histogram angle
    bin_size_deg: float = 1.0               # Histogram bin size
```

## Output Files

The simulation generates the following output files:

### Plots
- `angular_distributions.png` - Angular intensity distribution for different lens heights (Cartesian)
- `polar_angular_distribution.png` - Polar plot showing 360° viewing angle pattern
- `forward_vs_aspect_ratio.png` - Normalized forward intensity vs. aspect ratio (h/w)

### Data Files (CSV)
- `theta_hist_h{height}um.csv` - Angular histogram for each lens height
  - Columns: `theta_deg`, `normalized_intensity`
- `forward_vs_aspect_ratio.csv` - Aspect ratio analysis data
  - Columns: `h_over_w`, `forward_fraction`, `forward_norm`

## Scientific Background

This simulation implements a Monte Carlo ray-tracing approach for analyzing microlens optics in micro-LED displays. The key physics include:

1. **Lambertian Emission**: Rays are generated with a Lambertian angular distribution inside the LED chip
2. **Snell's Law Refraction**: Rays refract at the chip/lens and lens/air interfaces according to Snell's law
3. **Total Internal Reflection**: Rays experiencing TIR are excluded from the analysis
4. **Spherical Cap Geometry**: The microlens is modeled as a spherical cap with height h and aperture diameter w

### Reference
The geometry and parameters are based on:
> T.-H. Su et al., "Synchronous microlens transfer-printing packaging for high-efficiency micro-LED arrays"

## Module Descriptions

### `config.py`
Centralizes all configuration parameters including material properties, geometry settings, and simulation parameters. Uses Python dataclasses for clean, type-annotated configuration.

### `geometry.py`
Handles spherical cap calculations for the microlens geometry. Computes sphere radius and center position from height and aperture.

### `raytracing.py`
Implements core ray-tracing operations:
- Lambertian ray generation
- Ray-plane intersection
- Ray-sphere intersection
- Snell's law vector refraction

### `simulation.py`
Core Monte Carlo simulation engine. Traces rays through the chip/lens/air system and collects output angular distribution.

### `visualization.py`
Post-processing and visualization utilities:
- Angular histogram computation
- Cartesian and polar plotting functions
- Polar plot with 360° viewing angle pattern
- CSV data export

### `gui.py`
Qt6 graphical user interface with:
- Parameter input forms
- Three-tab visualization panel:
  - Angular Distribution (Cartesian)
  - Polar View Angle (360° pattern)
  - Forward vs Aspect Ratio
- Real-time visualization
- Progress tracking
- Export functionality

### `main.py`
Main entry point supporting both GUI and CLI modes with argument parsing.

## Performance Notes

- **Ray Count**: Higher ray counts (>100,000) improve statistical accuracy but increase computation time
- **Multiple Heights**: Simulating multiple lens heights runs sequentially; each height is independent
- **GUI Threading**: The GUI runs simulations in a separate thread to maintain responsiveness
- **Typical Runtime**: ~5-10 seconds per height with 80,000 rays on modern hardware

## Troubleshooting

### Import Errors
If you encounter import errors, ensure all dependencies are installed:
```bash
pip install --upgrade -r requirements.txt
```

### Qt6 Issues
If the GUI fails to launch, verify PyQt6 installation:
```bash
pip uninstall PyQt6
pip install PyQt6
```

### No Rays Escaped
If the simulation reports "No rays escaped into air":
- Check that lens height > 0
- Verify aperture diameter > 0
- Ensure refractive indices are physically reasonable (n_chip > n_lens > n_air)

## License

This code is provided for research and educational purposes.

## Author

Based on the original `microlens_raytracer.py` implementation, restructured into a modular architecture with GUI support.

## Version History

- **v2.1** (2025-11-21) - Added polar plot visualization for viewing angle pattern
- **v2.0** (2025) - Modular architecture with Qt6 GUI
- **v1.0** (Original) - Monolithic command-line implementation
