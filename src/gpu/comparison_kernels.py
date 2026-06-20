"""
GPU-accelerated comparison kernels using CuPy and Numba.

This module provides vectorized comparison functions optimized for GPU execution,
including cell-wise comparisons, string matching, and pattern detection.
"""

import logging
from typing import Tuple, Optional
import numpy as np

try:
    import numba
    from numba import jit, cuda
    _NUMBA_AVAILABLE = True
except ImportError:
    _NUMBA_AVAILABLE = False
    numba = None

try:
    import cupy as cp
    _CUPY_AVAILABLE = True
except ImportError:
    _CUPY_AVAILABLE = False
    cp = None

logger = logging.getLogger(__name__)


# ============================================================================
# Numba-Accelerated String Comparison Functions (CPU/GPU compatible)
# ============================================================================

@jit(nopython=True, cache=True)
def _numba_case_insensitive_compare(s1: str, s2: str) -> bool:
    """
    Fast case-insensitive string comparison using Numba JIT.
    
    Args:
        s1 (str): First string
        s2 (str): Second string
    
    Returns:
        bool: True if strings are equal (case-insensitive)
    """
    if len(s1) != len(s2):
        return False
    
    for i in range(len(s1)):
        c1 = s1[i]
        c2 = s2[i]
        
        # Simple case conversion for ASCII
        if 'A' <= c1 <= 'Z':
            c1 = chr(ord(c1) + 32)
        if 'A' <= c2 <= 'Z':
            c2 = chr(ord(c2) + 32)
        
        if c1 != c2:
            return False
    
    return True


@jit(nopython=True, cache=True)
def _numba_strip_whitespace(s: str) -> str:
    """
    Fast whitespace stripping using Numba JIT.
    
    Args:
        s (str): Input string
    
    Returns:
        str: String with leading/trailing whitespace removed
    """
    start = 0
    end = len(s)
    
    # Find first non-whitespace
    while start < end and s[start] in (' ', '\t', '\n', '\r'):
        start += 1
    
    # Find last non-whitespace
    while end > start and s[end - 1] in (' ', '\t', '\n', '\r'):
        end -= 1
    
    return s[start:end]


@jit(nopython=True, cache=True)
def _numba_compare_with_options(val1, val2, case_sensitive: bool,
                                ignore_whitespace: bool) -> bool:
    """
    Compare two values with options using Numba JIT.
    
    Args:
        val1: First value
        val2: Second value
        case_sensitive (bool): Whether comparison is case-sensitive
        ignore_whitespace (bool): Whether to ignore whitespace
    
    Returns:
        bool: True if values match
    """
    # Handle None/NaN
    if val1 is None and val2 is None:
        return True
    if val1 is None or val2 is None:
        return False
    
    # Convert to strings
    str1 = str(val1)
    str2 = str(val2)
    
    # Apply whitespace stripping
    if ignore_whitespace:
        str1 = _numba_strip_whitespace(str1)
        str2 = _numba_strip_whitespace(str2)
    
    # Apply case handling
    if case_sensitive:
        return str1 == str2
    else:
        return _numba_case_insensitive_compare(str1, str2)


# ============================================================================
# CuPy-Accelerated Array Comparison Functions (GPU)
# ============================================================================

