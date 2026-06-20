"""
CPU-only fallback implementations for GPU functions.

This module provides pure NumPy implementations of all comparison operations
for systems without GPU support or when GPU memory is insufficient.
"""

import logging
import numpy as np
from typing import Tuple, List

logger = logging.getLogger(__name__)


def cpu_vectorized_comparison(arr1: np.ndarray, arr2: np.ndarray,
                             case_sensitive: bool = True,
                             ignore_whitespace: bool = False) -> dict:
    """
    Pure CPU/NumPy vectorized comparison of two arrays.
    
    Args:
        arr1 (np.ndarray): First array (NxM)
        arr2 (np.ndarray): Second array (NxM)
        case_sensitive (bool): Whether comparison is case-sensitive
        ignore_whitespace (bool): Whether to strip whitespace
    
    Returns:
        dict: Comparison results with differences, matches, etc.
    """
    # Handle None/empty arrays
    if arr1 is None or arr2 is None:
        raise ValueError("Arrays cannot be None")
    
    # Ensure 2D arrays
    if arr1.ndim == 1:
        arr1 = arr1.reshape(-1, 1)
    if arr2.ndim == 1:
        arr2 = arr2.reshape(-1, 1)
    
    # Pad to same shape
    if arr1.shape != arr2.shape:
        max_rows = max(arr1.shape[0], arr2.shape[0])
        max_cols = max(arr1.shape[1], arr2.shape[1])
        
        padded1 = np.full((max_rows, max_cols), None, dtype=object)
        padded2 = np.full((max_rows, max_cols), None, dtype=object)
        
        padded1[:arr1.shape[0], :arr1.shape[1]] = arr1
        padded2[:arr2.shape[0], :arr2.shape[1]] = arr2
        
        arr1 = padded1
        arr2 = padded2
    
    # Element-wise comparison
    diff_mask = np.zeros(arr1.shape, dtype=bool)
    
    for i in range(arr1.shape[0]):
        for j in range(arr1.shape[1]):
            val1 = arr1[i, j]
            val2 = arr2[i, j]
            
            # Compare values
            if not _compare_values(val1, val2, case_sensitive, ignore_whitespace):
                diff_mask[i, j] = True
    
    # Get difference locations
    row_indices, col_indices = np.where(diff_mask)
    
    # Create result dictionary
    results = {
        "row_indices": row_indices,
        "col_indices": col_indices,
        "values_arr1": arr1[diff_mask],
        "values_arr2": arr2[diff_mask],
        "total_differences": len(row_indices),
        "total_cells": arr1.size,
        "difference_percentage": (len(row_indices) / arr1.size * 100) if arr1.size > 0 else 0,
    }
    
    return results


def cpu_match_rows(arr1: np.ndarray, arr2: np.ndarray) -> dict:
    """
    Find matching rows between two arrays (row-wise comparison).
    
    Args:
        arr1 (np.ndarray): First array
        arr2 (np.ndarray): Second array
    
    Returns:
        dict: Matching and unmatched row indices
    """
    matching_rows = []
    unmatched_rows1 = list(range(arr1.shape[0]))
    unmatched_rows2 = list(range(arr2.shape[0]))
    
    # Compare each row
    for i in range(arr1.shape[0]):
        row1 = arr1[i]
        for j in range(arr2.shape[0]):
            if j not in unmatched_rows2:
                continue
            
            row2 = arr2[j]
            
            # Handle different lengths
            if len(row1) != len(row2):
                continue
            
            # Check if rows match
            if _rows_equal(row1, row2):
                matching_rows.append((i, j))
                unmatched_rows1.remove(i)
                unmatched_rows2.remove(j)
                break
    
    return {
        "matching_rows": matching_rows,
        "unmatched_rows_arr1": unmatched_rows1,
        "unmatched_rows_arr2": unmatched_rows2,
    }


def cpu_match_columns(arr1: np.ndarray, arr2: np.ndarray) -> dict:
    """
    Find matching columns between two arrays (column-wise comparison).
    
    Args:
        arr1 (np.ndarray): First array
        arr2 (np.ndarray): Second array
    
    Returns:
        dict: Matching and unmatched column indices
    """
    matching_cols = []
    unmatched_cols1 = list(range(arr1.shape[1]))
    unmatched_cols2 = list(range(arr2.shape[1]))
    
    # Compare each column
    for i in range(arr1.shape[1]):
        col1 = arr1[:, i]
        for j in range(arr2.shape[1]):
            if j not in unmatched_cols2:
                continue
            
            col2 = arr2[:, j]
            
            # Check if columns match
            if _columns_equal(col1, col2):
                matching_cols.append((i, j))
                unmatched_cols1.remove(i)
                unmatched_cols2.remove(j)
                break
    
    return {
        "matching_columns": matching_cols,
        "unmatched_columns_arr1": unmatched_cols1,
        "unmatched_columns_arr2": unmatched_cols2,
    }


