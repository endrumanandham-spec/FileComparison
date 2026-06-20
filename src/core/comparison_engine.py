"""
Core comparison engine for file comparison.

This module orchestrates the comparison process, routing to GPU or CPU
based on data size and available resources.
"""

import logging
import time
from typing import Optional
import numpy as np
import pandas as pd

from src.core.data_models import (
    FileData, DiffResult, DiffLocation, DifferenceType,
    ComparisonMode, ComparisonConfig, ProcessingStats
)
from src.gpu import cuda_utils
from src.gpu import comparison_kernels
from src.gpu import fallback_cpu

logger = logging.getLogger(__name__)


class ComparisonEngine:
    """
    Main comparison engine for comparing two files.
    
    Supports multiple comparison modes:
    - Cell-wise: Compare every cell in both files
    - Row-wise: Find matching rows between files
    - Column-wise: Find matching columns between files
    """
    
    def __init__(self, config: Optional[ComparisonConfig] = None):
        """
        Initialize the comparison engine.
        
        Args:
            config (ComparisonConfig): Comparison configuration
        """
        self.config = config or ComparisonConfig()
        self.stats = ProcessingStats()
        logger.info(f"ComparisonEngine initialized with config: {self.config}")
    
    def compare(self, file1: FileData, file2: FileData) -> DiffResult:
        """
        Compare two files.
        
        Args:
            file1 (FileData): First file data
            file2 (FileData): Second file data
        
        Returns:
            DiffResult: Comparison results
        """
        start_time = time.time()
        logger.info(f"Starting comparison: {file1.file_path} vs {file2.file_path}")
        logger.info(f"Comparison mode: {self.config.comparison_mode.value}")
        
        # Create result object
        result = DiffResult(
            file1_path=file1.file_path,
            file2_path=file2.file_path,
            comparison_mode=self.config.comparison_mode,
            config=self.config
        )
        
        try:
            # Route to appropriate comparison method
            if self.config.comparison_mode == ComparisonMode.CELL_WISE:
                self._compare_cell_wise(file1, file2, result)
            elif self.config.comparison_mode == ComparisonMode.ROW_WISE:
                self._compare_row_wise(file1, file2, result)
            elif self.config.comparison_mode == ComparisonMode.COLUMN_WISE:
                self._compare_column_wise(file1, file2, result)
            else:
                raise ValueError(f"Unknown comparison mode: {self.config.comparison_mode}")
        
        except Exception as e:
            logger.error(f"Comparison failed: {e}", exc_info=True)
            raise
        
        finally:
            # Update timing
            result.comparison_duration_seconds = time.time() - start_time
            result.used_gpu = self.stats.gpu_used
            result.gpu_memory_used_mb = self.stats.gpu_memory_used_mb
            
            logger.info(f"Comparison complete in {result.comparison_duration_seconds:.2f}s")
            logger.info(f"Total differences: {result.total_differences}")
            logger.info(f"GPU used: {result.used_gpu}")
        
        return result
    
    def _compare_cell_wise(self, file1: FileData, file2: FileData,
                          result: DiffResult) -> None:
        """
        Perform cell-wise comparison.
        
        Args:
            file1 (FileData): First file
            file2 (FileData): Second file
            result (DiffResult): Result object to populate
        """
        # Get arrays from DataFrames
        arr1 = file1.dataframe.values
        arr2 = file2.dataframe.values
        
        logger.debug(f"Array 1 shape: {arr1.shape}")
        logger.debug(f"Array 2 shape: {arr2.shape}")
        
        # Decide whether to use GPU
        use_gpu = self._should_use_gpu(file1.row_count)
        logger.info(f"Using GPU: {use_gpu}")
        self.stats.gpu_used = use_gpu
        
        # Perform comparison
        if use_gpu and cuda_utils.is_gpu_available():
            row_indices, col_indices, values1, values2 = (
                comparison_kernels.cupy_cell_wise_comparison(
                    arr1, arr2,
                    case_sensitive=self.config.case_sensitive,
                    ignore_whitespace=self.config.ignore_whitespace
                )
            )
            self.stats.gpu_memory_used_mb = cuda_utils.get_gpu_memory_usage()
        else:
            comparison_result = fallback_cpu.cpu_vectorized_comparison(
                arr1, arr2,
                case_sensitive=self.config.case_sensitive,
                ignore_whitespace=self.config.ignore_whitespace
            )
            row_indices = comparison_result["row_indices"]
            col_indices = comparison_result["col_indices"]
            values1 = comparison_result["values_arr1"]
            values2 = comparison_result["values_arr2"]
        
        # Update stats
        result.total_cells_checked = arr1.size if arr1.shape == arr2.shape else max(arr1.size, arr2.size)
        self.stats.rows_processed = max(file1.row_count, file2.row_count)
        self.stats.cells_processed = result.total_cells_checked
        
        # Create DiffLocation objects
        for i, (row_idx, col_idx) in enumerate(zip(row_indices, col_indices)):
            # Get column name
            if col_idx < len(file1.columns):
                col_name = file1.columns[col_idx]
            elif col_idx < len(file2.columns):
                col_name = file2.columns[col_idx]
            else:
                col_name = f"Column_{col_idx}"
            
            # Create difference location
            diff_loc = DiffLocation(
                row_index=int(row_idx),
                column_name=col_name,
                value_file1=values1[i],
                value_file2=values2[i],
                difference_type=self._determine_difference_type(values1[i], values2[i])
            )
            result.differences.append(diff_loc)
        
        self.stats.differences_found = len(result.differences)
        logger.info(f"Found {len(result.differences)} cell differences")
    
    def _compare_row_wise(self, file1: FileData, file2: FileData,
                         result: DiffResult) -> None:
        """
        Perform row-wise comparison (find matching rows).
        
        Args:
            file1 (FileData): First file
            file2 (FileData): Second file
            result (DiffResult): Result object to populate
        """
        arr1 = file1.dataframe.values
        arr2 = file2.dataframe.values
        
        logger.debug(f"Array 1 shape: {arr1.shape}")
        logger.debug(f"Array 2 shape: {arr2.shape}")
        
        # Use CPU for row-wise (better for sparse matching)
        row_match_result = fallback_cpu.cpu_match_rows(arr1, arr2)
        
        matching_rows = row_match_result["matching_rows"]
        unmatched_rows1 = row_match_result["unmatched_rows_arr1"]
        unmatched_rows2 = row_match_result["unmatched_rows_arr2"]
        
        # Create difference locations for unmatched rows
        for row_idx in unmatched_rows1:
            diff_loc = DiffLocation(
                row_index=row_idx,
                row_identifier=f"Row_{row_idx}_in_file1",
                difference_type=DifferenceType.MISSING_IN_FILE2
            )
            result.differences.append(diff_loc)
        
        for row_idx in unmatched_rows2:
            diff_loc = DiffLocation(
                row_index=row_idx,
                row_identifier=f"Row_{row_idx}_in_file2",
                difference_type=DifferenceType.MISSING_IN_FILE1
            )
            result.differences.append(diff_loc)
        
        self.stats.differences_found = len(result.differences)
        self.stats.rows_processed = max(file1.row_count, file2.row_count)
        logger.info(f"Row matching: {len(matching_rows)} matching, "
                   f"{len(unmatched_rows1)} unmatched in file1, "
                   f"{len(unmatched_rows2)} unmatched in file2")
    
    def _compare_column_wise(self, file1: FileData, file2: FileData,
                            result: DiffResult) -> None:
        """
        Perform column-wise comparison (find matching columns).
        
        Args:
            file1 (FileData): First file
            file2 (FileData): Second file
            result (DiffResult): Result object to populate
        """
        arr1 = file1.dataframe.values
        arr2 = file2.dataframe.values
        
        logger.debug(f"Array 1 shape: {arr1.shape}")
        logger.debug(f"Array 2 shape: {arr2.shape}")
        
        # Use CPU for column-wise
        col_match_result = fallback_cpu.cpu_match_columns(arr1, arr2)
        
        matching_cols = col_match_result["matching_columns"]
        unmatched_cols1 = col_match_result["unmatched_columns_arr1"]
        unmatched_cols2 = col_match_result["unmatched_columns_arr2"]
        
        # Create difference locations for unmatched columns
        for col_idx in unmatched_cols1:
            col_name = file1.columns[col_idx] if col_idx < len(file1.columns) else f"Column_{col_idx}"
            diff_loc = DiffLocation(
                column_name=col_name,
                difference_type=DifferenceType.MISSING_IN_FILE2
            )
            result.differences.append(diff_loc)
        
        for col_idx in unmatched_cols2:
            col_name = file2.columns[col_idx] if col_idx < len(file2.columns) else f"Column_{col_idx}"
            diff_loc = DiffLocation(
                column_name=col_name,
                difference_type=DifferenceType.MISSING_IN_FILE1
            )
            result.differences.append(diff_loc)
        
        self.stats.differences_found = len(result.differences)
        logger.info(f"Column matching: {len(matching_cols)} matching, "
                   f"{len(unmatched_cols1)} unmatched in file1, "
                   f"{len(unmatched_cols2)} unmatched in file2")
    
    def _should_use_gpu(self, num_rows: int) -> bool:
        """
        Determine if GPU should be used.
        
        Args:
            num_rows (int): Number of rows in dataset
        
        Returns:
            bool: True if GPU should be used
        """
        if not self.config.use_gpu:
            return False
        
        from src.config import GPU_ROW_THRESHOLD, GPU_MEMORY_THRESHOLD_MB
        
        return cuda_utils.should_use_gpu(
            num_rows,
            gpu_memory_threshold_mb=GPU_MEMORY_THRESHOLD_MB,
            gpu_row_threshold=GPU_ROW_THRESHOLD
        )
    
    def _determine_difference_type(self, val1, val2) -> DifferenceType:
        """
        Determine the type of difference between two values.
        
        Args:
            val1: Value from file 1
            val2: Value from file 2
        
        Returns:
            DifferenceType: Type of difference detected
        """
        # Check for missing values
        if val1 is None or (isinstance(val1, float) and np.isnan(val1)):
            return DifferenceType.MISSING_IN_FILE1
        if val2 is None or (isinstance(val2, float) and np.isnan(val2)):
            return DifferenceType.MISSING_IN_FILE2
        
        # Check for type mismatch
        if type(val1) != type(val2):
            return DifferenceType.TYPE_MISMATCH
        
        # Default: value mismatch
        return DifferenceType.VALUE_MISMATCH
    
    def set_config(self, config: ComparisonConfig) -> None:
        """
        Update comparison configuration.
        
        Args:
            config (ComparisonConfig): New configuration
        """
        self.config = config
        logger.info(f"Configuration updated: {self.config}")
    
    def get_stats(self) -> ProcessingStats:
        """
        Get processing statistics.
        
        Returns:
            ProcessingStats: Statistics from last comparison
        """
        return self.stats
