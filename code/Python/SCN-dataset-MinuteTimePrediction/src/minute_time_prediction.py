"""
SCN calcium-imaging time classification using a one-dimensional residual CNN.

The pipeline reads a fluorescence matrix and the corresponding `label.realtime`
timestamps from one MATLAB file, constructs time classes, extracts fixed-length
segments, and trains/evaluates a 1D residual convolutional neural network.
"""

from __future__ import annotations

import argparse
import json
import os
import random
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
import scipy.io
import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, TensorDataset


# ---------------------------------------------------------------------
# 1. Configuration
# ---------------------------------------------------------------------

FLUORESCENCE_MAT = Path("data/Control_VgatCre/Control_Mouse01.mat")
FLUORESCENCE_VARIABLE = "dff"

N_NEURONS = 50  # Set to None to use all available neurons.
SEGMENT_LENGTH = 20
TIME_LABEL_GROUP_SIZE = 30

TEST_SIZE = 0.20
RANDOM_STATE = 42
BATCH_SIZE = 32
LEARNING_RATE = 1e-3
NUM_EPOCHS = 20
NUM_WORKERS = 0

OUTPUT_DIR = Path("results/minute_time_prediction")


# ---------------------------------------------------------------------
# 2. Reproducibility
# ---------------------------------------------------------------------


def _table_column(h5, name):
    """Resolve a named column in the SCN MATLAB v7.3 MCOS label table."""
    refs = h5["#subsystem#/MCOS"][()].ravel()
    names = ["".join(map(chr, h5[r][()].ravel())) for r in h5[refs[7]][()].flat]
    columns = h5[refs[2]][()].ravel()
    if len(names) != len(columns) or names.count(name) != 1:
        raise KeyError(f"Cannot identify label.{name} in the MATLAB table.")
    return h5[columns[names.index(name)]]


def set_seed(seed: int = RANDOM_STATE) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


# ---------------------------------------------------------------------
# 3. Load calcium imaging data and time labels
# ---------------------------------------------------------------------

def _decode_matlab_char_array(arr: np.ndarray) -> str:
    """Decode a MATLAB char array stored as UTF-16 code units."""
    values = np.asarray(arr).squeeze()
    if values.dtype.kind in ("u", "i"):
        return "".join(chr(int(x)) for x in values.flatten(order="F") if int(x) != 0)
    return str(values.item() if values.ndim == 0 else values)


def _read_hdf5_matlab_cell_strings(dataset, h5file) -> list[str]:
    """Read a MATLAB v7.3 cell array of character arrays using HDF5 references."""
    refs = np.asarray(dataset)
    strings = []
    for ref in refs.flatten(order="F"):
        if not ref:
            strings.append("")
            continue
        strings.append(_decode_matlab_char_array(h5file[ref][()]))
    return strings


def _load_realtime_from_v73(mat_path: Path) -> list[str]:
    """
    Read label.realtime from a MATLAB v7.3 file.
    MATLAB tables are stored as HDF5 groups; realtime is expected to be
    a cell array whose elements reference MATLAB char arrays.
    """
    import h5py

    with h5py.File(mat_path, "r") as h5:
        if "label" not in h5:
            raise KeyError("Variable 'label' not found in the MAT file.")
        label_group = h5["label"]
        if isinstance(label_group, h5py.Dataset) and "#subsystem#/MCOS" in h5:
            return _read_hdf5_matlab_cell_strings(_table_column(h5, "realtime"), h5)
        if "realtime" not in label_group:
            raise KeyError(
                "Could not find label/realtime in this v7.3 MAT file. "
                "Inspect the table layout with h5py or export label.realtime from MATLAB."
            )
        return _read_hdf5_matlab_cell_strings(label_group["realtime"], h5)


