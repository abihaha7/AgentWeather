"""Immutable historical split policy shared by training paths."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class TrainingSplitPolicy:
    name: str
    version: int
    training_start_utc: pd.Timestamp
    validation_start_utc: pd.Timestamp
    target_end_utc: pd.Timestamp
    embargo_hours: int
    max_horizon_hours: int
    reserved_end_utc: pd.Timestamp

    @property
    def training_end_utc(self) -> pd.Timestamp:
        return self.embargo_start_utc - pd.Timedelta(hours=1)

    @property
    def validation_end_utc(self) -> pd.Timestamp:
        return self.target_end_utc - pd.Timedelta(
            hours=self.max_horizon_hours + 1
        )

    @property
    def embargo_start_utc(self) -> pd.Timestamp:
        return self.validation_start_utc - pd.Timedelta(
            hours=self.embargo_hours
        )

    @property
    def embargo_end_utc(self) -> pd.Timestamp:
        return self.validation_start_utc - pd.Timedelta(hours=1)

    def report(self) -> dict[str, object]:
        return {
            "name": self.name,
            "version": self.version,
            "training_start_utc": self.training_start_utc.isoformat(),
            "training_end_utc": self.training_end_utc.isoformat(),
            "embargo_start_utc": self.embargo_start_utc.isoformat(),
            "embargo_end_utc": self.embargo_end_utc.isoformat(),
            "validation_start_utc": self.validation_start_utc.isoformat(),
            "validation_end_utc": self.validation_end_utc.isoformat(),
            "target_availability_end_utc": self.target_end_utc.isoformat(),
            "reserved_end_utc": self.reserved_end_utc.isoformat(),
            "embargo_hours": self.embargo_hours,
            "max_horizon_hours": self.max_horizon_hours,
        }


FIXED_2023_2024_V1 = TrainingSplitPolicy(
    name="fixed_2023_2024_v1",
    version=1,
    training_start_utc=pd.Timestamp("2023-01-01T00:00:00Z"),
    validation_start_utc=pd.Timestamp("2024-01-01T00:00:00Z"),
    target_end_utc=pd.Timestamp("2025-01-01T00:00:00Z"),
    embargo_hours=24,
    max_horizon_hours=24,
    reserved_end_utc=pd.Timestamp("2026-01-01T00:00:00Z"),
)
