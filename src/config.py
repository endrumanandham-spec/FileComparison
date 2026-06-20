"""
Configuration and constants for the File Comparison Tool.
"""

import os
from pathlib import Path

# ===========================
# Application Settings
# ===========================
APP_NAME = "File Comparison Tool"
APP_VERSION = "1.0.0"
APP_AUTHOR = "GPU-Accelerated Analytics"

# ===========================
# Paths
# ===========================
BASE_DIR = Path(__file__).parent.parent
SRC_DIR = Path(__file__).parent
RESOURCES_DIR = SRC_DIR / "resources"
TESTS_DIR = BASE_DIR / "tests"

# ===========================
# GPU Configuration
# ===========================

# GPU row threshold: use GPU for datasets with more rows than this
GPU_ROW_THRESHOLD = 100_000

# GPU memory threshold (MB): if available GPU memory < this, fall back to CPU
GPU_MEMORY_THRESHOLD_MB = 512

# Chunk size for GPU processing (rows per chunk to avoid memory overflow)
GPU_CHUNK_SIZE = 500_000

# Enable GPU acceleration (set to False to force CPU-only mode)
ENABLE_GPU = True

# ===========================
# Comparison Settings
# ===========================

# Supported comparison modes
COMPARISON_MODES = [
    "cell-wise",      # Compare every cell
    "row-wise",       # Find matching rows between files
    "column-wise",    # Find matching columns between files
]

# Default comparison mode
DEFAULT_COMPARISON_MODE = "cell-wise"

# Case sensitivity options
CASE_SENSITIVE = True

# ===========================
# File Handling
# ===========================

# Supported file extensions
SUPPORTED_EXTENSIONS = [".csv", ".xlsx", ".xls"]

# CSV delimiter options
CSV_DELIMITERS = [",", ";", "\t", "|"]

# Default CSV delimiter
DEFAULT_CSV_DELIMITER = ","

# Encodings to try when loading CSV files (in order of preference)
CSV_ENCODINGS = ["utf-8", "iso-8859-1", "cp1252", "ascii"]

# Maximum file size (MB) to load into memory
MAX_FILE_SIZE_MB = 1000

# ===========================
# Validation Settings
# ===========================

# Validation categories
VALIDATION_CATEGORIES = {
    "file_integrity": {
        "label": "File Integrity",
        "checks": ["format_check", "empty_check", "encoding_check"]
    },
    "structure": {
        "label": "Structural",
        "checks": ["header_consistency", "column_count", "row_count", "duplicate_headers"]
    },
    "data_types": {
        "label": "Data Type",
        "checks": ["numeric_validation", "date_format", "boolean_validation"]
    },
    "data_quality": {
        "label": "Data Quality",
        "checks": ["null_detection", "duplicate_rows", "whitespace", "case_consistency"]
    },
    "business_rules": {
        "label": "Business Rules",
        "checks": ["unique_key", "range_validation", "cross_column_dependency", "referential_integrity"]
    }
}

# Default validations enabled
DEFAULT_VALIDATIONS_ENABLED = {
    "format_check": True,
    "empty_check": True,
    "encoding_check": True,
    "header_consistency": True,
    "column_count": True,
    "row_count": True,
    "duplicate_headers": True,
    "null_detection": True,
    "duplicate_rows": False,
    "whitespace": True,
    "case_consistency": False,
}

# ===========================
# UI Settings
# ===========================

# Window dimensions
WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 900

# Table view settings
TABLE_ROW_HEIGHT = 25
TABLE_MAX_DISPLAY_ROWS = 1000  # Max rows to display in table (for performance)

# Color scheme for highlighting
HIGHLIGHT_COLORS = {
    "difference": "#FFB6C1",  # Light red for differences
    "error": "#FFD700",        # Gold for validation errors
    "match": "#90EE90",        # Light green for matches
    "header": "#87CEEB",       # Sky blue for headers
}

# ===========================
# Logging
# ===========================

LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = BASE_DIR / "file_comparison.log"

# ===========================
# Export Settings
# ===========================

# Export formats
EXPORT_FORMATS = ["csv", "xlsx", "json"]

# Default export format
DEFAULT_EXPORT_FORMAT = "csv"

# JSON indentation level
JSON_INDENT = 2

# ===========================
# Performance
# ===========================

# Number of threads for multi-threaded operations
NUM_THREADS = 4

# Timeout for long-running operations (seconds)
OPERATION_TIMEOUT = 300

# Progress update interval (milliseconds)
PROGRESS_UPDATE_INTERVAL = 100