def _load_realtime_from_v5(mat_path: Path) -> list[str]:
    """Read label.realtime from a pre-v7.3 MAT file using scipy."""
    mat = scipy.io.loadmat(mat_path, simplify_cells=True)
    if "label" not in mat:
        raise KeyError("Variable 'label' not found in the MAT file.")
    label = mat["label"]

    # Depending on MATLAB/Python conversion, a table may appear as a dict,
    # structured array, or object with named fields.
    if isinstance(label, dict) and "realtime" in label:
        values = label["realtime"]
    elif getattr(label, "dtype", None) is not None and label.dtype.names and "realtime" in label.dtype.names:
        values = label["realtime"]
    else:
        raise TypeError(
            "Could not extract the 'realtime' column from this MAT-file table "
            "with scipy. If this is a MATLAB table, export label.realtime to a "
            "cell/string variable from MATLAB, or save the file as v7.3 and use "
            "the HDF5 reader."
        )

    values = np.asarray(values).reshape(-1)
    return [str(v) for v in values]


def parse_realtime_strings(realtime: list[str]) -> Tuple[np.ndarray, np.ndarray]:
    """
    Parse timestamps such as '2024-06-03 13-43-45.847' and extract
    clock-hour and clock-minute values for the original time-label encoding.
    """
    from datetime import datetime

    hours = np.empty(len(realtime), dtype=np.int64)
    minutes = np.empty(len(realtime), dtype=np.int64)
    fmt = "%Y-%m-%d %H-%M-%S.%f"

    for i, value in enumerate(realtime):
        value = str(value).strip()
        try:
            dt = datetime.strptime(value, fmt)
        except ValueError as exc:
            raise ValueError(
                f"Cannot parse label.realtime[{i}]={value!r}. "
                "Expected format like '2024-06-03 13-43-45.847'."
            ) from exc
        hours[i] = dt.hour
        minutes[i] = dt.minute

    return hours, minutes