def cupy_cell_wise_comparison(arr1: np.ndarray, arr2: np.ndarray,
                              case_sensitive: bool = True,
                              ignore_whitespace: bool = False) -> Tuple:
    """
    GPU-accelerated cell-wise comparison of two arrays.
    
    Args:
        arr1 (np.ndarray): First array
        arr2 (np.ndarray): Second array
        case_sensitive (bool): Case sensitivity flag
        ignore_whitespace (bool): Ignore whitespace flag
    
    Returns:
        Tuple: (difference_mask, row_indices, col_indices, values1, values2)
    """
    if not _CUPY_AVAILABLE:
        logger.warning("CuPy not available, falling back to CPU")
        return cpu_cell_wise_comparison(arr1, arr2, case_sensitive, ignore_whitespace)
    
    try:
        # Convert to CuPy arrays
        gpu_arr1 = cp.asarray(arr1)
        gpu_arr2 = cp.asarray(arr2)
        
        # Pad arrays if different sizes
        max_rows = max(gpu_arr1.shape[0], gpu_arr2.shape[0])
        max_cols = max(gpu_arr1.shape[1], gpu_arr2.shape[1])
        
        if gpu_arr1.shape != gpu_arr2.shape:
            # Pad with NaN
            padded1 = cp.full((max_rows, max_cols), cp.nan, dtype=object)
            padded2 = cp.full((max_rows, max_cols), cp.nan, dtype=object)
            
            padded1[:gpu_arr1.shape[0], :gpu_arr1.shape[1]] = gpu_arr1
            padded2[:gpu_arr2.shape[0], :gpu_arr2.shape[1]] = gpu_arr2
            
            gpu_arr1 = padded1
            gpu_arr2 = padded2
        
        # Element-wise comparison (string arrays are tricky on GPU, so we use object arrays)
        # For numeric data, use direct comparison
        if gpu_arr1.dtype in [np.float64, np.float32, np.int64, np.int32]:
            # Vectorized numeric comparison
            diff_mask = cp.not_equal(gpu_arr1, gpu_arr2)
        else:
            # For object/string arrays, fall back to CPU
            logger.info("Using CPU for string/object comparison (CuPy limitation)")
            return cpu_cell_wise_comparison(arr1, arr2, case_sensitive, ignore_whitespace)
        
        # Get indices of differences
        row_indices, col_indices = cp.where(diff_mask)
        
        # Get values
        values1 = gpu_arr1[diff_mask]
        values2 = gpu_arr2[diff_mask]
        
        # Convert back to NumPy
        row_indices = cp.asnumpy(row_indices)
        col_indices = cp.asnumpy(col_indices)
        values1 = cp.asnumpy(values1)
        values2 = cp.asnumpy(values2)
        
        logger.info(f"GPU comparison found {len(row_indices)} differences")
        return row_indices, col_indices, values1, values2
        
    except Exception as e:
        logger.error(f"GPU comparison failed: {e}, falling back to CPU")
        return cpu_cell_wise_comparison(arr1, arr2, case_sensitive, ignore_whitespace)


# ============================================================================
# CPU Comparison Functions (Fallback)
# ============================================================================

def cpu_cell_wise_comparison(arr1: np.ndarray, arr2: np.ndarray,
                             case_sensitive: bool = True,
                             ignore_whitespace: bool = False) -> Tuple:
    """
    CPU-based cell-wise comparison using NumPy vectorization.
    
    Args:
        arr1 (np.ndarray): First array
        arr2 (np.ndarray): Second array
        case_sensitive (bool): Case sensitivity flag
        ignore_whitespace (bool): Ignore whitespace flag
    
    Returns:
        Tuple: (row_indices, col_indices, values1, values2)
    """
    # Handle different shapes
    if arr1.shape != arr2.shape:
        max_rows = max(arr1.shape[0], arr2.shape[0])
        max_cols = max(arr1.shape[1], arr2.shape[1])
        
        # Pad arrays
        padded1 = np.full((max_rows, max_cols), None, dtype=object)
        padded2 = np.full((max_rows, max_cols), None, dtype=object)
        
        padded1[:arr1.shape[0], :arr1.shape[1]] = arr1
        padded2[:arr2.shape[0], :arr2.shape[1]] = arr2
        
        arr1 = padded1
        arr2 = padded2
    
    # Vectorized comparison
    try:
        # For numeric arrays
        if arr1.dtype in [np.float64, np.float32, np.int64, np.int32]:
            diff_mask = arr1 != arr2
        else:
            # For object arrays (strings, mixed types)
            diff_mask = np.zeros(arr1.shape, dtype=bool)
            for i in range(arr1.shape[0]):
                for j in range(arr1.shape[1]):
                    if not _values_equal(arr1[i, j], arr2[i, j],
                                        case_sensitive, ignore_whitespace):
                        diff_mask[i, j] = True
    except:
        # Fallback: element-wise comparison
        diff_mask = np.zeros(arr1.shape, dtype=bool)
        for i in range(arr1.shape[0]):
            for j in range(arr1.shape[1]):
                if not _values_equal(arr1[i, j], arr2[i, j],
                                    case_sensitive, ignore_whitespace):
                    diff_mask[i, j] = True
    
    # Get indices of differences
    row_indices, col_indices = np.where(diff_mask)
    
    # Get values
    values1 = arr1[diff_mask]
    values2 = arr2[diff_mask]
    
    logger.debug(f"CPU comparison found {len(row_indices)} differences")
    return row_indices, col_indices, values1, values2


