# SCN Hourly Time Prediction from Calcium Imaging

## 1. Overview

This repository provides a deep-learning pipeline for decoding hourly time information from suprachiasmatic nucleus (SCN) neuronal calcium-imaging recordings.

The pipeline uses neuronal fluorescence signals and synchronized timestamps to classify time of day. It supports baseline fluorescence (`Fb`) and normalized calcium fluorescence change (`dff`, ΔF/F) as model inputs. Timestamp information is extracted directly from the `realtime` column of the MATLAB `label` table in the same `.mat` file as the fluorescence signal. No separate hourly-label file is required.

The pipeline extracts the clock-hour field from each timestamp, assigns one of 24 possible hourly classes (00:00–23:00), segments the fluorescence recording into fixed-length windows, standardizes the data, and trains a one-dimensional residual convolutional neural network (1D ResNet). The number of input neurons is configurable.

## 2. Repository Structure

```text
HourTimePrediction/
├── README.md
├── requirements.txt
├── src/
│   └── hour_time_prediction.py
└── docs/
    └── workflow.md
```

## 3. Input Data

The pipeline reads one mouse-level MATLAB `.mat` file containing:

- `Fb`: baseline fluorescence signal;
- `dff`: normalized calcium fluorescence signal (ΔF/F);
- `label`: a MATLAB table containing the `realtime` column.

The fluorescence matrix must be two-dimensional. The pipeline automatically identifies the frame axis by matching its dimensions to the number of timestamps and internally represents the data as **Frames × Neurons**.

The number of recorded neurons may differ between animals. The pipeline can use the first specified number of neurons or all available neurons.

### Timestamp format

The `label.realtime` column must contain one timestamp per imaging frame. The expected format is:

```text
yyyy-MM-dd HH-mm-ss.SSS
```

Example:

```text
2024-06-03 13-43-45.847
```

The date and minute/second fields are used to parse the timestamp. The classification target is extracted from the clock-hour field.

## 4. Hour-Label Construction

For each imaging frame, the hour is extracted from its corresponding `label.realtime` timestamp.

The hour label is an integer from 0 to 23:

- `0`: 00:00–00:59
- `1`: 01:00–01:59
- ...
- `23`: 23:00–23:59

The same clock hour on different dates is assigned to the same class. For example, 08:15 on the first recording day and 08:45 on the second recording day both belong to hour class `8`.

This defines a 24-class time-of-day classification task. The number of classes represented in a particular recording may be fewer than 24 if some hours are absent.

## 5. Temporal Segmentation

The continuous fluorescence recording is divided into non-overlapping segments.

The default segment length is 20 frames. A segment is retained only when all frames within it have the same hourly label. Segments crossing an hourly boundary are excluded.

At a sampling frequency of 2.22 Hz, a 20-frame segment spans approximately 9.01 seconds.

Data dimensions:

- Fluorescence matrix: **Frames × Neurons**
- Segmented data: **Samples × Segment frames × Neurons**
- Model input: **Samples × Neurons × Segment frames**
- Segment labels: one hourly class per sample

## 6. Model Architecture

The classifier is a one-dimensional residual convolutional neural network (1D ResNet).

| Component | Configuration |
|---|---|
| Input | Configurable number of neurons × segment length |
| Initial convolution | `N` input channels to 32 channels |
| Residual block 1 | 32 to 64 channels |
| Residual block 2 | 64 to 128 channels |
| Temporal pooling | Three max-pooling operations |
| Fully connected layer | 256 units |
| Dropout | 0.5 |
| Output layer | One logit per represented hourly class |

The input channel count `N` is determined automatically from the selected number of neurons.

## 7. Training Configuration

| Parameter | Default value |
|---|---:|
| Training set | 80% |
| Test set | 20% |
| Data splitting | Stratified random segment-level split |
| Random seed | 42 |
| Batch size | 32 |
| Optimizer | Adam |
| Learning rate | 0.001 |
| Loss function | Cross-entropy |
| Training epochs | 20 |
| Segment length | 20 frames |
| Sampling frequency | 2.22 Hz |
| Fluorescence input | `dff` |
| Number of neurons | First 50 neurons |

Feature standardization is performed using `StandardScaler`. The scaler is fitted on the training set only and then applied to the test set.

## 8. Installation

Install the required packages:

```bash
pip install -r requirements.txt
```

The pipeline uses NumPy, SciPy, scikit-learn, PyTorch, and h5py. CUDA is used automatically when a compatible GPU is available; otherwise, computation runs on the CPU.

## 9. Usage

Run commands from the repository root directory.

### Use dF/F and the first 50 neurons

```bash
python src/hour_time_prediction.py \
    --mat-file "data/Control_VgatCre/Control_Mouse01.mat" \
    --signal dff \
    --n-neurons 50 \
    --output results/hour_prediction_dff_50 \
    --epochs 20
```

### Use baseline fluorescence and the first 100 neurons

```bash
python src/hour_time_prediction.py \
    --mat-file "data/Control_VgatCre/Control_Mouse01.mat" \
    --signal Fb \
    --n-neurons 100 \
    --output results/hour_prediction_Fb_100 \
    --epochs 20
```

### Use all available neurons

```bash
python src/hour_time_prediction.py \
    --mat-file "data/Control_VgatCre/Control_Mouse01.mat" \
    --signal dff \
    --n-neurons all \
    --output results/hour_prediction_dff_all \
    --epochs 20
```

The MAT file, fluorescence variable, neuron count, segment length, train/test split, random seed, batch size, learning rate, number of epochs, and output directory can be configured through command-line arguments.

## 10. Output Files

Each run generates:

| File | Description |
|---|---|
| `hour_time_resnet.pt` | Trained model weights, model dimensions, label mapping, and run configuration |
| `standard_scaler.npz` | Training-set standardization parameters |
| `training_history.json` | Epoch-wise training loss, test accuracy, and run configuration |
| `hour_label_mapping.json` | Mapping between clock-hour labels and class indices |

Use a separate output directory for each signal type, neuron count, and experimental setting to avoid overwriting previous results.

## 11. Methodological Considerations

### Hourly class definition

Hourly labels are based on the clock hour extracted from each timestamp. The same hour across different dates is treated as the same class, resulting in a time-of-day classification task rather than elapsed-time classification across the full recording.

### Segment selection

Only segments with a uniform hourly label across all frames are retained. Segments spanning an hourly boundary are excluded to avoid ambiguous target assignments.

### Train/test separation

The default implementation uses a stratified random split at the segment level. Since segments originate from the same continuous recording, temporally adjacent segments may be assigned to different subsets. This may introduce temporal dependence between training and test data and can overestimate generalization performance.

For evaluation of generalization to unseen time periods or animals, a chronological split or recording-/animal-level holdout is preferable.

## 12. Reproducibility

For reproducible analyses, retain the output files and report:

- Input MAT file and fluorescence variable (`Fb` or `dff`);
- Number of selected neurons;
- Timestamp source (`label.realtime`);
- Segment length and sampling frequency;
- Train/test split and random seed;
- Batch size, optimizer, learning rate, and number of epochs;
- Python and package versions.

The saved model checkpoint, scaler parameters, label mapping, and training history document the configuration and results of each run.
