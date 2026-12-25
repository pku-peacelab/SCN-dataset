"""
Hourly time prediction from SCN calcium-imaging recordings.

Hourly labels are extracted directly from label.realtime in the same
MATLAB file as the fluorescence signal. The model is a 1D ResNet.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import random
from pathlib import Path
from typing import Any

import h5py
import numpy as np
import scipy.io
import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, TensorDataset


DEFAULT_SIGNAL = "dff"
DEFAULT_N_NEURONS: int | None = 50
DEFAULT_SEGMENT_LENGTH = 20
DEFAULT_TEST_SIZE = 0.20
DEFAULT_RANDOM_STATE = 42
DEFAULT_BATCH_SIZE = 32
DEFAULT_LEARNING_RATE = 1e-3
DEFAULT_EPOCHS = 20
DEFAULT_OUTPUT = Path("results/hour_time_prediction")



def _table_column(h5, name):
    """Resolve a named column in the SCN MATLAB v7.3 MCOS label table."""
    refs = h5["#subsystem#/MCOS"][()].ravel()
    names = ["".join(map(chr, h5[r][()].ravel())) for r in h5[refs[7]][()].flat]
    columns = h5[refs[2]][()].ravel()
    if len(names) != len(columns) or names.count(name) != 1:
        raise KeyError(f"Cannot identify label.{name} in the MATLAB table.")
    return h5[columns[names.index(name)]]


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _decode_matlab_char_array(value: np.ndarray) -> list[str]:
    """Decode MATLAB character arrays represented as Unicode/uint16 arrays."""
    arr = np.asarray(value)
    if arr.dtype.kind in {"U", "S"}:
        if arr.ndim == 0:
            return [str(arr.item())]
        if arr.ndim == 1:
            return [str(x.decode() if isinstance(x, bytes) else x) for x in arr]
        return ["".join(str(x) for x in row).strip() for row in arr]
    if arr.dtype == np.uint16 or arr.dtype == np.uint8:
        if arr.ndim == 1:
            return ["".join(chr(int(x)) for x in arr if int(x) != 0).strip()]
        return [
            "".join(chr(int(x)) for x in row if int(x) != 0).strip()
            for row in arr
        ]
    return []


def _extract_realtime_from_object(obj: Any) -> Any:
    """Recursively locate the realtime field in scipy-loaded MATLAB structures."""
    if isinstance(obj, dict):
        if "realtime" in obj:
            return obj["realtime"]
        for value in obj.values():
            try:
                found = _extract_realtime_from_object(value)
                if found is not None:
                    return found
            except (KeyError, TypeError, ValueError):
                pass

    if hasattr(obj, "_fieldnames"):
        if "realtime" in obj._fieldnames:
            return getattr(obj, "realtime")
        for field in obj._fieldnames:
            try:
                found = _extract_realtime_from_object(getattr(obj, field))
                if found is not None:
                    return found
            except (KeyError, TypeError, ValueError):
                pass

    arr = np.asarray(obj)
    if arr.dtype.names:
        if "realtime" in arr.dtype.names:
            return arr["realtime"]
        for name in arr.dtype.names:
            try:
                found = _extract_realtime_from_object(arr[name])
                if found is not None:
                    return found
            except (KeyError, TypeError, ValueError):
                pass

    if arr.dtype == object:
        for item in arr.flat:
            try:
                found = _extract_realtime_from_object(item)
                if found is not None:
                    return found
            except (KeyError, TypeError, ValueError):
                pass
    return None


def _read_realtime_hdf5(path: Path) -> Any:
    """Fallback reader for MATLAB v7.3 files."""
    with h5py.File(path, "r") as h5:
        if isinstance(h5.get("label"), h5py.Dataset) and "#subsystem#/MCOS" in h5:
            column = _table_column(h5, "realtime")
            return [h5[r][()].astype("<u2", copy=False).tobytes().decode("utf-16-le").rstrip("\x00")
                    if r else "" for r in column[()].ravel(order="F")]
        matches = []

        def visitor(name, obj):
            if name.split("/")[-1].lower() == "realtime":
                matches.append(obj)

        h5.visititems(visitor)
        if not matches:
            raise KeyError(
                "Could not find a 'realtime' field in the MATLAB label table."
            )

        obj = matches[0]
        if isinstance(obj, h5py.Dataset):
            raw = obj[()]
            if h5py.check_dtype(ref=obj.dtype) is not None:
                decoded = []
                for ref in np.asarray(raw).ravel(order="F"):
                    if not ref:
                        decoded.append("")
                        continue
                    char_data = np.asarray(h5[ref][()])
                    strings = _decode_matlab_char_array(char_data.T)
                    decoded.append(strings[0] if strings else "")
                return decoded
            strings = _decode_matlab_char_array(raw.T if raw.ndim > 1 else raw)
            if strings:
                return strings
            return raw

        if isinstance(obj, h5py.Group):
            # Some MATLAB table encodings store cell-string references in a
            # nested dataset rather than directly on the realtime field.
            for child in obj.values():
                if isinstance(child, h5py.Dataset):
                    raw = child[()]
                    if h5py.check_dtype(ref=child.dtype) is not None:
                        decoded = []
                        for ref in np.asarray(raw).ravel(order="F"):
                            if not ref:
                                decoded.append("")
                            else:
                                strings = _decode_matlab_char_array(
                                    np.asarray(h5[ref][()]).T
                                )
                                decoded.append(strings[0] if strings else "")
                        return decoded
                    strings = _decode_matlab_char_array(
                        raw.T if np.asarray(raw).ndim > 1 else raw
                    )
                    if strings:
                        return strings
        raise ValueError("The MATLAB 'realtime' field could not be decoded.")


def load_realtime(path: Path) -> list[str]:
    """Load label.realtime timestamps from a MATLAB file."""
    try:
        mat = scipy.io.loadmat(path, squeeze_me=True, struct_as_record=False)
        if "label" not in mat:
            raise KeyError("The MAT file does not contain a variable named 'label'.")
        realtime = _extract_realtime_from_object(mat["label"])
        if realtime is None:
            raise KeyError("The 'realtime' field was not found inside label.")
    except (NotImplementedError, ValueError, OSError):
        realtime = _read_realtime_hdf5(path)

    arr = np.asarray(realtime)
    if arr.dtype.kind in {"U", "S"}:
        if arr.ndim == 2 and arr.dtype.kind == "U":
            values = _decode_matlab_char_array(arr)
        else:
            values = [
                x.decode("utf-8") if isinstance(x, bytes) else str(x)
                for x in arr.ravel(order="F")
            ]
    elif arr.dtype == object:
        values = []
        for item in arr.ravel(order="F"):
            item_arr = np.asarray(item)
            if item_arr.dtype.kind in {"U", "S"}:
                decoded = _decode_matlab_char_array(item_arr)
                values.append(decoded[0] if decoded else str(item))
            elif item_arr.dtype in (np.uint16, np.uint8):
                decoded = _decode_matlab_char_array(item_arr)
                values.append(decoded[0] if decoded else "")
            else:
                values.append(str(item))
    else:
        values = _decode_matlab_char_array(arr)

    values = [str(x).strip() for x in values]
    if not values or any(not x for x in values):
        raise ValueError("The realtime timestamp column is empty or contains blank values.")
    return values


def parse_timestamp(value: str) -> dt.datetime:
    """Parse timestamps such as 2024-06-03 13-43-45.847."""
    value = value.strip()
    formats = (
        "%Y-%m-%d %H-%M-%S.%f",
        "%Y-%m-%d %H-%M-%S",
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S",
    )
    for fmt in formats:
        try:
            return dt.datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(
        f"Unsupported timestamp format: {value!r}. "
        "Expected yyyy-MM-dd HH-mm-ss.SSS."
    )


def extract_hour_labels(timestamps: list[str]) -> tuple[np.ndarray, list[dict[str, int]]]:
    """Extract clock hours and encode represented hours as contiguous class indices."""
    parsed = [parse_timestamp(value) for value in timestamps]
    clock_hours = np.asarray([item.hour for item in parsed], dtype=np.int64)
    represented_hours = np.unique(clock_hours)
    labels = np.searchsorted(represented_hours, clock_hours).astype(np.int64)
    mapping = [
        {"class_index": int(index), "hour": int(hour)}
        for index, hour in enumerate(represented_hours)
    ]
    return labels, mapping


def load_fluorescence(path: Path, signal_name: str) -> np.ndarray:
    """Load Fb or dff from a standard MAT or MATLAB v7.3 file."""
    if not path.exists():
        raise FileNotFoundError(f"MAT file not found: {path}")
    try:
        mat = scipy.io.loadmat(path)
        if signal_name not in mat:
            raise KeyError(f"Variable '{signal_name}' not found in {path}")
        signal = np.asarray(mat[signal_name])
    except NotImplementedError:
        with h5py.File(path, "r") as h5:
            if signal_name not in h5:
                raise KeyError(f"Variable '{signal_name}' not found in {path}")
            signal = np.asarray(h5[signal_name][()])
            if signal.ndim == 2:
                signal = signal.T

    signal = np.squeeze(signal)
    if signal.ndim != 2:
        raise ValueError(f"{signal_name} must be a 2D matrix; got {signal.shape}.")
    return signal.astype(np.float32)


def load_inputs(
    mat_file: Path,
    signal_name: str,
    n_neurons: int | None,
) -> tuple[np.ndarray, np.ndarray, int, int]:
    """Load fluorescence and label.realtime, then align frames and timestamps."""
    timestamps = load_realtime(mat_file)
    labels, label_mapping = extract_hour_labels(timestamps)
    fluorescence = load_fluorescence(mat_file, signal_name)

    # Internally use Frames × Neurons.
    if fluorescence.shape[0] == labels.size:
        pass
    elif fluorescence.shape[1] == labels.size:
        fluorescence = fluorescence.T
    else:
        raise ValueError(
            "Fluorescence frame count does not match label.realtime: "
            f"signal shape={fluorescence.shape}, timestamp count={labels.size}."
        )

    available_neurons = fluorescence.shape[1]
    if n_neurons is not None:
        if n_neurons <= 0:
            raise ValueError("--n-neurons must be a positive integer or 'all'.")
        if n_neurons > available_neurons:
            raise ValueError(
                f"Requested {n_neurons} neurons, but only {available_neurons} are available."
            )
        fluorescence = fluorescence[:, :n_neurons]

    if not np.all(np.isfinite(fluorescence)):
        raise ValueError("Fluorescence data contain NaN or infinite values.")

    return fluorescence, labels, available_neurons, label_mapping


def make_segments(
    fluorescence: np.ndarray,
    labels: np.ndarray,
    segment_length: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Create non-overlapping segments and retain segments with a single hour label."""
    segments, segment_labels = [], []
    for start in range(0, fluorescence.shape[0] - segment_length + 1, segment_length):
        end = start + segment_length
        current = labels[start:end]
        if np.all(current == current[0]):
            segments.append(fluorescence[start:end, :])
            segment_labels.append(int(current[0]))

    if not segments:
        raise ValueError("No valid segments were generated. Check timestamps and segment length.")
    return np.asarray(segments, dtype=np.float32), np.asarray(segment_labels, dtype=np.int64)


