
"""LSTM training and chronological evaluation for AgentWeather."""

from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from src.evaluation.metrics import (
    circular_direction_metrics,
    probability_metrics,
    regression_metrics,
)
from src.features.forecast_feature_policy import (
    prepare_forecast_features,
    validate_feature_names,
)
from src.features.training_adapter import MetricTrainingData


SEQUENCE_LENGTH = 24
LSTM_UNITS = 32
DROPOUT_RATE = 0.2
DENSE_UNITS = 16
LEARNING_RATE = 0.001
MAX_EPOCHS = 40
BATCH_SIZE = 64
EARLY_STOPPING_PATIENCE = 5
EARLY_STOPPING_MIN_DELTA = 0.0001
RANDOM_SEED = 42


@dataclass(frozen=True)
class LSTMTrainingResult:
    """Fitted LSTM model and its chronological validation evaluation."""

    target_name: str
    model_name: str
    model: Any
    metrics: dict[str, Any]
    validation_predictions: np.ndarray
    training_sequence_count: int
    validation_sequence_count: int
    epochs_trained: int
    fit_start_utc: str | None = None
    fit_end_utc: str | None = None
    early_stopping_start_utc: str | None = None
    early_stopping_end_utc: str | None = None
    validation_start_utc: str | None = None
    validation_end_utc: str | None = None


def _utc_timestamps(values: Any, name: str) -> pd.DatetimeIndex:
    """Validate and normalize a sequence of UTC hourly timestamps."""

    normalized = []

    for value in values:
        try:
            timestamp = pd.Timestamp(value)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(
                f"{name} contains an invalid timestamp."
            ) from exc

        if pd.isna(timestamp) or timestamp.tzinfo is None:
            raise ValueError(
                f"{name} timestamps must be non-missing and timezone-aware."
            )

        timestamp = timestamp.tz_convert("UTC")

        if timestamp != timestamp.floor("h"):
            raise ValueError(
                f"{name} timestamps must align to UTC hours."
            )

        normalized.append(timestamp)

    timestamps = pd.DatetimeIndex(normalized, tz="UTC")

    if timestamps.empty:
        raise ValueError(f"{name} timestamps cannot be empty.")

    if timestamps.has_duplicates:
        raise ValueError(f"{name} timestamps contain duplicates.")

    if not timestamps.is_monotonic_increasing:
        raise ValueError(f"{name} timestamps are not chronological.")

    return timestamps


