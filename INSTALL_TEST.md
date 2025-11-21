# Installation and Testing Guide

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

If you encounter issues with PyQt6, install packages individually:

```bash
pip install numpy matplotlib
pip install PyQt6
```

### 2. Test CLI Mode

Run a quick test with reduced ray count:

```bash
python main.py --cli --heights 25,45 --aperture 80 --rays 10000
```

Expected output:
- Console output showing simulation progress
- `angular_distributions.png`
- `forward_vs_aspect_ratio.png`
- `theta_hist_h25um.csv`
- `theta_hist_h45um.csv`
- `forward_vs_aspect_ratio.csv`

### 3. Test GUI Mode

Launch the GUI:

```bash
python main.py
```

**Note**: GUI mode requires PyQt6. If not installed, the program will fall back to CLI mode with an error message.

## Verification Checklist

- [x] CLI mode runs successfully
- [x] Output files are generated (PNG and CSV)
- [x] Modular structure works correctly
- [ ] GUI launches (requires PyQt6 installation)
- [ ] GUI parameter inputs work
- [ ] GUI visualization displays correctly
- [ ] GUI export functionality works

## Testing the GUI

If PyQt6 is installed, test the following GUI features:

1. **Parameter Input**
   - Modify lens heights (e.g., "20, 40, 60")
   - Change aperture diameter
   - Adjust number of rays
   - Modify material refractive indices

2. **Run Simulation**
   - Click "Run Simulation" button
   - Observe progress bar
   - Check status messages

3. **View Results**
   - Switch between "Angular Distribution" and "Forward vs Aspect Ratio" tabs
   - Verify plots are displayed correctly

4. **Export Results**
   - Click "Export Results" button
   - Select output directory
   - Verify all files are saved

## Troubleshooting

### PyQt6 Installation Issues

If `pip install PyQt6` fails, try:

```bash
# Update pip first
python -m pip install --upgrade pip

# Install PyQt6
pip install PyQt6

# Or use conda (if using Anaconda)
conda install -c conda-forge pyqt
```

### Import Errors

If you get module import errors:

```bash
# Ensure you're in the correct directory
cd "c:\Users\Administrator\Desktop\james\lens simulation"

# Verify Python can find the modules
python -c "import config; import simulation; print('Modules OK')"
```

### No Output Files

If no output files are generated:
- Check write permissions in the directory
- Verify the simulation completes without errors
- Check the console output for error messages

## Performance Testing

Test with different ray counts to understand performance:

```bash
# Fast test (lower accuracy)
python main.py --cli --heights 25 --rays 1000

# Medium test (good balance)
python main.py --cli --heights 25,45,75 --rays 50000

# High accuracy (slower)
python main.py --cli --heights 25,45,75 --rays 200000
```

## Comparing with Original

To verify results match the original implementation:

```bash
# Run original
python simulation_example.py

# Run new CLI version with same parameters
python main.py --cli --heights 25,45,75 --aperture 80 --rays 80000 --seed 12345
```

Compare the output CSV files and plots to ensure consistency.
