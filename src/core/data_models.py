"""
Core data models for the File Comparison Tool.

Defines the main data structures used throughout the application:
- FileData: Represents a loaded file with metadata
- DiffResult: Stores comparison results
- ValidationResult: Stores validation errors
- ComparisonConfig: Stores comparison settings
"""

from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Any, Optional
from enum import Enum
import pandas as pd
from datetime import datetime


class ComparisonMode(Enum):
    """Enumeration of supported comparison modes."""
    CELL_WISE = "cell-wise"
    ROW_WISE = "row-wise"
    COLUMN_WISE = "column-wise"


class DifferenceType(Enum):
    """Types of differences detected between files."""
    VALUE_MISMATCH = "value_mismatch"
    MISSING_IN_FILE1 = "missing_in_file1"
    MISSING_IN_FILE2 = "missing_in_file2"
    TYPE_MISMATCH = "type_mismatch"
    EXTRA_ROW_FILE1 = "extra_row_file1"
    EXTRA_ROW_FILE2 = "extra_row_file2"


class ValidationErrorType(Enum):
    """Types of validation errors."""
    FORMAT_INVALID = "format_invalid"
    EMPTY_FILE = "empty_file"
    ENCODING_ERROR = "encoding_error"
    HEADER_MISMATCH = "header_mismatch"
    COLUMN_COUNT_MISMATCH = "column_count_mismatch"
    ROW_COUNT_MISMATCH = "row_count_mismatch"
    DUPLICATE_HEADER = "duplicate_header"
    NULL_VALUE = "null_value"
    DUPLICATE_ROW = "duplicate_row"
    INVALID_NUMERIC = "invalid_numeric"
    INVALID_DATE = "invalid_date"
    INVALID_BOOLEAN = "invalid_boolean"
    WHITESPACE_ISSUE = "whitespace_issue"
    CASE_INCONSISTENCY = "case_inconsistency"
    UNIQUE_KEY_VIOLATION = "unique_key_violation"
    RANGE_VIOLATION = "range_violation"
    CROSS_COLUMN_VIOLATION = "cross_column_violation"
    REFERENTIAL_INTEGRITY_VIOLATION = "referential_integrity_violation"


@dataclass
class FileData:
    """
    Represents a loaded file with metadata.
    
    Attributes:
        file_path (str): Path to the file
        dataframe (pd.DataFrame): Loaded data
        encoding (str): Detected file encoding
        delimiter (str): CSV delimiter used (if CSV)
        file_format (str): Format of file ('csv', 'xlsx', etc.)
        load_timestamp (datetime): When the file was loaded
        file_size_bytes (int): Size of file in bytes
        row_count (int): Number of rows
        column_count (int): Number of columns
        columns (List[str]): Column names
    """
    file_path: str
    dataframe: pd.DataFrame
    encoding: str = "utf-8"
    delimiter: str = ","
    file_format: str = "csv"
    load_timestamp: datetime = field(default_factory=datetime.now)
    file_size_bytes: int = 0
    
    @property
    def row_count(self) -> int:
        return len(self.dataframe)
    
    @property
    def column_count(self) -> int:
        return len(self.dataframe.columns)
    
    @property
    def columns(self) -> List[str]:
        return list(self.dataframe.columns)
    
    def __repr__(self) -> str:
        return (f"FileData(file_path='{self.file_path}', "
                f"rows={self.row_count}, cols={self.column_count}, "
                f"format='{self.file_format}')")


@dataclass
class DiffLocation:
    """Represents a single location of a difference."""
    row_index: int
    row_identifier: Optional[str] = None  # For row-wise comparison
    column_name: str = ""
    value_file1: Any = None
    value_file2: Any = None
    difference_type: DifferenceType = DifferenceType.VALUE_MISMATCH
    
    def __repr__(self) -> str:
        return (f"DiffLocation(row={self.row_index}, col='{self.column_name}', "
                f"type={self.difference_type.value})")


@dataclass
class DiffResult:
    """
    Stores the results of a comparison between two files.
    
    Attributes:
        file1_path (str): Path to first file
        file2_path (str): Path to second file
        comparison_mode (ComparisonMode): Mode used for comparison
        differences (List[DiffLocation]): All detected differences
        comparison_timestamp (datetime): When comparison was run
        total_cells_checked (int): Total number of cells compared
        total_differences (int): Count of all differences
        summary (Dict[str, int]): Breakdown by difference type
        comparison_duration_seconds (float): How long comparison took
        used_gpu (bool): Whether GPU was used
        gpu_memory_used_mb (float): GPU memory consumed
    """
    file1_path: str
    file2_path: str
    comparison_mode: ComparisonMode = ComparisonMode.CELL_WISE
    differences: List[DiffLocation] = field(default_factory=list)
    comparison_timestamp: datetime = field(default_factory=datetime.now)
    total_cells_checked: int = 0
    comparison_duration_seconds: float = 0.0
    used_gpu: bool = False
    gpu_memory_used_mb: float = 0.0
    config: Optional['ComparisonConfig'] = None
    
    @property
    def total_differences(self) -> int:
        return len(self.differences)
    
    @property
    def summary(self) -> Dict[str, int]:
        """Get summary of differences by type."""
        summary = {}
        for diff in self.differences:
            diff_type = diff.difference_type.value
            summary[diff_type] = summary.get(diff_type, 0) + 1
        return summary
    
    def get_differences_for_row(self, row_index: int) -> List[DiffLocation]:
        """Get all differences for a specific row."""
        return [d for d in self.differences if d.row_index == row_index]
    
    def get_differences_for_column(self, column_name: str) -> List[DiffLocation]:
        """Get all differences for a specific column."""
        return [d for d in self.differences if d.column_name == column_name]
    
    def __repr__(self) -> str:
        return (f"DiffResult(mode={self.comparison_mode.value}, "
                f"differences={self.total_differences}, "
                f"duration={self.comparison_duration_seconds:.2f}s, "
                f"gpu={self.used_gpu})")


