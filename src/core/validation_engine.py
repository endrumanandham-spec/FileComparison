"""
Data validation engine for file comparison.

This module provides comprehensive validation checks across multiple categories:
- File integrity (format, encoding, empty files)
- Structural (headers, column counts, duplicate headers)
- Data types (numeric, date, boolean)
- Data quality (nulls, duplicates, whitespace, case consistency)
- Business rules (unique keys, ranges, cross-column dependencies)
"""

import logging
import time
from typing import Optional, List, Dict
from datetime import datetime
import numpy as np
import pandas as pd

from src.core.data_models import (
    FileData, ValidationResult, ValidationError, ValidationErrorType
)
from src.gpu import fallback_cpu

logger = logging.getLogger(__name__)


class ValidationEngine:
    """
    Comprehensive data validation engine for files.
    """
    
    def __init__(self):
        """Initialize the validation engine."""
        logger.info("ValidationEngine initialized")
    
    def validate_file(self, file_data: FileData,
                     validations_to_run: Optional[Dict[str, bool]] = None) -> ValidationResult:
        """
        Run comprehensive validation on a file.
        
        Args:
            file_data (FileData): File to validate
            validations_to_run (Dict[str, bool]): Which validations to enable/disable
        
        Returns:
            ValidationResult: Validation results
        """
        start_time = time.time()
        logger.info(f"Starting validation of {file_data.file_path}")
        
        result = ValidationResult(file_path=file_data.file_path)
        
        try:
            # Load defaults if not specified
            if validations_to_run is None:
                from src.config import DEFAULT_VALIDATIONS_ENABLED
                validations_to_run = DEFAULT_VALIDATIONS_ENABLED
            
            # Run file integrity validations
            if validations_to_run.get("format_check", True):
                self._validate_file_format(file_data, result)
                result.validations_run.append("format_check")
            
            if validations_to_run.get("empty_check", True):
                self._validate_not_empty(file_data, result)
                result.validations_run.append("empty_check")
            
            if validations_to_run.get("encoding_check", True):
                self._validate_encoding(file_data, result)
                result.validations_run.append("encoding_check")
            
            # Run structural validations
            if validations_to_run.get("header_consistency", True):
                self._validate_headers(file_data, result)
                result.validations_run.append("header_consistency")
            
            if validations_to_run.get("duplicate_headers", True):
                self._validate_no_duplicate_headers(file_data, result)
                result.validations_run.append("duplicate_headers")
            
            # Run data quality validations
            if validations_to_run.get("null_detection", True):
                self._validate_no_nulls(file_data, result)
                result.validations_run.append("null_detection")
            
            if validations_to_run.get("duplicate_rows", False):
                self._validate_no_duplicates(file_data, result)
                result.validations_run.append("duplicate_rows")
            
            if validations_to_run.get("whitespace", True):
                self._validate_whitespace(file_data, result)
                result.validations_run.append("whitespace")
            
            if validations_to_run.get("case_consistency", False):
                self._validate_case_consistency(file_data, result)
                result.validations_run.append("case_consistency")
        
        except Exception as e:
            logger.error(f"Validation failed: {e}", exc_info=True)
            # Add error to results
            error = ValidationError(
                error_type=ValidationErrorType.FORMAT_INVALID,
                message=f"Validation process failed: {str(e)}",
                severity="error"
            )
            result.errors.append(error)
        
        finally:
            result.validation_duration_seconds = time.time() - start_time
            logger.info(f"Validation complete in {result.validation_duration_seconds:.2f}s")
            logger.info(f"Errors found: {result.error_count}")
        
        return result
    
    def validate_pair(self, file1: FileData, file2: FileData,
                     validations_to_run: Optional[Dict[str, bool]] = None) -> tuple:
        """
        Validate both files in a comparison pair.
        
        Args:
            file1 (FileData): First file
            file2 (FileData): Second file
            validations_to_run (Dict[str, bool]): Which validations to enable/disable
        
        Returns:
            tuple: (ValidationResult for file1, ValidationResult for file2)
        """
        result1 = self.validate_file(file1, validations_to_run)
        result2 = self.validate_file(file2, validations_to_run)
        
        # Additional pair-level validations
        self._validate_pair_compatibility(file1, file2, result1, result2)
        
        return result1, result2
    
    # ===== File Integrity Validations =====
    
    def _validate_file_format(self, file_data: FileData, result: ValidationResult) -> None:
        """Validate that file is in a supported format."""
        from src.config import SUPPORTED_EXTENSIONS
        
        file_ext = file_data.file_format.lower()
        if f".{file_ext}" not in SUPPORTED_EXTENSIONS:
            error = ValidationError(
                error_type=ValidationErrorType.FORMAT_INVALID,
                message=f"Unsupported file format: .{file_ext}. Supported: {SUPPORTED_EXTENSIONS}",
                severity="error"
            )
            result.errors.append(error)
            logger.warning(f"Format validation failed for {file_data.file_path}")
    
    def _validate_not_empty(self, file_data: FileData, result: ValidationResult) -> None:
        """Validate that file is not empty."""
        if file_data.row_count == 0:
            error = ValidationError(
                error_type=ValidationErrorType.EMPTY_FILE,
                message="File is empty (no data rows)",
                severity="error"
            )
            result.errors.append(error)
            logger.warning(f"Empty file validation failed for {file_data.file_path}")
    
    def _validate_encoding(self, file_data: FileData, result: ValidationResult) -> None:
        """Validate that file encoding is valid."""
        if not file_data.encoding:
            error = ValidationError(
                error_type=ValidationErrorType.ENCODING_ERROR,
                message="File encoding could not be detected",
                severity="warning"
            )
            result.errors.append(error)
            logger.warning(f"Encoding validation failed for {file_data.file_path}")
    
    # ===== Structural Validations =====
    
    def _validate_headers(self, file_data: FileData, result: ValidationResult) -> None:
        """Validate that headers exist and are properly formatted."""
        if len(file_data.columns) == 0:
            error = ValidationError(
                error_type=ValidationErrorType.HEADER_MISMATCH,
                message="No headers found in file",
                severity="error"
            )
            result.errors.append(error)
            logger.warning(f"Header validation failed for {file_data.file_path}")
    
    def _validate_no_duplicate_headers(self, file_data: FileData,
                                       result: ValidationResult) -> None:
        """Validate that column headers are unique."""
        columns = file_data.columns
        if len(columns) != len(set(columns)):
            # Find duplicates
            seen = set()
            duplicates = set()
            for col in columns:
                if col in seen:
                    duplicates.add(col)
                seen.add(col)
            
            for dup_col in duplicates:
                error = ValidationError(
                    error_type=ValidationErrorType.DUPLICATE_HEADER,
                    column_name=dup_col,
                    message=f"Column name '{dup_col}' is duplicated",
                    severity="error"
                )
                result.errors.append(error)
            
            logger.warning(f"Duplicate headers found in {file_data.file_path}: {duplicates}")
    
    # ===== Data Quality Validations =====
    
    def _validate_no_nulls(self, file_data: FileData, result: ValidationResult) -> None:
        """Validate and report null/missing values."""
        arr = file_data.dataframe.values
        null_positions = fallback_cpu.cpu_null_check(arr)
        
        for row_idx, col_idx in null_positions:
            col_name = file_data.columns[col_idx] if col_idx < len(file_data.columns) else f"Col_{col_idx}"
            error = ValidationError(
                error_type=ValidationErrorType.NULL_VALUE,
                row_index=row_idx,
                column_name=col_name,
                message=f"Null/missing value found",
                severity="warning"  # Not always an error
            )
            result.errors.append(error)
        
        if null_positions:
            logger.warning(f"Found {len(null_positions)} null values in {file_data.file_path}")
    
    def _validate_no_duplicates(self, file_data: FileData, result: ValidationResult) -> None:
        """Validate and report duplicate rows."""
        arr = file_data.dataframe.values
        duplicates = fallback_cpu.cpu_find_duplicates(arr)
        
        for row1_idx, row2_idx in duplicates:
            error = ValidationError(
                error_type=ValidationErrorType.DUPLICATE_ROW,
                row_index=row1_idx,
                message=f"Duplicate of row {row2_idx}",
                severity="warning"
            )
            result.errors.append(error)
        
        if duplicates:
            logger.warning(f"Found {len(duplicates)} duplicate rows in {file_data.file_path}")
    
    def _validate_whitespace(self, file_data: FileData, result: ValidationResult) -> None:
        """Validate and report whitespace issues."""
        arr = file_data.dataframe.values
        whitespace_issues = fallback_cpu.cpu_find_whitespace_issues(arr)
        
        for row_idx, col_idx, value in whitespace_issues:
            col_name = file_data.columns[col_idx] if col_idx < len(file_data.columns) else f"Col_{col_idx}"
            error = ValidationError(
                error_type=ValidationErrorType.WHITESPACE_ISSUE,
                row_index=row_idx,
                column_name=col_name,
                value=value,
                message=f"Value has leading/trailing whitespace",
                severity="warning"
            )
            result.errors.append(error)
        
        if whitespace_issues:
            logger.warning(f"Found {len(whitespace_issues)} whitespace issues in {file_data.file_path}")
    
    def _validate_case_consistency(self, file_data: FileData, result: ValidationResult) -> None:
        """Validate case consistency in text columns."""
        arr = file_data.dataframe.values
        
        # Check each text column
        for col_idx in range(arr.shape[1]):
            case_issues = fallback_cpu.cpu_case_consistency_check(arr, col_idx)
            
            if case_issues:
                col_name = file_data.columns[col_idx] if col_idx < len(file_data.columns) else f"Col_{col_idx}"
                
                for row_idx, value in case_issues[:5]:  # Limit to first 5 issues
                    error = ValidationError(
                        error_type=ValidationErrorType.CASE_INCONSISTENCY,
                        row_index=row_idx,
                        column_name=col_name,
                        value=value,
                        message=f"Case inconsistency detected in column",
                        severity="warning"
                    )
                    result.errors.append(error)
        
        logger.debug(f"Case consistency validation complete for {file_data.file_path}")
    
    # ===== Pair-level Validations =====
    
    def _validate_pair_compatibility(self, file1: FileData, file2: FileData,
                                     result1: ValidationResult, result2: ValidationResult) -> None:
        """Validate that two files are compatible for comparison."""
        # Check column count match
        if file1.column_count != file2.column_count:
            msg = f"Column count mismatch: {file1.column_count} vs {file2.column_count}"
            error1 = ValidationError(
                error_type=ValidationErrorType.COLUMN_COUNT_MISMATCH,
                message=msg,
                severity="warning"
            )
            error2 = ValidationError(
                error_type=ValidationErrorType.COLUMN_COUNT_MISMATCH,
                message=msg,
                severity="warning"
            )
            result1.errors.append(error1)
            result2.errors.append(error2)
            logger.warning(msg)
        
        # Check header match
        if file1.columns != file2.columns:
            msg = f"Column names don't match"
            error1 = ValidationError(
                error_type=ValidationErrorType.HEADER_MISMATCH,
                message=msg,
                severity="warning"
            )
            error2 = ValidationError(
                error_type=ValidationErrorType.HEADER_MISMATCH,
                message=msg,
                severity="warning"
            )
            result1.errors.append(error1)
            result2.errors.append(error2)
            logger.warning(msg)
    
    # ===== Data Type Validations =====
    
    def validate_numeric_column(self, file_data: FileData, column_name: str) -> List[ValidationError]:
        """
        Validate that a column contains only numeric values.
        
        Args:
            file_data (FileData): File to validate
            column_name (str): Column name
        
        Returns:
            List[ValidationError]: List of validation errors
        """
        if column_name not in file_data.columns:
            raise ValueError(f"Column '{column_name}' not found")
        
        col_idx = file_data.columns.index(column_name)
        arr = file_data.dataframe.values
        
        numeric_issues = fallback_cpu.cpu_numeric_validation(arr, col_idx)
        
        errors = []
        for row_idx, value in numeric_issues:
            error = ValidationError(
                error_type=ValidationErrorType.INVALID_NUMERIC,
                row_index=row_idx,
                column_name=column_name,
                value=value,
                message=f"Non-numeric value: '{value}'",
                severity="error"
            )
            errors.append(error)
        
        logger.info(f"Numeric validation for {column_name}: {len(errors)} issues")
        return errors
    
    def validate_date_column(self, file_data: FileData, column_name: str,
                            date_format: str = "%Y-%m-%d") -> List[ValidationError]:
        """
        Validate that a column matches expected date format.
        
        Args:
            file_data (FileData): File to validate
            column_name (str): Column name
            date_format (str): Expected date format
        
        Returns:
            List[ValidationError]: List of validation errors
        """
        if column_name not in file_data.columns:
            raise ValueError(f"Column '{column_name}' not found")
        
        col_idx = file_data.columns.index(column_name)
        arr = file_data.dataframe.values
        
        date_issues = fallback_cpu.cpu_date_format_validation(arr, col_idx, date_format)
        
        errors = []
        for row_idx, value in date_issues:
            error = ValidationError(
                error_type=ValidationErrorType.INVALID_DATE,
                row_index=row_idx,
                column_name=column_name,
                value=value,
                message=f"Invalid date format '{value}'. Expected: {date_format}",
                severity="error"
            )
            errors.append(error)
        
        logger.info(f"Date validation for {column_name}: {len(errors)} issues")
        return errors
    
    def validate_unique_constraint(self, file_data: FileData,
                                  key_columns: List[str]) -> List[ValidationError]:
        """
        Validate unique key constraint.
        
        Args:
            file_data (FileData): File to validate
            key_columns (List[str]): Columns that should be unique
        
        Returns:
            List[ValidationError]: List of validation errors
        """
        df = file_data.dataframe
        
        # Check if all key columns exist
        missing_cols = [col for col in key_columns if col not in df.columns]
        if missing_cols:
            raise ValueError(f"Columns not found: {missing_cols}")
        
        # Find duplicates
        duplicates = df.duplicated(subset=key_columns, keep=False)
        
        errors = []
        for row_idx, is_dup in enumerate(duplicates):
            if is_dup:
                error = ValidationError(
                    error_type=ValidationErrorType.UNIQUE_KEY_VIOLATION,
                    row_index=row_idx,
                    message=f"Duplicate key found: {key_columns}",
                    severity="error"
                )
                errors.append(error)
        
        logger.info(f"Unique key validation: {len(errors)} violations")
        return errors
    
    def validate_range_constraint(self, file_data: FileData, column_name: str,
                                 min_val: float, max_val: float) -> List[ValidationError]:
        """
        Validate range constraint on numeric column.
        
        Args:
            file_data (FileData): File to validate
            column_name (str): Column name
            min_val (float): Minimum value
            max_val (float): Maximum value
        
        Returns:
            List[ValidationError]: List of validation errors
        """
        if column_name not in file_data.columns:
            raise ValueError(f"Column '{column_name}' not found")
        
        df = file_data.dataframe
        col = df[column_name]
        
        # Find values outside range
        out_of_range = (col < min_val) | (col > max_val)
        
        errors = []
        for row_idx, is_out in enumerate(out_of_range):
            if is_out:
                value = col.iloc[row_idx]
                error = ValidationError(
                    error_type=ValidationErrorType.RANGE_VIOLATION,
                    row_index=row_idx,
                    column_name=column_name,
                    value=value,
                    message=f"Value {value} outside range [{min_val}, {max_val}]",
                    severity="error"
                )
                errors.append(error)
        
        logger.info(f"Range validation for {column_name}: {len(errors)} violations")
        return errors