class ResidualBlock(nn.Module):
    def __init__(self, in_channels: int, out_channels: int, kernel_size: int = 3):
        super().__init__()
        padding = kernel_size // 2
        self.conv1 = nn.Conv1d(in_channels, out_channels, kernel_size, padding=padding)
        self.bn1 = nn.BatchNorm1d(out_channels)
        self.conv2 = nn.Conv1d(out_channels, out_channels, kernel_size, padding=padding)
        self.bn2 = nn.BatchNorm1d(out_channels)
        self.shortcut = (
            nn.Sequential(
                nn.Conv1d(in_channels, out_channels, kernel_size=1),
                nn.BatchNorm1d(out_channels),
            ) if in_channels != out_channels else nn.Identity()
        )

    def forward(self, x):
        residual = self.shortcut(x)
        x = F.relu(self.bn1(self.conv1(x)))
        x = self.bn2(self.conv2(x))
        return F.relu(x + residual)


class TimeSeriesResNet(nn.Module):
    """1D ResNet. Input shape: batch × neurons × time points."""

    def __init__(self, num_classes: int, segment_length: int, n_neurons: int):
        super().__init__()
        self.conv1 = nn.Conv1d(n_neurons, 32, kernel_size=3, padding=1)
        self.bn1 = nn.BatchNorm1d(32)
        self.res_block1 = ResidualBlock(32, 64)
        self.res_block2 = ResidualBlock(64, 128)
        self.pool = nn.MaxPool1d(kernel_size=2)

        pooled_length = segment_length
        for _ in range(3):
            pooled_length //= 2
        if pooled_length < 1:
            raise ValueError("Segment length is too short for three pooling operations.")

        self.fc1 = nn.Linear(128 * pooled_length, 256)
        self.dropout = nn.Dropout(0.5)
        self.fc2 = nn.Linear(256, num_classes)

    def forward(self, x):
        x = self.pool(F.relu(self.bn1(self.conv1(x))))
        x = self.pool(self.res_block1(x))
        x = self.pool(self.res_block2(x))
        x = torch.flatten(x, start_dim=1)
        x = self.dropout(F.relu(self.fc1(x)))
        return self.fc2(x)