@dataclass
class ValidationError:
    """Represents a single validation error."""
    error_type: ValidationErrorType
    row_index: Optional[int] = None
    column_name: Optional[str] = None
    value: Any = None
    message: str = ""
    severity: str = "error"  # "error", "warning", "info"
    
    def __repr__(self) -> str:
        loc = ""
        if self.row_index is not None and self.column_name:
            loc = f" at ({self.row_index}, {self.column_name})"
        elif self.row_index is not None:
            loc = f" at row {self.row_index}"
        elif self.column_name:
            loc = f" at column '{self.column_name}'"
        
        return f"ValidationError({self.error_type.value}{loc}): {self.message}"


@dataclass
class ValidationResult:
    """
    Stores the results of validation checks on files.
    
    Attributes:
        file_path (str): Path to validated file
        validation_timestamp (datetime): When validation was run
        errors (List[ValidationError]): All detected validation errors
        validation_duration_seconds (float): How long validation took
        is_valid (bool): Whether file passed all checks
        validations_run (List[str]): Which validations were executed
    """
    file_path: str
    validation_timestamp: datetime = field(default_factory=datetime.now)
    errors: List[ValidationError] = field(default_factory=list)
    validation_duration_seconds: float = 0.0
    validations_run: List[str] = field(default_factory=list)
    
    @property
    def is_valid(self) -> bool:
        """Check if file is valid (no errors)."""
        return len(self.errors) == 0
    
    @property
    def error_count(self) -> int:
        return len(self.errors)
    
    @property
    def warning_count(self) -> int:
        return sum(1 for e in self.errors if e.severity == "warning")
    
    @property
    def error_count_by_type(self) -> Dict[str, int]:
        """Get count of errors by type."""
        summary = {}
        for error in self.errors:
            error_type = error.error_type.value
            summary[error_type] = summary.get(error_type, 0) + 1
        return summary
    
    def get_errors_for_row(self, row_index: int) -> List[ValidationError]:
        """Get all errors for a specific row."""
        return [e for e in self.errors if e.row_index == row_index]
    
    def get_errors_for_column(self, column_name: str) -> List[ValidationError]:
        """Get all errors for a specific column."""
        return [e for e in self.errors if e.column_name == column_name]
    
    def __repr__(self) -> str:
        return (f"ValidationResult(file='{self.file_path}', "
                f"errors={self.error_count}, valid={self.is_valid})")


@dataclass
class ComparisonConfig:
    """
    Configuration settings for file comparison.
    
    Attributes:
        comparison_mode (ComparisonMode): Type of comparison
        case_sensitive (bool): Whether comparison is case-sensitive
        ignore_whitespace (bool): Whether to ignore leading/trailing whitespace
        include_headers (bool): Whether headers are included in comparison
        ignore_formatting (bool): Ignore number formatting, date formats, etc.
        use_gpu (bool): Whether to attempt GPU acceleration
        chunk_size (int): Number of rows per GPU processing chunk
        num_threads (int): Number of threads for multi-threaded CPU processing
    """
    comparison_mode: ComparisonMode = ComparisonMode.CELL_WISE
    case_sensitive: bool = True
    ignore_whitespace: bool = False
    include_headers: bool = True
    ignore_formatting: bool = False
    use_gpu: bool = True
    chunk_size: int = 500_000
    num_threads: int = 4
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary."""
        return {
            "comparison_mode": self.comparison_mode.value,
            "case_sensitive": self.case_sensitive,
            "ignore_whitespace": self.ignore_whitespace,
            "include_headers": self.include_headers,
            "ignore_formatting": self.ignore_formatting,
            "use_gpu": self.use_gpu,
            "chunk_size": self.chunk_size,
            "num_threads": self.num_threads,
        }
    
    def __repr__(self) -> str:
        return (f"ComparisonConfig(mode={self.comparison_mode.value}, "
                f"case_sensitive={self.case_sensitive}, "
                f"use_gpu={self.use_gpu})")


@dataclass
class ProcessingStats:
    """Statistics about processing performance."""
    rows_processed: int = 0
    cells_processed: int = 0
    differences_found: int = 0
    errors_found: int = 0
    duration_seconds: float = 0.0
    gpu_used: bool = False
    gpu_memory_used_mb: float = 0.0
    throughput_rows_per_sec: float = 0.0
    
    def calculate_throughput(self) -> float:
        """Calculate rows processed per second."""
        if self.duration_seconds > 0:
            self.throughput_rows_per_sec = self.rows_processed / self.duration_seconds
        return self.throughput_rows_per_sec
    
    def __repr__(self) -> str:
        return (f"ProcessingStats(rows={self.rows_processed}, "
                f"diffs={self.differences_found}, "
                f"duration={self.duration_seconds:.2f}s, "
                f"throughput={self.throughput_rows_per_sec:.0f} rows/sec)")
