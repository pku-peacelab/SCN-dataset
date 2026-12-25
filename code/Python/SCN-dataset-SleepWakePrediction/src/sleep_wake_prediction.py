#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Sleep/wake classification from SCN calcium-imaging data using a 1D CNN.

The fluorescence signal (Fb or dff) and behavioral labels are read from
the same MATLAB file. Behavioral labels are extracted from label.sleeping.

Label convention:
    0 = Wake
    1 = Sleep
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import scipy.io
import torch
import torch.nn as nn
from sklearn.metrics import accuracy_score, confusion_matrix, roc_auc_score
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, TensorDataset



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


def find_field(obj: Any, field_name: str):
    """Recursively find a named field in scipy-loaded MATLAB structures."""
    if isinstance(obj, dict):
        if field_name in obj:
            return obj[field_name]
        for value in obj.values():
            found = find_field(value, field_name)
            if found is not None:
                return found

    if hasattr(obj, "_fieldnames"):
        if field_name in obj._fieldnames:
            return getattr(obj, field_name)
        for name in obj._fieldnames:
            found = find_field(getattr(obj, name), field_name)
            if found is not None:
                return found

    arr = np.asarray(obj)
    if arr.dtype.names:
        if field_name in arr.dtype.names:
            return arr[field_name]
        for name in arr.dtype.names:
            found = find_field(arr[name], field_name)
            if found is not None:
                return found

    if arr.dtype == object:
        for item in arr.flat:
            found = find_field(item, field_name)
            if found is not None:
                return found
    return None


def load_mat_file(mat_path: Path, signal_name: str = "dff") -> dict:
    """Load standard MATLAB MAT files, including nested MATLAB structures."""
    if not mat_path.is_file():
        raise FileNotFoundError(f"MAT file not found: {mat_path}")
    try:
        return scipy.io.loadmat(
            mat_path, squeeze_me=True, struct_as_record=False
        )
    except NotImplementedError:
        import h5py

        with h5py.File(mat_path, "r") as h5:
            if "label/sleeping" in h5:
                sleeping = h5["label/sleeping"]
            else:
                sleeping = _table_column(h5, "sleeping")
            return {
                signal_name: h5[signal_name][()].T,
                "label": {"sleeping": sleeping[()].ravel()},
            }


def extract_sleeping_label(mat: dict) -> np.ndarray:
    """Extract label.sleeping from the MATLAB label table."""
    if "label" not in mat:
        raise KeyError("The MAT file does not contain the variable 'label'.")

    label_obj = mat["label"]
    sleeping = find_field(label_obj, "sleeping")
    if sleeping is None:
        raise KeyError("Could not find the 'sleeping' column inside MATLAB label.")

    values = np.asarray(sleeping).squeeze()
    if values.ndim != 1:
        values = values.reshape(-1)

    try:
        numeric = values.astype(np.float64)
    except (TypeError, ValueError) as exc:
        raise ValueError("label.sleeping contains non-numeric values.") from exc

    if not np.all(np.isfinite(numeric)):
        raise ValueError("label.sleeping contains NaN or infinite values.")
    if not np.all(np.isin(numeric, [0, 1])):
        unique = np.unique(numeric)
        raise ValueError(
            f"label.sleeping must contain only 0 and 1; found {unique.tolist()}."
        )
    return numeric.astype(np.int64)


def load_fluorescence(mat: dict, signal_name: str) -> np.ndarray:
    if signal_name not in mat:
        raise KeyError(
            f"Fluorescence variable '{signal_name}' was not found in the MAT file."
        )
    fluorescence = np.asarray(mat[signal_name])
    fluorescence = np.squeeze(fluorescence)
    if fluorescence.ndim != 2:
        raise ValueError(
            f"{signal_name} must be a 2D matrix; got shape {fluorescence.shape}."
        )
    return fluorescence.astype(np.float32, copy=False)


def load_data(mat_path: Path, signal_name: str, n_neurons: int | None):
    mat = load_mat_file(mat_path, signal_name)
    labels = extract_sleeping_label(mat)
    fluorescence = load_fluorescence(mat, signal_name)

    # Internally use Frames × Neurons.
    if fluorescence.shape[0] == labels.size:
        pass
    elif fluorescence.shape[1] == labels.size:
        fluorescence = fluorescence.T
    else:
        raise ValueError(
            "Neither fluorescence dimension matches label.sleeping: "
            f"{signal_name}.shape={fluorescence.shape}, "
            f"number of labels={labels.size}."
        )

    available_neurons = fluorescence.shape[1]
    if n_neurons is not None:
        if n_neurons < 1:
            raise ValueError("--n-neurons must be a positive integer or 'all'.")
        if n_neurons > available_neurons:
            raise ValueError(
                f"Requested {n_neurons} neurons, but only "
                f"{available_neurons} are available."
            )
        fluorescence = fluorescence[:, :n_neurons]

    if not np.all(np.isfinite(fluorescence)):
        raise ValueError("Fluorescence data contain NaN or infinite values.")

    return fluorescence, labels, available_neurons