def cpu_find_duplicates(arr: np.ndarray) -> List[Tuple[int, int]]:
    """
    Find duplicate rows in array.
    
    Args:
        arr (np.ndarray): Input array
    
    Returns:
        List[Tuple[int, int]]: List of duplicate row index pairs
    """
    duplicates = []
    
    for i in range(arr.shape[0]):
        for j in range(i + 1, arr.shape[0]):
            if _rows_equal(arr[i], arr[j]):
                duplicates.append((i, j))
    
    return duplicates


def cpu_null_check(arr: np.ndarray) -> List[Tuple[int, int]]:
    """
    Find cells with None/NaN values.
    
    Args:
        arr (np.ndarray): Input array
    
    Returns:
        List[Tuple[int, int]]: List of (row, col) indices with null values
    """
    nulls = []
    
    for i in range(arr.shape[0]):
        for j in range(arr.shape[1]):
            val = arr[i, j]
            if val is None or (isinstance(val, float) and np.isnan(val)):
                nulls.append((i, j))
    
    return nulls


def cpu_find_whitespace_issues(arr: np.ndarray) -> List[Tuple[int, int, str]]:
    """
    Find cells with leading/trailing whitespace issues.
    
    Args:
        arr (np.ndarray): Input array
    
    Returns:
        List[Tuple[int, int, str]]: List of (row, col, value) with whitespace issues
    """
    issues = []
    
    for i in range(arr.shape[0]):
        for j in range(arr.shape[1]):
            val = arr[i, j]
            if val is None:
                continue
            
            val_str = str(val)
            if val_str != val_str.strip():
                issues.append((i, j, val_str))
    
    return issues


def cpu_case_consistency_check(arr: np.ndarray, column_index: int) -> List[Tuple[int, str]]:
    """
    Check for case inconsistencies in a column (e.g., "yes", "Yes", "YES").
    
    Args:
        arr (np.ndarray): Input array
        column_index (int): Column to check
    
    Returns:
        List[Tuple[int, str]]: List of (row, value) with case variations
    """
    # Get unique values (ignoring case)
    column_data = arr[:, column_index]
    value_variants = {}
    
    for row, val in enumerate(column_data):
        if val is None:
            continue
        
        val_str = str(val)
        key = val_str.lower()
        
        if key not in value_variants:
            value_variants[key] = []
        value_variants[key].append((row, val_str))
    
    # Find columns with multiple case variants
    issues = []
    for key, variants in value_variants.items():
        if len(variants) > 1:
            # Multiple case variants exist
            for row, val in variants:
                issues.append((row, val))
    
    return issues


def cpu_numeric_validation(arr: np.ndarray, column_index: int) -> List[Tuple[int, str]]:
    """
    Validate that column contains only numeric values.
    
    Args:
        arr (np.ndarray): Input array
        column_index (int): Column to validate
    
    Returns:
        List[Tuple[int, str]]: List of (row, value) with non-numeric values
    """
    issues = []
    column_data = arr[:, column_index]
    
    for row, val in enumerate(column_data):
        if val is None:
            continue
        
        try:
            float(val)
        except (ValueError, TypeError):
            issues.append((row, str(val)))
    
    return issues


def cpu_date_format_validation(arr: np.ndarray, column_index: int,
                               date_format: str = "%Y-%m-%d") -> List[Tuple[int, str]]:
    """
    Validate that column matches expected date format.
    
    Args:
        arr (np.ndarray): Input array
        column_index (int): Column to validate
        date_format (str): Expected date format
    
    Returns:
        List[Tuple[int, str]]: List of (row, value) with invalid dates
    """
    from datetime import datetime
    
    issues = []
    column_data = arr[:, column_index]
    
    for row, val in enumerate(column_data):
        if val is None:
            continue
        
        val_str = str(val)
        try:
            datetime.strptime(val_str, date_format)
        except ValueError:
            issues.append((row, val_str))
    
    return issues


# ============================================================================
# Helper Functions
# ============================================================================

def _compare_values(val1, val2, case_sensitive: bool,
                   ignore_whitespace: bool) -> bool:
    """
    Compare two values with options.
    
    Args:
        val1: First value
        val2: Second value
        case_sensitive (bool): Case sensitivity flag
        ignore_whitespace (bool): Ignore whitespace flag
    
    Returns:
        bool: True if values are equal
    """
    # Handle None
    if val1 is None and val2 is None:
        return True
    if val1 is None or val2 is None:
        return False
    
    # Handle NaN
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
    
    # Apply whitespace handling
    if ignore_whitespace:
        str1 = str1.strip()
        str2 = str2.strip()
    
    # Apply case handling
    if not case_sensitive:
        str1 = str1.lower()
        str2 = str2.lower()
    
    return str1 == str2


def _rows_equal(row1: np.ndarray, row2: np.ndarray) -> bool:
    """Check if two rows are equal."""
    if len(row1) != len(row2):
        return False
    
    for v1, v2 in zip(row1, row2):
        if not _compare_values(v1, v2, True, False):
            return False
    
    return True


def _columns_equal(col1: np.ndarray, col2: np.ndarray) -> bool:
    """Check if two columns are equal (handling different lengths)."""
    min_len = min(len(col1), len(col2))
    
    for v1, v2 in zip(col1[:min_len], col2[:min_len]):
        if not _compare_values(v1, v2, True, False):
            return False
    
    return True