def load_matlab_inputs(
    fluorescence_path: Path,
    fluorescence_variable: str = FLUORESCENCE_VARIABLE,
    n_neurons: int | None = N_NEURONS,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Load the selected fluorescence variable and label.realtime from one MAT file.
    The timestamp string is parsed to extract hour and minute for each frame.
    Supports standard MAT files (via scipy) and MATLAB v7.3 files (via h5py).
    """
    if not fluorescence_path.exists():
        raise FileNotFoundError(f"MAT file not found: {fluorescence_path}")

    try:
        mat = scipy.io.loadmat(fluorescence_path)
        if fluorescence_variable not in mat:
            raise KeyError(f"Variable '{fluorescence_variable}' not found in {fluorescence_path}")
        fluorescence = np.asarray(mat[fluorescence_variable]).T
        realtime = _load_realtime_from_v5(fluorescence_path)
    except NotImplementedError:
        import h5py
        with h5py.File(fluorescence_path, "r") as h5:
            if fluorescence_variable not in h5:
                raise KeyError(f"Variable '{fluorescence_variable}' not found in {fluorescence_path}")
            fluorescence = np.asarray(h5[fluorescence_variable][()]).T
        realtime = _load_realtime_from_v73(fluorescence_path)

    available_neurons = fluorescence.shape[1]
    if n_neurons is not None:
        if n_neurons <= 0:
            raise ValueError("n_neurons must be a positive integer or None (all neurons).")
        if n_neurons > available_neurons:
            raise ValueError(
                f"Requested {n_neurons} neurons, but the selected signal contains "
                f"only {available_neurons} neurons."
            )
        fluorescence = fluorescence[:, :n_neurons]
    hours, minutes = parse_realtime_strings(realtime)

    if fluorescence.ndim != 2:
        raise ValueError(f"Expected a 2D fluorescence matrix, got {fluorescence.shape}")
    if fluorescence.shape[0] != len(realtime):
        raise ValueError(
            "Frame/time-label length mismatch: "
            f"fluorescence frames={fluorescence.shape[0]}, realtime labels={len(realtime)}"
        )
    return fluorescence.astype(np.float32), hours, minutes


# ---------------------------------------------------------------------
# 4. Convert hour/minute pairs into classification labels
# ---------------------------------------------------------------------

def encode_time_labels(
    hours: np.ndarray,
    minutes: np.ndarray,
    group_size: int = TIME_LABEL_GROUP_SIZE,
) -> Tuple[np.ndarray, Dict[Tuple[float, float], int]]:
    """
    Assign first-seen integer IDs to unique (hour, minute) pairs, then group
    consecutive IDs using integer division (`class_id = pair_id // group_size`).
    """
    if hours.size != minutes.size:
        raise ValueError("hours and minutes must have the same number of elements.")
    if group_size <= 0:
        raise ValueError("group_size must be a positive integer.")

    label_map: Dict[Tuple[float, float], int] = {}
    pair_ids = np.empty(hours.size, dtype=np.int64)

    for i, (hour, minute) in enumerate(zip(hours, minutes)):
        key = (float(hour), float(minute))
        if key not in label_map:
            label_map[key] = len(label_map)
        pair_ids[i] = label_map[key]

    # Convert consecutive unique time-pair IDs into grouped time classes.
    class_labels = pair_ids // group_size
    return class_labels.astype(np.int64), label_map


# ---------------------------------------------------------------------
# 5. Segment fluorescence data by time class
# ---------------------------------------------------------------------

def make_segments(
    fluorescence: np.ndarray,
    labels: np.ndarray,
    segment_length: int = SEGMENT_LENGTH,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Create non-overlapping segments and retain only those whose frames all
    share the same target time class.
    """
    if fluorescence.shape[0] != labels.size:
        raise ValueError("Fluorescence frame count and label count do not match.")
    if segment_length <= 0:
        raise ValueError("segment_length must be positive.")

    segments = []
    segment_labels = []

    for start in range(0, fluorescence.shape[0] - segment_length + 1, segment_length):
        end = start + segment_length
        segment_label = labels[start:end]
        if np.all(segment_label == segment_label[0]):
            segments.append(fluorescence[start:end, :])
            segment_labels.append(segment_label[0])

    if not segments:
        raise ValueError(
            "No valid segments were created. Check label encoding and segment length."
        )

    return np.stack(segments).astype(np.float32), np.asarray(segment_labels, dtype=np.int64)


# ---------------------------------------------------------------------
# 6. Residual 1D CNN
# ---------------------------------------------------------------------

class ResidualBlock(nn.Module):
    def __init__(self, in_channels: int, out_channels: int,
                 kernel_size: int = 3, padding: int = 1):
        super().__init__()
        self.conv1 = nn.Conv1d(in_channels, out_channels, kernel_size, padding=padding)
        self.bn1 = nn.BatchNorm1d(out_channels)
        self.conv2 = nn.Conv1d(out_channels, out_channels, kernel_size, padding=padding)
        self.bn2 = nn.BatchNorm1d(out_channels)

        if in_channels != out_channels:
            self.shortcut = nn.Sequential(
                nn.Conv1d(in_channels, out_channels, kernel_size=1),
                nn.BatchNorm1d(out_channels),
            )
        else:
            self.shortcut = nn.Identity()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        residual = self.shortcut(x)
        x = F.relu(self.bn1(self.conv1(x)))
        x = self.bn2(self.conv2(x))
        return F.relu(x + residual)


class TimeSeriesResNet(nn.Module):
    """1D residual CNN. Input shape: batch × neurons × time."""

    def __init__(self, num_classes: int, segment_length: int, n_neurons: int):
        super().__init__()
        self.conv1 = nn.Conv1d(n_neurons, 32, kernel_size=3, padding=1)
        self.bn1 = nn.BatchNorm1d(32)
        self.res_block1 = ResidualBlock(32, 64)
        self.res_block2 = ResidualBlock(64, 128)
        self.pool = nn.MaxPool1d(kernel_size=2)

        # Three pooling operations reduce the temporal dimension by 2^3.
        pooled_length = segment_length
        for _ in range(3):
            pooled_length = pooled_length // 2
        if pooled_length < 1:
            raise ValueError("segment_length is too short for three pooling operations.")

        self.fc1 = nn.Linear(128 * pooled_length, 256)
        self.dropout = nn.Dropout(0.5)
        self.fc2 = nn.Linear(256, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = F.relu(self.bn1(self.conv1(x)))
        x = self.pool(x)
        x = self.res_block1(x)
        x = self.pool(x)
        x = self.res_block2(x)
        x = self.pool(x)
        x = torch.flatten(x, start_dim=1)
        x = F.relu(self.fc1(x))
        x = self.dropout(x)
        return self.fc2(x)


# ---------------------------------------------------------------------
# 7. Prepare train/test datasets
# ---------------------------------------------------------------------

def prepare_dataloaders(
    segments: np.ndarray,
    segment_labels: np.ndarray,
    test_size: float = TEST_SIZE,
    random_state: int = RANDOM_STATE,
    batch_size: int = BATCH_SIZE,
):
    """Random stratified split and train-set-only feature standardization."""
    unique_classes, class_counts = np.unique(segment_labels, return_counts=True)
    if unique_classes.size < 2:
        raise ValueError("At least two target classes are required.")
    if np.any(class_counts < 2):
        raise ValueError(
            "Stratified train/test split requires at least two segments per class. "
            "Some classes have fewer than two segments."
        )

    X_train, X_test, y_train, y_test = train_test_split(
        segments,
        segment_labels,
        test_size=test_size,
        random_state=random_state,
        stratify=segment_labels,
    )

    n_neurons = segments.shape[2]
    scaler = StandardScaler()

    # Fit scaler on training data only; apply same transform to test data.
    X_train = scaler.fit_transform(X_train.reshape(-1, n_neurons)).reshape(
        -1, segments.shape[1], n_neurons
    )
    X_test = scaler.transform(X_test.reshape(-1, n_neurons)).reshape(
        -1, segments.shape[1], n_neurons
    )

    train_dataset = TensorDataset(
        torch.tensor(X_train, dtype=torch.float32),
        torch.tensor(y_train, dtype=torch.long),
    )
    test_dataset = TensorDataset(
        torch.tensor(X_test, dtype=torch.float32),
        torch.tensor(y_test, dtype=torch.long),
    )

    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    test_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False)

    return train_loader, test_loader, scaler, X_train.shape[2]


# ---------------------------------------------------------------------
# 8. Train and evaluate
# ---------------------------------------------------------------------

def train_model(model, train_loader, test_loader, device, num_epochs=NUM_EPOCHS):
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=LEARNING_RATE)

    history = []
    for epoch in range(num_epochs):
        model.train()
        running_loss = 0.0

        for inputs, targets in train_loader:
            inputs = inputs.to(device).transpose(1, 2)  # B × Neurons × Time
            targets = targets.to(device)

            optimizer.zero_grad()
            logits = model(inputs)
            loss = criterion(logits, targets)
            loss.backward()
            optimizer.step()
            running_loss += loss.item()

        mean_loss = running_loss / max(len(train_loader), 1)
        history.append({"epoch": epoch + 1, "train_loss": mean_loss})
        print(f"Epoch [{epoch + 1}/{num_epochs}] - train loss: {mean_loss:.4f}")

    model.eval()
    correct = 0
    total = 0
    with torch.no_grad():
        for inputs, targets in test_loader:
            inputs = inputs.to(device).transpose(1, 2)
            targets = targets.to(device)
            logits = model(inputs)
            predictions = logits.argmax(dim=1)
            total += targets.size(0)
            correct += (predictions == targets).sum().item()

    accuracy = correct / total if total else float("nan")
    print(f"Test accuracy: {accuracy * 100:.2f}% ({correct}/{total})")
    return history, accuracy