def make_segments(fluorescence: np.ndarray, labels: np.ndarray, window: int):
    """Keep uniform-label windows; advance 1 frame on transition, window on success."""
    n_frames = fluorescence.shape[0]
    segments, segment_labels, starts, centers = [], [], [], []

    start = 0
    while start <= n_frames - window:
        end = start + window
        current_labels = labels[start:end]

        if np.all(current_labels == current_labels[0]):
            segments.append(fluorescence[start:end, :])
            segment_labels.append(int(current_labels[0]))
            starts.append(start)
            centers.append(start + window // 2)
            start += window
        else:
            start += 1

    if not segments:
        raise ValueError(
            "No valid segments were generated. Check labels or reduce --window."
        )

    return (
        np.asarray(segments, dtype=np.float32),
        np.asarray(segment_labels, dtype=np.int64),
        np.asarray(starts, dtype=np.int64),
        np.asarray(centers, dtype=np.int64),
    )


class SleepCNN(nn.Module):
    """Two-layer 1D CNN matching the supplied sleep/wake model architecture."""

    def __init__(self, n_neurons: int):
        super().__init__()
        self.conv1 = nn.Conv1d(
            in_channels=n_neurons, out_channels=128, kernel_size=3, padding=1
        )
        self.bn1 = nn.BatchNorm1d(128)
        self.conv2 = nn.Conv1d(
            in_channels=128, out_channels=64, kernel_size=3, padding=1
        )
        self.bn2 = nn.BatchNorm1d(64)
        self.relu = nn.ReLU()
        self.pool = nn.AdaptiveAvgPool1d(1)
        self.fc = nn.Linear(64, 1)

    def forward(self, x):
        x = self.relu(self.bn1(self.conv1(x)))
        x = self.relu(self.bn2(self.conv2(x)))
        x = self.pool(x).squeeze(-1)
        return self.fc(x).squeeze(-1)


def standardize_channels(x_train: np.ndarray, x_test: np.ndarray):
    """Standardize each neuron using training data only."""
    mean = np.nanmean(x_train, axis=(0, 2), keepdims=True)
    std = np.nanstd(x_train, axis=(0, 2), keepdims=True)
    std = np.where(std < 1e-8, 1.0, std)

    x_train = (x_train - mean) / std
    x_test = (x_test - mean) / std
    x_train = np.nan_to_num(x_train, nan=0.0, posinf=0.0, neginf=0.0)
    x_test = np.nan_to_num(x_test, nan=0.0, posinf=0.0, neginf=0.0)
    return x_train.astype(np.float32), x_test.astype(np.float32), mean, std


def evaluate_time_bins(y_true, y_pred, y_prob, center_frames, fs, bin_hours):
    elapsed_hours = center_frames / fs / 3600.0
    max_elapsed = float(np.max(elapsed_hours))
    edges = np.arange(
        0,
        np.ceil(max_elapsed / bin_hours) * bin_hours + bin_hours,
        bin_hours,
    )
    if edges.size < 2:
        edges = np.array([0.0, float(bin_hours)])

    bin_ids = np.digitize(elapsed_hours, edges, right=False) - 1
    rows = []

    for b in range(len(edges) - 1):
        mask = bin_ids == b
        yt, yp, prob = y_true[mask], y_pred[mask], y_prob[mask]
        wake_mask = yt == 0
        sleep_mask = yt == 1

        if len(yt) == 0:
            rows.append({
                "bin_id": b, "time_start_h": edges[b], "time_end_h": edges[b + 1],
                "n_samples": 0, "n_wake_label0": 0, "n_sleep_label1": 0,
                "accuracy": np.nan, "auc": np.nan,
                "wake_accuracy_label0": np.nan, "sleep_accuracy_label1": np.nan,
            })
            continue

        rows.append({
            "bin_id": b,
            "time_start_h": float(edges[b]),
            "time_end_h": float(edges[b + 1]),
            "n_samples": int(len(yt)),
            "n_wake_label0": int(np.sum(wake_mask)),
            "n_sleep_label1": int(np.sum(sleep_mask)),
            "accuracy": float(accuracy_score(yt, yp)),
            "auc": float(roc_auc_score(yt, prob)) if len(np.unique(yt)) == 2 else np.nan,
            "wake_accuracy_label0": (
                float(accuracy_score(yt[wake_mask], yp[wake_mask]))
                if np.any(wake_mask) else np.nan
            ),
            "sleep_accuracy_label1": (
                float(accuracy_score(yt[sleep_mask], yp[sleep_mask]))
                if np.any(sleep_mask) else np.nan
            ),
        })
    return rows


def train_and_evaluate(args):
    set_seed(args.seed)
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    fluorescence, labels, available_neurons = load_data(
        Path(args.mat_file), args.signal, args.n_neurons
    )
    n_frames, n_neurons = fluorescence.shape

    print("Fluorescence shape (frames × neurons):", fluorescence.shape)
    print("Sleeping labels:", labels.shape)
    print("Wake (0):", int(np.sum(labels == 0)))
    print("Sleep (1):", int(np.sum(labels == 1)))
    print("Available neurons:", available_neurons)
    print("Selected neurons:", n_neurons)

    segments, segment_labels, segment_starts, segment_centers = make_segments(
        fluorescence, labels, args.window
    )
    x = np.transpose(segments, (0, 2, 1))  # samples × neurons × time
    y = segment_labels

    print("CNN input shape:", x.shape)
    print("Segment labels shape:", y.shape)
    print("Retained wake segments:", int(np.sum(y == 0)))
    print("Retained sleep segments:", int(np.sum(y == 1)))

    class_counts = np.bincount(y, minlength=2)
    if np.any(class_counts < 2):
        raise ValueError(
            "At least two retained segments from each class are required "
            "for stratified train/test splitting."
        )

    x_train, x_test, y_train, y_test, center_train, center_test = train_test_split(
        x, y, segment_centers,
        test_size=args.test_size,
        random_state=args.seed,
        stratify=y,
    )

    x_train, x_test, channel_mean, channel_std = standardize_channels(
        x_train, x_test
    )

    train_dataset = TensorDataset(
        torch.tensor(x_train, dtype=torch.float32),
        torch.tensor(y_train, dtype=torch.float32),
    )
    test_dataset = TensorDataset(
        torch.tensor(x_test, dtype=torch.float32),
        torch.tensor(y_test, dtype=torch.float32),
    )
    train_loader = DataLoader(
        train_dataset, batch_size=args.batch_size, shuffle=True
    )
    test_loader = DataLoader(
        test_dataset, batch_size=args.batch_size, shuffle=False
    )

    device = torch.device(
        "cuda" if torch.cuda.is_available() and not args.cpu else "cpu"
    )
    print("Using device:", device)

    model = SleepCNN(n_neurons=n_neurons).to(device)
    n0 = int(np.sum(y_train == 0))
    n1 = int(np.sum(y_train == 1))
    pos_weight_value = n0 / n1 if n1 > 0 else 1.0
    pos_weight = torch.tensor([pos_weight_value], dtype=torch.float32, device=device)

    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    print("pos_weight:", pos_weight_value)

    history = []
    for epoch in range(args.epochs):
        model.train()
        total_loss = 0.0
        for xb, yb in train_loader:
            xb, yb = xb.to(device), yb.to(device)
            optimizer.zero_grad()
            logits = model(xb)
            loss = criterion(logits, yb)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * xb.size(0)

        avg_loss = total_loss / len(train_dataset)
        history.append({"epoch": epoch + 1, "train_loss": avg_loss})
        print(f"Epoch {epoch + 1}/{args.epochs} | Loss: {avg_loss:.4f}")

    model.eval()
    probs_all = []
    with torch.no_grad():
        for xb, _ in test_loader:
            logits = model(xb.to(device))
            probs_all.append(torch.sigmoid(logits).cpu().numpy())

    y_prob = np.concatenate(probs_all)
    y_pred = (y_prob >= args.threshold).astype(np.int64)
    accuracy = float(accuracy_score(y_test, y_pred))
    auc = float(roc_auc_score(y_test, y_prob)) if len(np.unique(y_test)) == 2 else None
    cm = confusion_matrix(y_test, y_pred, labels=[0, 1])

    print("Overall test accuracy:", accuracy)
    print("Overall test AUC:", auc)
    print("Confusion matrix (rows=true, columns=predicted; 0=wake, 1=sleep):")
    print(cm)

    time_rows = evaluate_time_bins(
        y_test, y_pred, y_prob, center_test, args.fs, args.bin_hours
    )

    import pandas as pd
    time_df = pd.DataFrame(time_rows)
    time_df.to_csv(output_dir / "sleep_wake_accuracy_by_time_bin.csv", index=False)
    pd.DataFrame(history).to_csv(output_dir / "training_history.csv", index=False)

    centers = (time_df["time_start_h"] + time_df["time_end_h"]) / 2
    plt.figure(figsize=(8, 5))
    plt.plot(centers, time_df["accuracy"], marker="o", label="Overall accuracy")
    plt.plot(centers, time_df["wake_accuracy_label0"], marker="o",
             linestyle="--", label="Wake accuracy, label 0")
    plt.plot(centers, time_df["sleep_accuracy_label1"], marker="o",
             linestyle="--", label="Sleep accuracy, label 1")
    plt.axhline(0.5, color="gray", linestyle=":", linewidth=1, label="Chance level")
    plt.xlabel("Elapsed recording time (h)")
    plt.ylabel("Prediction accuracy")
    plt.title(f"Sleep/wake CNN prediction accuracy by {args.bin_hours:g}-hour bins")
    plt.ylim(0, 1.05)
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "sleep_wake_accuracy_by_time_bin.png",
                dpi=300, bbox_inches="tight")
    plt.close()

    metrics = {
        "overall_accuracy": accuracy,
        "overall_auc": auc,
        "confusion_matrix_labels_0_wake_1_sleep": cm.tolist(),
        "n_train_segments": int(len(y_train)),
        "n_test_segments": int(len(y_test)),
        "wake_label": 0,
        "sleep_label": 1,
    }
    with (output_dir / "evaluation_metrics.json").open("w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False)

    np.savez(
        output_dir / "standardization_parameters.npz",
        channel_mean=channel_mean,
        channel_std=channel_std,
    )

    config = {
        "mat_file": str(args.mat_file),
        "signal": args.signal,
        "behavior_label_source": "label.sleeping",
        "label_mapping": {"0": "wake", "1": "sleep"},
        "available_neurons": int(available_neurons),
        "selected_neurons": int(n_neurons),
        "window": int(args.window),
        "sampling_frequency_hz": float(args.fs),
        "test_size": float(args.test_size),
        "random_seed": int(args.seed),
        "batch_size": int(args.batch_size),
        "epochs": int(args.epochs),
        "learning_rate": float(args.lr),
        "classification_threshold": float(args.threshold),
        "time_bin_hours": float(args.bin_hours),
        "model": "two-layer 1D CNN",
        "conv1": {"in_channels": int(n_neurons), "out_channels": 128,
                  "kernel_size": 3, "padding": 1},
        "conv2": {"in_channels": 128, "out_channels": 64,
                  "kernel_size": 3, "padding": 1},
        "pooling": "AdaptiveAvgPool1d(1)",
        "loss": "BCEWithLogitsLoss",
        "positive_class_weight": float(pos_weight_value),
    }

    torch.save({
        "model_state_dict": model.state_dict(),
        "model_config": config,
        "channel_mean": channel_mean,
        "channel_std": channel_std,
    }, output_dir / "sleep_wake_cnn.pt")

    with (output_dir / "run_config.json").open("w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

    print("Results saved to:", output_dir.resolve())


def parse_args():
    parser = argparse.ArgumentParser(
        description="SCN sleep/wake prediction using a 1D CNN."
    )
    parser.add_argument("--mat-file", required=True,
                        help="MAT file containing Fb/dff and label.sleeping.")
    parser.add_argument("--signal", choices=["Fb", "dff"], default="dff")
    parser.add_argument("--n-neurons", default="all",
                        help="Number of leading neurons to use, or 'all'.")
    parser.add_argument("--window", type=int, default=20)
    parser.add_argument("--fs", type=float, default=2.22)
    parser.add_argument("--bin-hours", type=float, default=6.0)
    parser.add_argument("--test-size", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--output", default="results/sleep_wake_prediction")
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()

    if str(args.n_neurons).lower() == "all":
        args.n_neurons = None
    else:
        try:
            args.n_neurons = int(args.n_neurons)
        except ValueError as exc:
            raise SystemExit("--n-neurons must be a positive integer or 'all'.") from exc

    if args.window < 1 or args.epochs < 1 or args.batch_size < 1:
        parser.error("--window, --epochs, and --batch-size must be positive.")
    if not 0 < args.test_size < 1:
        parser.error("--test-size must be between 0 and 1.")
    if args.fs <= 0 or args.bin_hours <= 0:
        parser.error("--fs and --bin-hours must be positive.")
    if not 0 < args.threshold < 1:
        parser.error("--threshold must be between 0 and 1.")
    return args


if __name__ == "__main__":
    train_and_evaluate(parse_args())