def _continuous_grid(
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> pd.DatetimeIndex:
    """Build a continuous UTC hourly grid between two timestamps."""

    grid = pd.date_range(
        start=start,
        end=end,
        freq="h",
        tz="UTC",
    )

    if grid.empty:
        raise ValueError(
            "Cannot construct an empty hourly feature grid."
        )

    return grid


def _calendar_features(
    timestamps: pd.DatetimeIndex,
    metric: str,
    feature_names: tuple[str, ...],
) -> pd.DataFrame:
    """Derive only approved features using the project feature policy."""

    frame = pd.DataFrame({"timestamp_utc": timestamps})

    return prepare_forecast_features(
        frame,
        metric,
        feature_names,
    ).reset_index(drop=True)


def _make_sequences(
    feature_values: np.ndarray,
    grid_timestamps: pd.DatetimeIndex,
    target_timestamps: pd.DatetimeIndex,
    sequence_length: int,
) -> np.ndarray:
    """Build one continuous sequence ending at each requested target time."""

    positions = pd.Series(
        np.arange(len(grid_timestamps)),
        index=grid_timestamps,
    )

    sequences = []

    for timestamp in target_timestamps:
        if timestamp not in positions.index:
            raise ValueError(
                f"Target timestamp {timestamp} is absent from the feature grid."
            )

        end_position = int(positions.loc[timestamp])
        start_position = end_position - sequence_length + 1

        if start_position < 0:
            raise ValueError(
                f"Insufficient preceding history for {timestamp}."
            )

        sequences.append(
            feature_values[start_position:end_position + 1]
        )

    if not sequences:
        raise ValueError(
            "No valid LSTM sequences could be constructed."
        )

    result = np.asarray(
        sequences,
        dtype=np.float32,
    )

    expected_shape = (
        len(target_timestamps),
        sequence_length,
        feature_values.shape[1],
    )

    if result.shape != expected_shape:
        raise ValueError(
            f"Unexpected sequence shape {result.shape}; "
            f"expected {expected_shape}."
        )

    return result


def _target_values(
    batch: Any,
    target_timestamps: pd.DatetimeIndex,
) -> np.ndarray:
    """Align target values to requested timestamps."""

    timestamps = _utc_timestamps(
        batch.timestamp_utc,
        "Target batch",
    )

    values = pd.to_numeric(
        batch.y,
        errors="raise",
    ).to_numpy(dtype=float)

    if len(timestamps) != len(values):
        raise ValueError(
            "Target timestamps and values have different lengths."
        )

    lookup = pd.Series(
        values,
        index=timestamps,
    )

    if not target_timestamps.isin(lookup.index).all():
        raise ValueError(
            "A requested target is missing from its target batch."
        )

    aligned = lookup.reindex(
        target_timestamps
    ).to_numpy(dtype=float)

    if not np.isfinite(aligned).all():
        raise ValueError(
            "LSTM training and validation targets must be finite."
        )

    return aligned


def _internal_lstm_split(
    timestamps: pd.DatetimeIndex,
    sequence_length: int,
) -> tuple[pd.DatetimeIndex, pd.DatetimeIndex]:
    """Create a chronological 80/20 split from the 2023 training period."""

    if timestamps.empty:
        raise ValueError(
            "Internal LSTM split requires training timestamps."
        )

    if timestamps[0].year != 2023 or timestamps[-1].year != 2023:
        raise ValueError(
            "Internal LSTM early stopping requires 2023 training timestamps."
        )

    split_position = int(len(timestamps) * 0.8)
    minimum_fit = sequence_length

    if (
        split_position < minimum_fit
        or len(timestamps) - split_position < 1
    ):
        raise ValueError(
            "Training period is too short for chronological LSTM "
            "early stopping."
        )

    return (
        timestamps[:split_position],
        timestamps[split_position:],
    )


def _build_model(
    task: str,
    sequence_length: int,
    feature_count: int,
    output_units: int,
):
    """Create the notebook-aligned Keras LSTM architecture."""

    from tensorflow import keras

    output_activation = (
        "sigmoid"
        if task == "classification"
        else "linear"
    )

    model = keras.Sequential(
        [
            keras.layers.Input(
                shape=(sequence_length, feature_count)
            ),
            keras.layers.LSTM(LSTM_UNITS),
            keras.layers.Dropout(DROPOUT_RATE),
            keras.layers.Dense(
                DENSE_UNITS,
                activation="relu",
            ),
            keras.layers.Dense(
                output_units,
                activation=output_activation,
            ),
        ]
    )

    loss = (
        "binary_crossentropy"
        if task == "classification"
        else "mean_squared_error"
    )

    model.compile(
        optimizer=keras.optimizers.Adam(
            learning_rate=LEARNING_RATE
        ),
        loss=loss,
    )

    return model


class LSTMForecastModel:
    """Serializable LSTM model with approved calendar preprocessing."""

    def __init__(
        self,
        keras_model: Any,
        scaler: StandardScaler,
        metric: str,
        feature_names: tuple[str, ...],
        spec: Any,
        *,
        sequence_length: int = SEQUENCE_LENGTH,
        target_scaler: StandardScaler | None = None,
    ) -> None:
        self.keras_model = keras_model
        self.scaler = scaler
        self.target_scaler = target_scaler
        self.metric = metric
        self.feature_names = validate_feature_names(
            metric,
            feature_names,
        )
        self.spec = spec
        self.sequence_length = sequence_length

    def _checked_frame(
        self,
        frame: pd.DataFrame,
    ) -> pd.DataFrame:
        """Verify that supplied calendar values match their timestamps."""

        if not isinstance(frame, pd.DataFrame):
            raise TypeError(
                "LSTM input must be a pandas DataFrame."
            )

        if not frame.columns.is_unique:
            raise ValueError(
                "LSTM input contains duplicate columns."
            )

        expected = {
            "timestamp_utc",
            *self.feature_names,
        }

        if set(frame.columns) != expected:
            raise ValueError(
                "LSTM input columns do not match the approved feature policy. "
                f"Missing={sorted(expected - set(frame.columns))}; "
                f"unexpected={sorted(set(frame.columns) - expected)}."
            )

        timestamps = _utc_timestamps(
            frame["timestamp_utc"],
            "LSTM input",
        )

        derived = _calendar_features(
            timestamps,
            self.metric,
            self.feature_names,
        )

        for name in self.feature_names:
            supplied = pd.to_numeric(
                frame[name],
                errors="raise",
            ).to_numpy(dtype=float)

            expected_values = derived[name].to_numpy(dtype=float)

            if not np.allclose(
                supplied,
                expected_values,
                rtol=0,
                atol=1e-12,
            ):
                raise ValueError(
                    f"Feature {name!r} does not match its UTC timestamp."
                )

        return derived

    def _postprocess(
        self,
        raw_predictions: np.ndarray,
    ) -> np.ndarray:
        """Apply the target-specific output transformation."""

        if self.spec.circular:
            if (
                raw_predictions.ndim != 2
                or raw_predictions.shape[1] != 2
            ):
                raise ValueError(
                    "Circular LSTM output must contain sine and cosine."
                )

            sine = raw_predictions[:, 0]
            cosine = raw_predictions[:, 1]

            return np.mod(
                np.rad2deg(
                    np.arctan2(sine, cosine)
                ),
                360.0,
            )

        predictions = np.asarray(
            raw_predictions,
            dtype=float,
        ).reshape(-1)

        if self.spec.task == "classification":
            return np.clip(
                predictions,
                0.0,
                1.0,
            )

        # Older saved artifacts may not contain this attribute.
        target_scaler = getattr(
            self,
            "target_scaler",
            None,
        )

        if target_scaler is not None:
            predictions = target_scaler.inverse_transform(
                predictions.reshape(-1, 1)
            ).reshape(-1)

        if (
            self.spec.minimum is not None
            or self.spec.maximum is not None
        ) and not np.isfinite(predictions).all():
            raise ValueError(
                "Bounded regression predictions must be finite."
            )

        if self.spec.minimum is not None:
            predictions = np.maximum(
                predictions,
                self.spec.minimum,
            )

        if self.spec.maximum is not None:
            predictions = np.minimum(
                predictions,
                self.spec.maximum,
            )

        return predictions

    def predict_with_context(
        self,
        frame: pd.DataFrame,
        context_frame: pd.DataFrame,
    ) -> np.ndarray:
        """Predict requested timestamps using explicit preceding history.

        Requested timestamps may contain gaps when observations are missing.
        Each prediction receives a complete sequence of consecutive hourly
        calendar features. No target values are imputed.
        """

        requested_times = _utc_timestamps(
            frame["timestamp_utc"],
            "Prediction",
        )

        context_times = _utc_timestamps(
            context_frame["timestamp_utc"],
            "Prediction context",
        )

        if len(context_times) != self.sequence_length - 1:
            raise ValueError(
                f"Prediction context must contain exactly "
                f"{self.sequence_length - 1} timestamps."
            )

        expected_context = pd.date_range(
            end=requested_times[0] - pd.Timedelta(hours=1),
            periods=self.sequence_length - 1,
            freq="h",
            tz="UTC",
        )

        if not context_times.equals(expected_context):
            raise ValueError(
                "Prediction context must be the consecutive hours "
                "immediately preceding the first requested timestamp."
            )

        # Validate requested timestamps and their approved calendar features.
        checked = self._checked_frame(frame)

        # Build a complete hourly grid internally, even when target
        # timestamps contain gaps.
        complete_times = _continuous_grid(
            context_times[0],
            requested_times[-1],
        )

        complete_features = _calendar_features(
            complete_times,
            self.metric,
            self.feature_names,
        )

        # Use only the scaler fitted on training-period features.
        scaled = self.scaler.transform(
            complete_features.to_numpy(dtype=float)
        ).astype(np.float32)

        # Each requested target receives its own continuous 24-hour window.
        sequences = _make_sequences(
            scaled,
            complete_times,
            requested_times,
            self.sequence_length,
        )

        raw = self.keras_model.predict(
            sequences,
            verbose=0,
        )

        predictions = self._postprocess(
            np.asarray(
                raw,
                dtype=float,
            )
        )

        if len(predictions) != len(checked):
            raise RuntimeError(
                "LSTM prediction count does not match requested timestamps."
            )

        return predictions

    def predict(
        self,
        frame: pd.DataFrame,
    ) -> np.ndarray:
        """Predict rows from a frame that includes its preceding context.

        The first 23 rows provide history. Predictions are returned for
        every subsequent row. The supplied frame must be continuous hourly.
        """

        timestamps = _utc_timestamps(
            frame["timestamp_utc"],
            "LSTM input",
        )

        if len(timestamps) <= self.sequence_length - 1:
            raise ValueError(
                "LSTM prediction requires at least 24 hourly rows."
            )

        if len(timestamps) > 1:
            expected = pd.date_range(
                start=timestamps[0],
                end=timestamps[-1],
                freq="h",
                tz="UTC",
            )

            if not timestamps.equals(expected):
                raise ValueError(
                    "LSTM input must be continuous hourly."
                )

        checked = self._checked_frame(frame)

        scaled = self.scaler.transform(
            checked.to_numpy(dtype=float)
        ).astype(np.float32)

        sequences = _make_sequences(
            scaled,
            timestamps,
            timestamps[self.sequence_length - 1:],
            self.sequence_length,
        )

        raw = self.keras_model.predict(
            sequences,
            verbose=0,
        )

        return self._postprocess(
            np.asarray(
                raw,
                dtype=float,
            )
        )


def train_lstm_model(
    data: MetricTrainingData,
    *,
    sequence_length: int = SEQUENCE_LENGTH,
    epochs: int = MAX_EPOCHS,
    batch_size: int = BATCH_SIZE,
    verbose: int = 0,
    isolate_early_stopping: bool = False,
    scale_target: bool = False,
    progress: Callable[[str], None] | None = None,
) -> LSTMTrainingResult:
    """Train one LSTM and evaluate every eligible validation timestamp."""

    from tensorflow import keras

    if progress is not None:
        progress("tensorflow_import_complete")

    if sequence_length < 2:
        raise ValueError(
            "Sequence length must be at least two."
        )

    if epochs < 1 or batch_size < 1:
        raise ValueError(
            "Epochs and batch size must be positive."
        )

    spec = data.spec
    feature_names = tuple(data.train.X.columns)

    if tuple(data.validation.X.columns) != feature_names:
        raise ValueError(
            "Training and validation feature columns do not match."
        )

    feature_names = validate_feature_names(
        spec.feature_policy,
        feature_names,
    )

    if spec.circular and spec.task != "regression":
        raise ValueError(
            "Circular direction targets must use regression."
        )

    if scale_target and (
        spec.task != "regression" or spec.circular
    ):
        raise ValueError(
            "Target scaling is supported only for non-circular "
            "regression targets."
        )

    train_times = _utc_timestamps(
        data.train.timestamp_utc,
        "Training",
    )

    validation_times = _utc_timestamps(
        data.validation.timestamp_utc,
        "Validation",
    )

    if train_times[-1] >= validation_times[0]:
        raise ValueError(
            "Training and validation periods overlap or are out of order."
        )

    if isolate_early_stopping:
        fit_times, early_stopping_times = _internal_lstm_split(
            train_times,
            sequence_length,
        )
    else:
        fit_times = train_times
        early_stopping_times = None

    # The feature scaler and fitted parameters use only the fitting partition.
    train_grid = _continuous_grid(
        train_times[0],
        fit_times[-1],
    )

    train_features = _calendar_features(
        train_grid,
        spec.feature_policy,
        feature_names,
    )

    # Fit the feature scaler on training-period features only.
    scaler = StandardScaler()

    scaled_train = scaler.fit_transform(
        train_features.to_numpy(dtype=float)
    ).astype(np.float32)

    # Align target labels to their actual timestamps.
    train_targets = _target_values(
        data.train,
        train_times,
    )

    # Discard target rows without a full sequence of preceding hours.
    eligible_train_times = fit_times[
        fit_times >= train_grid[sequence_length - 1]
    ]

    if len(eligible_train_times) == 0:
        raise ValueError(
            "Training period is too short for the requested sequence length."
        )

    fit_target_lookup = pd.Series(
        train_targets,
        index=train_times,
    )

    eligible_train_y = fit_target_lookup.reindex(
        eligible_train_times
    ).to_numpy(dtype=float)

    X_train = _make_sequences(
        scaled_train,
        train_grid,
        eligible_train_times,
        sequence_length,
    )

    # Prepare the chronological early-stopping partition.
    if early_stopping_times is not None:
        early_grid = _continuous_grid(
            train_times[0],
            early_stopping_times[-1],
        )

        early_features = _calendar_features(
            early_grid,
            spec.feature_policy,
            feature_names,
        )

        scaled_early = scaler.transform(
            early_features.to_numpy(dtype=float)
        ).astype(np.float32)

        X_early = _make_sequences(
            scaled_early,
            early_grid,
            early_stopping_times,
            sequence_length,
        )

        early_y = fit_target_lookup.reindex(
            early_stopping_times
        ).to_numpy(dtype=float)

    else:
        X_early = None
        early_y = None

    # Fit target scaling on eligible fitting labels only.
    # Early-stopping and validation labels never fit this scaler.
    target_scaler = None

    if scale_target:
        target_scaler = StandardScaler()
        target_scaler.fit(
            eligible_train_y.reshape(-1, 1)
        )

    # Prepare training labels.
    if spec.circular:
        angles = np.deg2rad(
            np.mod(eligible_train_y, 360.0)
        )

        y_train = np.column_stack(
            [
                np.sin(angles),
                np.cos(angles),
            ]
        ).astype(np.float32)

        output_units = 2

    else:
        y_train_values = eligible_train_y

        if target_scaler is not None:
            y_train_values = target_scaler.transform(
                eligible_train_y.reshape(-1, 1)
            ).reshape(-1)

        y_train = y_train_values.astype(np.float32)
        output_units = 1

    if spec.task == "classification":
        unique_classes = np.unique(y_train)

        if not np.isin(
            unique_classes,
            [0.0, 1.0],
        ).all():
            raise ValueError(
                "Rain-event targets must contain only binary labels."
            )

        if len(unique_classes) != 2:
            raise ValueError(
                "LSTM classification training requires both event classes."
            )

    # Prepare early-stopping labels using the already-fitted target scaler.
    if X_early is not None and early_y is not None:
        if spec.circular:
            early_angles = np.deg2rad(
                np.mod(early_y, 360.0)
            )

            early_fit_y = np.column_stack(
                [
                    np.sin(early_angles),
                    np.cos(early_angles),
                ]
            ).astype(np.float32)

        else:
            early_fit_values = early_y

            if target_scaler is not None:
                early_fit_values = target_scaler.transform(
                    early_y.reshape(-1, 1)
                ).reshape(-1)

            early_fit_y = early_fit_values.astype(np.float32)

    else:
        early_fit_y = None

    # Validation construction is independent from fitting.
    validation_context_times = pd.date_range(
        end=validation_times[0] - pd.Timedelta(hours=1),
        periods=sequence_length - 1,
        freq="h",
        tz="UTC",
    )

    # The validation feature grid is continuous even when target
    # observations have missing timestamps.
    validation_grid = _continuous_grid(
        validation_context_times[0],
        validation_times[-1],
    )

    validation_features = _calendar_features(
        validation_grid,
        spec.feature_policy,
        feature_names,
    )

    # Reuse the training feature scaler.
    scaled_validation = scaler.transform(
        validation_features.to_numpy(dtype=float)
    ).astype(np.float32)

    X_validation = _make_sequences(
        scaled_validation,
        validation_grid,
        validation_times,
        sequence_length,
    )

    y_validation = _target_values(
        data.validation,
        validation_times,
    )

    # Keras receives validation labels in the same target space as training.
    # The scaler is already fitted and is never refitted on validation labels.
    if spec.circular:
        validation_angles = np.deg2rad(
            np.mod(y_validation, 360.0)
        )

        y_validation_fit = np.column_stack(
            [
                np.sin(validation_angles),
                np.cos(validation_angles),
            ]
        ).astype(np.float32)

    else:
        validation_fit_values = y_validation

        if target_scaler is not None:
            validation_fit_values = target_scaler.transform(
                y_validation.reshape(-1, 1)
            ).reshape(-1)

        y_validation_fit = validation_fit_values.astype(np.float32)

    # Set deterministic seeds before constructing the neural network.
    keras.utils.set_random_seed(RANDOM_SEED)

    keras_model = _build_model(
        spec.task,
        sequence_length,
        len(feature_names),
        output_units,
    )

    if progress is not None:
        progress("lstm_model_construction_complete")

    # Restore the best validation-loss weights.
    early_stopping = keras.callbacks.EarlyStopping(
        monitor="val_loss",
        patience=EARLY_STOPPING_PATIENCE,
        min_delta=EARLY_STOPPING_MIN_DELTA,
        restore_best_weights=True,
    )

    if progress is not None:
        progress("lstm_fitting_start")

    history = keras_model.fit(
        X_train,
        y_train,
        validation_data=(
            (X_early, early_fit_y)
            if isolate_early_stopping
            else (X_validation, y_validation_fit)
        ),
        epochs=epochs,
        batch_size=batch_size,
        shuffle=False,
        callbacks=[early_stopping],
        verbose=verbose,
    )

    if progress is not None:
        progress("lstm_fitting_complete")

    model = LSTMForecastModel(
        keras_model,
        scaler,
        spec.feature_policy,
        feature_names,
        spec,
        sequence_length=sequence_length,
        target_scaler=target_scaler,
    )

    # Reconstruct validation inputs and preserve their actual timestamps.
    validation_frame = data.validation.X.copy()

    validation_frame.insert(
        0,
        "timestamp_utc",
        validation_times,
    )

    context_frame = pd.DataFrame(
        {"timestamp_utc": validation_context_times}
    )

    if progress is not None:
        progress("lstm_prediction_start")

    predictions = model.predict_with_context(
        validation_frame,
        context_frame,
    )

    if progress is not None:
        progress("lstm_prediction_complete")

    # Predictions have already been inverse-transformed by the wrapper.
    # Evaluate against the original, unscaled target values.
    if spec.circular:
        metrics = circular_direction_metrics(
            y_validation,
            predictions,
        )

    elif spec.task == "classification":
        metrics = probability_metrics(
            y_validation,
            predictions,
            threshold=0.5,
        )

    else:
        metrics = regression_metrics(
            y_validation,
            predictions,
        )

    return LSTMTrainingResult(
        target_name=data.name,
        model_name="lstm",
        model=model,
        metrics=metrics,
        validation_predictions=np.asarray(
            predictions,
            dtype=float,
        ),
        training_sequence_count=len(X_train),
        validation_sequence_count=len(X_validation),
        epochs_trained=len(history.history["loss"]),
        fit_start_utc=fit_times[0].isoformat(),
        fit_end_utc=fit_times[-1].isoformat(),
        early_stopping_start_utc=(
            early_stopping_times[0].isoformat()
            if early_stopping_times is not None
            else None
        ),
        early_stopping_end_utc=(
            early_stopping_times[-1].isoformat()
            if early_stopping_times is not None
            else None
        ),
        validation_start_utc=validation_times[0].isoformat(),
        validation_end_utc=validation_times[-1].isoformat(),
    )