def prepare_data(segments, labels, test_size, random_state, batch_size):
    classes, counts = np.unique(labels, return_counts=True)
    if classes.size < 2 or np.any(counts < 2):
        raise ValueError("Each represented hour must contain at least two valid segments.")

    x_train, x_test, y_train, y_test = train_test_split(
        segments, labels, test_size=test_size, random_state=random_state, stratify=labels
    )
    n_neurons = segments.shape[2]
    scaler = StandardScaler()
    x_train = scaler.fit_transform(x_train.reshape(-1, n_neurons)).reshape(
        -1, segments.shape[1], n_neurons
    )
    x_test = scaler.transform(x_test.reshape(-1, n_neurons)).reshape(
        -1, segments.shape[1], n_neurons
    )

    train_ds = TensorDataset(torch.tensor(x_train, dtype=torch.float32),
                             torch.tensor(y_train, dtype=torch.long))
    test_ds = TensorDataset(torch.tensor(x_test, dtype=torch.float32),
                            torch.tensor(y_test, dtype=torch.long))
    return (
        DataLoader(train_ds, batch_size=batch_size, shuffle=True),
        DataLoader(test_ds, batch_size=batch_size, shuffle=False),
        scaler,
    )


def train_model(model, train_loader, test_loader, device, epochs, learning_rate):
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=learning_rate)
    history = []

    for epoch in range(epochs):
        model.train()
        running_loss = 0.0
        for inputs, targets in train_loader:
            inputs = inputs.to(device).transpose(1, 2)
            targets = targets.to(device)
            optimizer.zero_grad()
            outputs = model(inputs)
            loss = criterion(outputs, targets)
            loss.backward()
            optimizer.step()
            running_loss += loss.item()

        mean_loss = running_loss / len(train_loader)
        history.append({"epoch": epoch + 1, "train_loss": mean_loss})
        print(f"Epoch [{epoch + 1}/{epochs}], Loss: {mean_loss:.4f}")

    model.eval()
    correct = total = 0
    with torch.no_grad():
        for inputs, targets in test_loader:
            inputs = inputs.to(device).transpose(1, 2)
            targets = targets.to(device)
            predicted = model(inputs).argmax(dim=1)
            total += targets.size(0)
            correct += (predicted == targets).sum().item()

    accuracy = correct / total if total else float("nan")
    print(f"Test accuracy: {100 * accuracy:.2f}%")
    return history, accuracy