def cpu_row_wise_comparison(arr1: np.ndarray, arr2: np.ndarray) -> Tuple:
    """
    CPU-based row-wise comparison (find matching rows).
    
    Args:
        arr1 (np.ndarray): First array
        arr2 (np.ndarray): Second array
    
    Returns:
        Tuple: Lists of matching and non-matching row pairs
    """
    matching_rows = []
    unmatched_rows1 = list(range(arr1.shape[0]))
    unmatched_rows2 = list(range(arr2.shape[0]))
    
    # Compare each row in arr1 with each row in arr2
    for i, row1 in enumerate(arr1):
        for j, row2 in enumerate(arr2):
            if j not in unmatched_rows2:
                continue
            
            # Check if rows are equal
            if np.array_equal(row1, row2, equal_nan=True):
                matching_rows.append((i, j))
                unmatched_rows1.remove(i)
                unmatched_rows2.remove(j)
                break
    
    return matching_rows, unmatched_rows1, unmatched_rows2


def cpu_column_wise_comparison(arr1: np.ndarray, arr2: np.ndarray) -> Tuple:
    """
    CPU-based column-wise comparison (find matching columns).
    
    Args:
        arr1 (np.ndarray): First array
        arr2 (np.ndarray): Second array
    
    Returns:
        Tuple: Lists of matching and non-matching column pairs
    """
    matching_cols = []
    unmatched_cols1 = list(range(arr1.shape[1]))
    unmatched_cols2 = list(range(arr2.shape[1]))
    
    # Compare each column in arr1 with each column in arr2
    for i in range(arr1.shape[1]):
        col1 = arr1[:, i]
        for j in range(arr2.shape[1]):
            if j not in unmatched_cols2:
                continue
            
            col2 = arr2[:, j]
            
            # Check if columns are equal (handle different lengths)
            min_len = min(len(col1), len(col2))
            if np.array_equal(col1[:min_len], col2[:min_len], equal_nan=True):
                matching_cols.append((i, j))
                unmatched_cols1.remove(i)
                unmatched_cols2.remove(j)
                break
    
    return matching_cols, unmatched_cols1, unmatched_cols2


# ============================================================================
# Helper Functions
# ============================================================================

def _values_equal(val1, val2, case_sensitive: bool,
                  ignore_whitespace: bool) -> bool:
    """
    Helper: Compare two values with options.
    
    Uses Numba-compiled function if available, otherwise Python.
    """
    # Handle None/NaN
    if val1 is None and val2 is None:
        return True
    if val1 is None or val2 is None:
        return False
    
    # Try to handle NaN
    try:
        if np.isnan(val1) and np.isnan(val2):
            return True
        if np.isnan(val1) or np.isnan(val2):
            return False
    except (TypeError, ValueError):
        pass
    
    # Convert to strings
    try:
        str1 = str(val1)
        str2 = str(val2)
    except:
        return val1 == val2
    
    # Apply whitespace stripping
    if ignore_whitespace:
        str1 = str1.strip()
        str2 = str2.strip()
    
    # Apply case handling
    if case_sensitive:
        return str1 == str2
    else:
        return str1.lower() == str2.lower()


def get_comparison_stats(row_indices: np.ndarray, col_indices: np.ndarray,
                        total_cells: int) -> dict:
    """
    Calculate statistics about comparison results.
    
    Args:
        row_indices (np.ndarray): Row indices of differences
        col_indices (np.ndarray): Column indices of differences
        total_cells (int): Total cells compared
    
    Returns:
        dict: Statistics dictionary
    """
    return {
        "total_differences": len(row_indices),
        "total_cells_compared": total_cells,
        "difference_percentage": (len(row_indices) / total_cells * 100) if total_cells > 0 else 0,
        "unique_rows_with_diffs": len(np.unique(row_indices)) if len(row_indices) > 0 else 0,
        "unique_cols_with_diffs": len(np.unique(col_indices)) if len(col_indices) > 0 else 0,
    }
