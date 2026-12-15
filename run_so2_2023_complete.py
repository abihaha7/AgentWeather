from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

MONTHS = [
    "January", "February", "March", "April",
    "May", "June", "July", "August",
    "September", "October", "November", "December",
]

VALIDATOR = ROOT / "validate_cams_aurn_pollutant_month2023.py"
AUDITOR = ROOT / "audit_cams_aurn_month_conflict.py"
GRID = ROOT / "compare_cams_aurn_pollutant_grid_2023.py"
ANNUAL = ROOT / "analyse_cams_aurn_so2_full_year2023.py"

AURN = ROOT / "data" / "raw" / "uk_air_historical" / (
    "CLL2_2023_hourly_site.csv"
)

ANNUAL_OUTPUTS = [
    PROCESSED / "cams_aurn_so2_grid_annual2023_hourly.csv",
    PROCESSED / "cams_aurn_so2_grid_annual2023_metrics.csv",
    PROCESSED / "cams_aurn_so2_grid_annual2023_daily_original.csv",
    REPORTS / "so2_full_year_pooled_grid_analysis_2023.md",
]

GRID_REPORT = REPORTS / "so2_full_year_grid_neighbourhood_2023.md"


def require_file(path):
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f"Missing or empty required file: {path}")


def check_outputs(paths, stage):
    missing = [
        path for path in paths
        if not path.is_file() or path.stat().st_size == 0
    ]
    if missing:
        details = "\n".join(f"  - {p}" for p in missing)
        raise RuntimeError(
            f"{stage} did not produce every expected output:\n{details}"
        )


def run_command(args, stage):
    print("\n" + "=" * 72, flush=True)
    print(stage, flush=True)
    print("COMMAND:", " ".join(map(str, args)), flush=True)
    print("=" * 72, flush=True)

    result = subprocess.run(
        args,
        cwd=ROOT,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"{stage} failed with exit code {result.returncode}. "
            "The batch has stopped; existing outputs were not overwritten."
        )


def run_monthly_validation(month, month_name):
    stem = f"cams_aurn_so2_validation_{month_name.lower()}2023"
    outputs = [
        PROCESSED / f"{stem}.csv",
        PROCESSED / f"{stem}_hourly.csv",
        PROCESSED / f"{stem}_daily.csv",
        PROCESSED / f"{stem}_concentration_bands.csv",
        PROCESSED / f"{stem}_worst_errors.csv",
        PROCESSED / f"{stem}_alignment_summary.csv",
        REPORTS / f"so2_{month_name.lower()}2023_validation.md",
    ]

    present = [p.exists() for p in outputs]
    if all(present):
        check_outputs(outputs, f"{month_name} validation")
        print(f"{month_name}: validation already complete; skipping.")
        return

    if any(present):
        raise RuntimeError(
            f"{month_name} validation has partial outputs. "
            "No files will be overwritten. Inspect these paths:\n"
            + "\n".join(f"  - {p}" for p, exists in zip(outputs, present) if exists)
        )

    run_command(
        [sys.executable, str(VALIDATOR), "so2", str(month)],
        f"SO2 MONTHLY VALIDATION — {month_name.upper()} 2023",
    )
    check_outputs(outputs, f"{month_name} validation")


def run_monthly_audit(month, month_name):
    stem = f"cams_aurn_so2_conflict_audit_{month_name.lower()}2023"
    outputs = [
        PROCESSED / f"{stem}_unmatched_timestamps.csv",
        PROCESSED / f"{stem}_alignment_common_records.csv",
        PROCESSED / f"{stem}_alignment_common_summary.csv",
        PROCESSED / f"{stem}_daily_alignment.csv",
        PROCESSED / f"{stem}_conflict_register.csv",
        REPORTS / f"so2_{month_name.lower()}2023_conflict_audit.md",
    ]

    present = [p.exists() for p in outputs]
    if all(present):
        check_outputs(outputs, f"{month_name} conflict audit")
        print(f"{month_name}: conflict audit already complete; skipping.")
        return

    if any(present):
        raise RuntimeError(
            f"{month_name} conflict audit has partial outputs. "
            "The audit refuses overwrites. Inspect these paths:\n"
            + "\n".join(f"  - {p}" for p, exists in zip(outputs, present) if exists)
        )

    run_command(
        [
            sys.executable, str(AUDITOR),
            "--pollutant", "so2",
            "--year", "2023",
            "--month", str(month),
        ],
        f"SO2 TIMESTAMP / CONFLICT AUDIT — {month_name.upper()} 2023",
    )
    check_outputs(outputs, f"{month_name} conflict audit")


def main():
    print("SO2 2023 COMPLETE PIPELINE", flush=True)
    print("Project root:", ROOT, flush=True)

    for path in (AURN, VALIDATOR, AUDITOR, GRID, ANNUAL):
        require_file(path)

    for month in range(1, 13):
        archive = ROOT / "data" / "raw" / "cams_test" / (
            f"cams_so2_2023_{month:02d}_ranged.nc"
        )
        require_file(archive)

    PROCESSED.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

    print("\nPRE-FLIGHT PASSED: all 12 CAMS archives and scripts exist.")

    # Phase 1: monthly validation and audit, sequentially.
    for month, month_name in enumerate(MONTHS, start=1):
        print(
            f"\n\n########## MONTH {month:02d}/12: {month_name.upper()} ##########",
            flush=True,
        )
        run_monthly_validation(month, month_name)
        run_monthly_audit(month, month_name)

    # Phase 2: annual/seasonal neighbourhood analysis.
    if GRID_REPORT.exists():
        raise RuntimeError(
            f"Grid report already exists; refusing to overwrite: {GRID_REPORT}"
        )

    run_command(
        [sys.executable, str(GRID), "so2"],
        "SO2 FULL-YEAR AND SEASONAL 3x3 GRID ANALYSIS",
    )
    check_outputs([GRID_REPORT], "Annual/seasonal grid analysis")

    # Phase 3: pooled annual analysis.
    present = [p.exists() for p in ANNUAL_OUTPUTS]
    if any(present):
        raise RuntimeError(
            "One or more pooled annual outputs already exist. "
            "Refusing to overwrite. Inspect:\n"
            + "\n".join(
                f"  - {p}" for p, exists in zip(ANNUAL_OUTPUTS, present) if exists
            )
        )

    run_command(
        [sys.executable, str(ANNUAL)],
        "SO2 POOLED ANNUAL 3x3 ANALYSIS AND DAILY DIAGNOSTICS",
    )
    check_outputs(ANNUAL_OUTPUTS, "Pooled annual analysis")

    print("\n" + "=" * 72)
    print("SO2 2023 PIPELINE COMPLETED")
    print("Monthly validations: 12/12")
    print("Monthly conflict audits: 12/12")
    print("Annual/seasonal 3x3 grid report: verified")
    print("Pooled annual hourly, metrics, daily and report outputs: verified")
    print("=" * 72)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("\nPIPELINE STOPPED:", exc, file=sys.stderr, flush=True)
        sys.exit(1)