def save_results(output_dir, model, scaler, history, accuracy, label_mapping, config):
    output_dir.mkdir(parents=True, exist_ok=True)
    torch.save({
        "model_state_dict": model.state_dict(),
        "num_classes": config["num_classes"],
        "n_neurons": config["n_neurons"],
        "segment_length": config["segment_length"],
        "label_mapping": label_mapping,
        "config": config,
    }, output_dir / "hour_time_resnet.pt")

    np.savez(output_dir / "standard_scaler.npz",
             mean=scaler.mean_, scale=scaler.scale_, var=scaler.var_)

    with (output_dir / "training_history.json").open("w", encoding="utf-8") as f:
        json.dump({"history": history, "test_accuracy": accuracy, "config": config},
                  f, indent=2, ensure_ascii=False)

    with (output_dir / "hour_label_mapping.json").open("w", encoding="utf-8") as f:
        json.dump(label_mapping, f, indent=2, ensure_ascii=False)


def parse_args():
    parser = argparse.ArgumentParser(description="SCN hourly time prediction using 1D ResNet.")
    parser.add_argument("--mat-file", type=Path, required=True,
                        help="MAT file containing Fb/dff and label.realtime.")
    parser.add_argument("--signal", choices=["Fb", "dff"], default=DEFAULT_SIGNAL)
    parser.add_argument("--n-neurons", default=str(DEFAULT_N_NEURONS),
                        help="Number of leading neurons to use, or 'all'.")
    parser.add_argument("--segment-length", type=int, default=DEFAULT_SEGMENT_LENGTH)
    parser.add_argument("--test-size", type=float, default=DEFAULT_TEST_SIZE)
    parser.add_argument("--random-state", type=int, default=DEFAULT_RANDOM_STATE)
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    parser.add_argument("--learning-rate", type=float, default=DEFAULT_LEARNING_RATE)
    parser.add_argument("--epochs", type=int, default=DEFAULT_EPOCHS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    if args.n_neurons.lower() == "all":
        args.n_neurons = None
    else:
        try:
            args.n_neurons = int(args.n_neurons)
        except ValueError as exc:
            raise SystemExit("--n-neurons must be a positive integer or 'all'.") from exc

    if not 0 < args.test_size < 1:
        raise SystemExit("--test-size must be between 0 and 1.")
    if min(args.epochs, args.batch_size, args.segment_length) <= 0:
        raise SystemExit("Epochs, batch size, and segment length must be positive.")
    return args


def main():
    args = parse_args()
    set_seed(args.random_state)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    fluorescence, labels, available_neurons, label_mapping = load_inputs(
        args.mat_file, args.signal, args.n_neurons
    )
    print(f"Fluorescence shape (frames × neurons): {fluorescence.shape}")
    print(f"Timestamp-derived labels: {labels.shape}")
    print(f"Available neurons: {available_neurons}")
    print(f"Selected neurons: {fluorescence.shape[1]}")
    print(f"Hour-to-class mapping: {label_mapping}")

    segments, segment_labels = make_segments(
        fluorescence, labels, args.segment_length
    )
    print(f"Segment data shape: {segments.shape}")
    print(f"Segment label shape: {segment_labels.shape}")
    print("Segments per hour:",
          dict(zip(*np.unique(segment_labels, return_counts=True))))

    train_loader, test_loader, scaler = prepare_data(
        segments, segment_labels, args.test_size, args.random_state, args.batch_size
    )
    num_classes = int(np.unique(segment_labels).size)
    model = TimeSeriesResNet(
        num_classes=num_classes,
        segment_length=args.segment_length,
        n_neurons=fluorescence.shape[1],
    ).to(device)

    history, accuracy = train_model(
        model, train_loader, test_loader, device, args.epochs, args.learning_rate
    )

    config = {
        "mat_file": str(args.mat_file),
        "signal": args.signal,
        "timestamp_source": "label.realtime",
        "time_label": "clock hour (0–23), repeated hours across dates share a class",
        "hour_label_mapping": label_mapping,
        "n_neurons": int(fluorescence.shape[1]),
        "available_neurons": int(available_neurons),
        "segment_length": int(args.segment_length),
        "test_size": float(args.test_size),
        "random_state": int(args.random_state),
        "batch_size": int(args.batch_size),
        "learning_rate": float(args.learning_rate),
        "epochs": int(args.epochs),
        "num_classes": num_classes,
        "split_strategy": "stratified random segment-level split",
        "model": "1D ResNet",
    }
    save_results(args.output, model, scaler, history, accuracy, label_mapping, config)
    print(f"Results saved to: {args.output.resolve()}")


if __name__ == "__main__":
    main()
