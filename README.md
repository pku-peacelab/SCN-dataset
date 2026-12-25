# SCN Longitudinal In Vivo Calcium Imaging Dataset

## 1. Overview

This repository provides longitudinal in vivo calcium imaging data and synchronized behavioral annotations from the suprachiasmatic nucleus (SCN) of freely behaving mice.

The dataset includes recordings collected over an approximately 48-hour experimental period from six mice, comprising three Vgat-Cre control mice and three Bmal1 conditional knockout (Bmal1 cKO) mice.

Calcium imaging was performed using a miniature two-photon microscope at a sampling frequency of 2.22 Hz. The dataset contains baseline fluorescence signals, normalized calcium fluorescence signals, behavioral annotations, and corresponding temporal information.

These data provide a resource for investigating SCN neuronal population dynamics, circadian time encoding, and the relationship between neuronal activity and behavioral states under different genetic conditions.

## 2. Repository Structure

| Directory | Contents |
|---|---|
| [data/Control_VgatCre](data/Control_VgatCre/) | Vgat-Cre control recordings |
| [data/Bmal1_KO](data/Bmal1_KO/) | Bmal1 cKO recordings |
| [code/MATLAB](code/MATLAB/) | Calcium imaging analysis |
| [code/Python](code/Python/) | Time and sleep/wake prediction |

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

Each recording contains fluorescence traces, neuronal coordinates and frame-level annotations.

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
| `center` | Neurons × 2, double | Neuron center coordinates (x, y) in µm |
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
    dff = f["dff"][()].T  # frames × neurons
    print(dff.shape)  # (320179, 89)
```

The prediction scripts read the timestamps and sleep labels from the MATLAB table in the same file.

## 7. Prediction example

The example uses all 89 neurons in `Control_Mouse01.mat`. Run the commands from the repository root with Python 3.11 and Git LFS installed.

```sh
git lfs pull --include="data/Control_VgatCre/Control_Mouse01.mat"
python -m pip install -r code/Python/SCN-dataset-HourTimePrediction/requirements.txt -r code/Python/SCN-dataset-MinuteTimePrediction/requirements.txt -r code/Python/SCN-dataset-SleepWakePrediction/requirements.txt
```

Each model uses 20-frame ΔF/F segments and trains for 100 epochs. The scripts save checkpoints, training histories and evaluation metrics in separate directories under `results/Control_Mouse01/`.

```sh
python code/Python/SCN-dataset-HourTimePrediction/src/hour_time_prediction.py --mat-file data/Control_VgatCre/Control_Mouse01.mat --signal dff --n-neurons all --epochs 100 --output results/Control_Mouse01/hour_time_prediction
python code/Python/SCN-dataset-MinuteTimePrediction/src/minute_time_prediction.py --mat-file data/Control_VgatCre/Control_Mouse01.mat --signal dff --n-neurons all --epochs 100 --output results/Control_Mouse01/minute_time_prediction
python code/Python/SCN-dataset-SleepWakePrediction/src/sleep_wake_prediction.py --mat-file data/Control_VgatCre/Control_Mouse01.mat --signal dff --n-neurons all --epochs 100 --output results/Control_Mouse01/sleep_wake_prediction
```

### Test results for Control_Mouse01

| Prediction task | Test accuracy |
|---|---:|
| [Clock hour](code/Python/SCN-dataset-HourTimePrediction/README.md) | 98.31% |
| [Time of day (30-minute groups)](code/Python/SCN-dataset-MinuteTimePrediction/README.md) | 96.80% |
| [Sleep/wake](code/Python/SCN-dataset-SleepWakePrediction/README.md) | 97.78% |

The sleep/wake classifier achieved a ROC AUC of 0.9977. Each model used a stratified random split of segments from this recording (80% training, 20% testing, seed 42). Adjacent segments can occur in different sets. These scores measure performance within one recording. Generalization to other days or animals was not evaluated.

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