# ---------------------------------------------------------------------
# 9. Save model, scaler, labels, and run metadata
# ---------------------------------------------------------------------

def save_results(output_dir: Path, model, scaler, history, accuracy,
                 label_map, segment_labels, config: dict):
    output_dir.mkdir(parents=True, exist_ok=True)

    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "num_classes": int(np.unique(segment_labels).size),
            "segment_length": SEGMENT_LENGTH,
            "n_neurons": int(config["n_neurons"]),
            "label_map": label_map,
            "config": config,
        },
        output_dir / "minute_time_resnet.pt",
    )

    # Save scaler parameters for applying the same transformation at inference.
    np.savez(
        output_dir / "standard_scaler.npz",
        mean=scaler.mean_,
        scale=scaler.scale_,
        var=scaler.var_,
    )

    with open(output_dir / "training_history.json", "w", encoding="utf-8") as f:
        json.dump(
            {"history": history, "test_accuracy": accuracy, "config": config},
            f,
            indent=2,
            ensure_ascii=False,
        )

    # Store the mapping from source (hour, minute) pairs to integer IDs.
    mapping = [
        {"hour": key[0], "minute": key[1], "pair_id": value,
         "class_id": value // TIME_LABEL_GROUP_SIZE}
        for key, value in label_map.items()
    ]
    with open(output_dir / "time_label_mapping.json", "w", encoding="utf-8") as f:
        json.dump(mapping, f, indent=2, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(description="Train SCN minute/time prediction ResNet.")
    parser.add_argument("--mat-file", type=Path, default=FLUORESCENCE_MAT,
                        help="MAT file containing Fb/dff and label.realtime")
    parser.add_argument("--signal", choices=["Fb", "dff"], default=FLUORESCENCE_VARIABLE,
                        help="Fluorescence variable to use as model input")
    default_neuron_count = "all" if N_NEURONS is None else str(N_NEURONS)
    parser.add_argument("--n-neurons", default=default_neuron_count,
                        help="Number of first neurons to use, or 'all' for all neurons")
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--epochs", type=int, default=NUM_EPOCHS)
    args = parser.parse_args()
    selected_n_neurons = None if args.n_neurons.lower() == "all" else int(args.n_neurons)

    set_seed()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    fluorescence, hours, minutes = load_matlab_inputs(
        args.mat_file,
        fluorescence_variable=args.signal,
        n_neurons=selected_n_neurons,
    )
    actual_n_neurons = fluorescence.shape[1]
    print(f"Selected signal: {args.signal}")
    print(f"Selected neurons: {actual_n_neurons}")
    print(f"Fluorescence shape (frames × neurons): {fluorescence.shape}")
    print(f"Time-label vectors: hours={hours.shape}, minutes={minutes.shape}")

    frame_labels, label_map = encode_time_labels(hours, minutes)
    print(f"Unique (hour, minute) pairs: {len(label_map)}")
    print(f"Target classes after grouping: {len(np.unique(frame_labels))}")

    segments, segment_labels = make_segments(
        fluorescence, frame_labels, SEGMENT_LENGTH
    )
    print(f"Segments: {segments.shape}")
    print(f"Segment labels: {segment_labels.shape}")
    print("Segments per class:", dict(zip(*np.unique(segment_labels, return_counts=True))))

    train_loader, test_loader, scaler, n_neurons = prepare_dataloaders(
        segments, segment_labels
    )

    num_classes = int(np.unique(segment_labels).size)
    model = TimeSeriesResNet(
        num_classes=num_classes,
        segment_length=SEGMENT_LENGTH,
        n_neurons=n_neurons,
    ).to(device)

    history, accuracy = train_model(
        model, train_loader, test_loader, device, num_epochs=args.epochs
    )

    config = {
        "mat_file": str(args.mat_file),
        "fluorescence_variable": args.signal,
        "time_source": "label.realtime column in the same MAT file",
        "timestamp_format": "yyyy-MM-dd HH-mm-ss.SSS",
        "n_neurons": int(actual_n_neurons),
        "segment_length_frames": SEGMENT_LENGTH,
        "time_label_group_size": TIME_LABEL_GROUP_SIZE,
        "sampling_frequency_hz": 2.22,
        "test_size": TEST_SIZE,
        "random_state": RANDOM_STATE,
        "batch_size": BATCH_SIZE,
        "learning_rate": LEARNING_RATE,
        "num_epochs": args.epochs,
        "split_strategy": "random stratified segment-level split",
    }
    save_results(
        args.output, model, scaler, history, accuracy,
        label_map, segment_labels, config
    )
    print(f"Results saved to: {args.output.resolve()}")


if __name__ == "__main__":
    main()
