# MLspike: Spike Inference from Calcium Imaging Data

## 1. Overview

This folder contains the supplied MLspike MATLAB implementation for estimating neuronal spike activity from calcium fluorescence recordings.

MLspike uses a probabilistic model of calcium dynamics to infer spike trains from noisy calcium signals. Depending on the selected estimation mode, it can return maximum a posteriori (MAP) spike estimates, spike probabilities, or sampled spike trains from the posterior distribution.

The supplied package includes the MLspike code (`MLspike/`) and its required Brick MATLAB toolbox (`brick/`).

## 2. Repository Structure

```text
MLspike/
├── README.md
├── MLspike/
│   ├── tps_mlspikes.m
│   ├── spk_est.m
│   ├── spk_autocalibration.m
│   ├── spk_autosigma.m
│   ├── spk_calcium.m
│   ├── spk_gentrain.m
│   ├── spk_display.m
│   ├── spk_demo.m
│   ├── spk_demoGUI.m
│   └── ...
└── brick/
    ├── README.md
    ├── Contents.m
    └── ...
```

`MLspike/` contains the spike inference and calcium-modeling functions. `brick/` contains general MATLAB utility functions required by MLspike.

## 3. Main Functions

| Function | Purpose |
|---|---|
| `tps_mlspikes` | Core function for estimating spikes from calcium fluorescence or predicting fluorescence from spike trains |
| `spk_est` | Wrapper around `tps_mlspikes` for spike estimation |
| `spk_autocalibration` | Estimates physiological parameters, including single-spike amplitude and decay time constant |
| `spk_autosigma` | Estimates the noise parameter |
| `spk_calcium` | Generates simulated calcium signals from spike trains |
| `spk_gentrain` | Generates simulated spike trains |
| `spk_display` | Displays spike trains and calcium signals |
| `spk_calibration` | Estimates model parameters using known spike trains and calcium recordings |

## 4. Requirements and Installation

- MATLAB.
- The included Brick toolbox.
- Add the two top-level folders `MLspike/` and `brick/` to the MATLAB path. Do not add only their subfolders.

From the directory containing both folders, run:

```matlab
addpath(genpath('MLspike'));
addpath(genpath('brick'));
```

The original MLspike documentation specifically instructs users to add the `MLspike` and `brick` folders to the MATLAB path, rather than their subfolders. If using the supplied `genpath` commands, verify that no unwanted nested paths cause function-name conflicts.

## 5. Getting Started

### 5.1 Obtain default parameters

```matlab
par = tps_mlspikes('par');
```

The acquisition time step `par.dt` must be specified. It is the time between consecutive calcium imaging frames, in seconds.

For example, for data acquired at 2.22 Hz:

```matlab
par.dt = 1/2.22;
```

### 5.2 Estimate spikes from a calcium trace

```matlab
% calcium_trace is a vector containing one fluorescence trace
par = tps_mlspikes('par');

% Set the acquisition time step in seconds
par.dt = 1/2.22;

% Example physiological parameters.
% These values are illustrative and must be selected or calibrated
% for the indicator, preparation, and recording conditions.
par.a = 0.07;
par.tau = 1.0;

% Estimate spike activity
[spikes, fit, drift] = spk_est(calcium_trace, par);
```

The example values for `par.a` and `par.tau` are illustrative values from the supplied demo, not universal settings for all datasets. They should not be copied into an analysis without validation.

### 5.3 Run the demonstration

The supplied demonstration script generates simulated spike trains and calcium signals, then demonstrates spike estimation and parameter auto-calibration.

```matlab
spk_demo
```

The graphical demonstration can be launched with:

```matlab
spk_demoGUI
```

## 6. Input and Output

### Input

The main input is a calcium fluorescence trace represented as a vector, an array with one trace per column, or a cell array of traces.

The fluorescence signal can be the raw signal or a signal divided by its average value. The signal baseline should not be subtracted to a value around zero; the algorithm documentation states that this can cause the estimation to fail.

### Output

Depending on the selected estimation mode and function call, outputs can include:

- estimated spike trains or spike counts;
- spike probabilities;
- fitted calcium fluorescence traces;
- estimated baseline drift;
- estimated model parameters.

See the help text of `tps_mlspikes`, `spk_est`, and the supplied `spk_demo.m` for details.

## 7. Parameter Selection and Autocalibration

MLspike requires parameters describing the relationship between neuronal spikes and calcium fluorescence dynamics. Important parameters include:

- `dt`: acquisition time step, in seconds;
- `a`: fluorescence amplitude associated with one spike;
- `tau`: calcium decay time constant;
- `sigma`: noise level;
- `saturation`: calcium indicator saturation parameter;
- `drift`: baseline drift model.

The package includes auto-calibration functions for selected parameters. The original MLspike documentation notes that auto-calibration works best with high-quality recordings in which single-spike transients are clearly identifiable. For low- or moderate-quality recordings, manually selected parameters or values supported by the relevant literature may be preferable.

Parameter selection should be validated for the specific calcium indicator and recording conditions.

## 8. Reproducibility Notes

- Record the MATLAB release and the exact MLspike and Brick versions used.
- Record the sampling interval (`dt`) and all model parameters.
- Document whether parameters were manually specified or estimated using auto-calibration.
- Validate inferred spike activity against representative fluorescence traces and, where available, independent ground-truth measurements.
- Do not assume that parameters from the demonstration script are appropriate for experimental data.

## 9. Original Documentation and Citation

The supplied `MLspike/README.md`, `brick/README.md`, demo scripts, and MATLAB function help provide additional documentation.

When using MLspike, cite the original publication:

Deneux, T., et al. (2016). **Accurate spike estimation from noisy calcium signals.** *Nature Communications*, 7, 12190. https://doi.org/10.1038/ncomms12190

The Brick toolbox is a dependency of MLspike and is included in this package. Retain its original README and attribution information.

## 10. Contact

For questions about the project-specific use of MLspike in the associated SCN study, contact the corresponding authors of that study.
