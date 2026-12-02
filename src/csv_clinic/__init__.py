"""CSV Clinic package."""

from csv_clinic.loader import CSVLoadError, load_csv
from csv_clinic.profiler import (
    ColumnProfile,
    DatasetProfile,
    profile_csv,
    profile_dataframe,
)

__all__ = [
    "CSVLoadError",
    "ColumnProfile",
    "DatasetProfile",
    "load_csv",
    "profile_csv",
    "profile_dataframe",
]
