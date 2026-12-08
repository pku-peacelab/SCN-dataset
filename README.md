# SCN Longitudinal In Vivo Calcium Imaging Dataset

## 1. Overview

This repository provides longitudinal in vivo calcium imaging data and synchronized behavioral annotations from the suprachiasmatic nucleus (SCN) of freely behaving mice.

The dataset includes recordings collected over an approximately 48-hour experimental period from six mice, comprising three Vgat-Cre control mice and three Bmal1 conditional knockout (Bmal1 cKO) mice.

Calcium imaging was performed using a miniature two-photon microscope at a sampling frequency of 2.22 Hz. The dataset contains baseline fluorescence signals, normalized calcium fluorescence signals, behavioral annotations, and corresponding temporal information.

These data provide a resource for investigating SCN neuronal population dynamics, circadian time encoding, and the relationship between neuronal activity and behavioral states under different genetic conditions.

## 2. Repository Structure

The repository is organized as follows:

```text
SCN-dataset/
│
├── data/
│   ├── Control_VgatCre/
│   │   ├── Control_Mouse01.mat
│   │   ├── Control_Mouse02.mat
│   │   └── Control_Mouse03.mat
│   │
│   └── Bmal1_KO/
│       ├── Bmal1_cKO_Mouse01.mat
│       ├── Bmal1_cKO_Mouse02.mat
│       └── Bmal1_cKO_Mouse03.mat
│
├── code/
│   ├── MATLAB/
│   └── Python/
│
├── docs/
│
├── .gitattributes
└── README.md
```

Large MATLAB files (`.mat`) are managed using Git Large File Storage (Git LFS).

## 3. Experimental Groups

The dataset contains six individual animals divided into two experimental groups:

| Group | Number of animals | Description |
|---|---:|---|
| Vgat-Cre control | 3 | Vgat-Cre control mice |
| Bmal1 cKO | 3 | Bmal1 conditional knockout mice |
| Total | 6 | Six individual animals |

Each MATLAB file corresponds to one individual mouse.

## 4. Experimental Overview

- **Brain region:** Suprachiasmatic nucleus (SCN).
- **Experimental preparation:** Freely behaving mice.
- **Imaging technique:** In vivo miniature two-photon calcium imaging.
- **Experimental period:** Approximately 48 hours.
- **Sampling frequency:** 2.22 Hz.
- **Control group:** Vgat-Cre mice.
- **Experimental group:** Bmal1 conditional knockout mice.
- **Data modalities:** Calcium fluorescence signals, behavioral annotations, and temporal information.

Calcium imaging recordings were collected alongside behavioral monitoring, allowing neuronal activity to be examined in relation to behavioral states and temporal patterns.

## 5. Data Description

Each MATLAB `.mat` file contains three primary variables: `Fb`, `dff`, and `label`.

### 5.1 Calcium Fluorescence Data

The variables `Fb` and `dff` are stored as numerical matrices.

| Variable | Description | Data type |
|---|---|---|
| `Fb` | Baseline fluorescence signal | Double |
| `dff` | Normalized calcium fluorescence signal (ΔF/F) | Double |

Both matrices follow the same organization:

**Frames × Neurons**

- Rows represent imaging frames.
- Columns represent individual recorded neurons.
- The number of recorded neurons varies across animals.
- The total number of imaging frames may also vary across recordings.
- Sampling frequency: 2.22 Hz.

For example, in `Control_Mouse01.mat`, both `Fb` and `dff` have dimensions of 320,179 × 89, corresponding to 320,179 imaging frames and 89 recorded neurons.

### 5.2 Behavioral and Temporal Annotations

The variable `label` is stored as a MATLAB table containing six columns:

| Variable | Description | Data type |
|---|---|---|
| `realtime` | Real-time timestamp associated with each imaging frame | Cell |
| `sleeping` | Sleep-state annotation | Binary (0/1) |
| `drinking` | Drinking behavior annotation | Binary (0/1) |
| `eating` | Eating behavior annotation | Binary (0/1) |
| `grooming` | Grooming behavior annotation | Binary (0/1) |
| `moving` | Movement behavior annotation | Binary (0/1) |

The five behavioral annotation columns use binary encoding:

- `1`: The animal is engaged in the corresponding behavior.
- `0`: The animal is not engaged in the corresponding behavior.

The `realtime` variable contains timestamps in the following format:

`yyyy-MM-dd HH-mm-ss.SSS`

Example:

`2024-06-03 13-43-45.847`

Each row corresponds to an imaging time point. Behavioral annotations and timestamps are aligned with the corresponding calcium imaging frames.

### 5.3 Summary of Data Variables

| Variable | Format | Description |
|---|---|---|
| `Fb` | Frames × Neurons, double | Baseline fluorescence |
| `dff` | Frames × Neurons, double | Normalized calcium fluorescence |
| `label` | MATLAB table, Frames × 6 | Behavioral and temporal annotations |

## 6. Data Loading and Access

All experimental data are provided in MATLAB `.mat` format.

### 6.1 Loading Data in MATLAB

```matlab
% Load an individual Vgat-Cre control mouse
data = load('data/Control_VgatCre/Control_Mouse01.mat');

% Access calcium fluorescence data
Fb = data.Fb;
dff = data.dff;

% Access behavioral and temporal annotations
label = data.label;

% Inspect variable dimensions
size(Fb)
size(dff)
size(label)

% Inspect the behavioral annotation table
head(label)
```

To inspect the variables stored in a MAT file:

```matlab
whos('-file', 'data/Control_VgatCre/Control_Mouse01.mat')
```

### 6.2 Loading Data in Python

For MATLAB v7.3 files, which use the HDF5 format, the data can be accessed using `h5py`.

```python
import h5py

file_path = 'data/Control_VgatCre/Control_Mouse01.mat'

with h5py.File(file_path, 'r') as f:
    print(list(f.keys()))
```

MATLAB tables and cell arrays may require additional interpretation when loaded into Python.

## 7. Reproducibility and Analysis

This repository is intended to support independent analysis and further investigation of SCN neuronal calcium dynamics.

Analysis scripts associated with the study will be organized in the `code/` directory.

The accompanying code and documentation will provide information about calcium signal processing, behavioral analysis, temporal alignment, and statistical procedures.

## 8. Related Publication

This dataset is associated with the following publication:

**Coordinated fast and slow Ca²⁺ dynamics in the suprachiasmatic nucleus predict time across multiple timescales.**

- Publication status: Accepted.
- Journal: To be added.
- Publication DOI: To be added.

## 9. Data Availability and Citation

The dataset is maintained in the following GitHub repository:

https://github.com/pku-peacelab/SCN-dataset

Dataset DOI: To be added after formal data archiving.

Please cite the associated publication and the dataset when using these data in scientific work.

## 10. Contact

For questions regarding the dataset, experimental procedures, or data interpretation, please contact the corresponding authors of the associated publication.