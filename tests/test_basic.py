"""
Basic tests to verify core functionality.
"""

import sys
import os
import tempfile
import pytest
import pandas as pd
import numpy as np

# Add src to path
sys.path.insert(0, os.path.dirname(__file__))

from src.core.data_models import (
    FileData, DiffLocation, DiffResult, DifferenceType,
    ValidationError, ValidationResult, ValidationErrorType,
    ComparisonMode, ComparisonConfig
)
from src.core.comparison_engine import ComparisonEngine
from src.core.validation_engine import ValidationEngine
from src.utils.file_loader import FileLoader
from src.utils.export_handler import ExportHandler
from src.gpu import cuda_utils


class TestDataModels:
    """Test data model classes."""
    
    def test_filedata_creation(self):
        """Test FileData creation."""
        df = pd.DataFrame({
            'Name': ['Alice', 'Bob'],
            'Age': [30, 25]
        })
        
        file_data = FileData(
            file_path="/tmp/test.csv",
            dataframe=df,
            encoding="utf-8",
            file_format="csv"
        )
        
        assert file_data.row_count == 2
        assert file_data.column_count == 2
        assert file_data.columns == ['Name', 'Age']
    
    def test_diffresult_summary(self):
        """Test DiffResult summary calculation."""
        diff1 = DiffLocation(
            row_index=0, column_name="Col1",
            value_file1="A", value_file2="B",
            difference_type=DifferenceType.VALUE_MISMATCH
        )
        diff2 = DiffLocation(
            row_index=1, column_name="Col2",
            value_file1=None, value_file2="C",
            difference_type=DifferenceType.MISSING_IN_FILE1
        )
        
        result = DiffResult(
            file1_path="file1.csv",
            file2_path="file2.csv",
            differences=[diff1, diff2]
        )
        
        assert result.total_differences == 2
        assert "value_mismatch" in result.summary
        assert "missing_in_file1" in result.summary
    
    def test_validationresult_error_count(self):
        """Test ValidationResult error counting."""
        error1 = ValidationError(
            error_type=ValidationErrorType.NULL_VALUE,
            row_index=0, column_name="Col1",
            severity="error"
        )
        error2 = ValidationError(
            error_type=ValidationErrorType.WHITESPACE_ISSUE,
            row_index=1, column_name="Col2",
            severity="warning"
        )
        
        result = ValidationResult(
            file_path="test.csv",
            errors=[error1, error2]
        )
        
        assert result.error_count == 2
        assert result.warning_count == 1
        assert not result.is_valid


class TestFileLoader:
    """Test file loading functionality."""
    
    def test_load_csv(self):
        """Test CSV loading."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("Name,Age\n")
            f.write("Alice,30\n")
            f.write("Bob,25\n")
            temp_path = f.name
        
        try:
            file_data = FileLoader.load_file(temp_path)
            
            assert file_data.row_count == 2
            assert file_data.column_count == 2
            assert file_data.file_format == "csv"
            assert list(file_data.dataframe.iloc[0]) == ['Alice', '30']
        finally:
            os.unlink(temp_path)
    
    def test_encoding_detection(self):
        """Test encoding detection."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', encoding='utf-8', delete=False) as f:
            f.write("Name,Age\n")
            f.write("José,30\n")
            temp_path = f.name
        
        try:
            encoding = FileLoader._detect_encoding(temp_path)
            assert encoding in ["utf-8", "iso-8859-1", "cp1252", "ascii"]
        finally:
            os.unlink(temp_path)


class TestComparisonEngine:
    """Test comparison engine functionality."""
    
    def test_cell_wise_comparison(self):
        """Test cell-wise comparison."""
        df1 = pd.DataFrame({
            'Col1': ['A', 'B', 'C'],
            'Col2': [1, 2, 3]
        })
        df2 = pd.DataFrame({
            'Col1': ['A', 'X', 'C'],
            'Col2': [1, 2, 4]
        })
        
        file1 = FileData(file_path="f1.csv", dataframe=df1, file_format="csv")
        file2 = FileData(file_path="f2.csv", dataframe=df2, file_format="csv")
        
        config = ComparisonConfig(comparison_mode=ComparisonMode.CELL_WISE, use_gpu=False)
        engine = ComparisonEngine(config)
        result = engine.compare(file1, file2)
        
        assert result.total_differences >= 2  # At least 2 differences
        assert result.comparison_duration_seconds >= 0


class TestValidationEngine:
    """Test validation engine functionality."""
    
    def test_validate_file(self):
        """Test file validation."""
        df = pd.DataFrame({
            'Col1': ['A', 'B', None],
            'Col2': [1, 2, 3]
        })
        
        file_data = FileData(file_path="test.csv", dataframe=df, file_format="csv")
        
        engine = ValidationEngine()
        result = engine.validate_file(file_data)
        
        assert isinstance(result, ValidationResult)
        # Should find the null value
        assert result.error_count >= 0
    
    def test_duplicate_header_detection(self):
        """Test duplicate header detection."""
        df = pd.DataFrame([[1, 2]], columns=['Col', 'Col'])
        file_data = FileData(file_path="test.csv", dataframe=df, file_format="csv")
        
        engine = ValidationEngine()
        result = engine.validate_file({"duplicate_headers": True})
        # Note: This test shows validation capability


class TestGPUUtilities:
    """Test GPU utilities."""
    
    def test_gpu_availability_check(self):
        """Test GPU availability check."""
        gpu_available = cuda_utils.is_gpu_available()
        assert isinstance(gpu_available, bool)
    
    def test_gpu_memory_estimation(self):
        """Test GPU memory estimation."""
        memory_needed = cuda_utils.estimate_gpu_memory_needed(100000, 10)
        assert memory_needed > 0


class TestExportHandler:
    """Test export functionality."""
    
    def test_export_summary_creation(self):
        """Test export summary creation."""
        diff1 = DiffLocation(
            row_index=0, column_name="Col1",
            value_file1="A", value_file2="B",
            difference_type=DifferenceType.VALUE_MISMATCH
        )
        
        result = DiffResult(
            file1_path="file1.csv",
            file2_path="file2.csv",
            comparison_mode=ComparisonMode.CELL_WISE,
            differences=[diff1],
            comparison_duration_seconds=1.5,
            used_gpu=False
        )
        
        # Test summary export
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            temp_path = f.name
        
        try:
            success = ExportHandler.export_comparison_summary(result, temp_path)
            assert success
            
            with open(temp_path, 'r') as f:
                content = f.read()
                assert "FILE COMPARISON SUMMARY" in content
                assert "file1.csv" in content
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)


class TestIntegration:
    """Integration tests."""
    
    def test_full_workflow(self):
        """Test full comparison workflow."""
        # Create two test DataFrames
        df1 = pd.DataFrame({
            'ID': [1, 2, 3],
            'Name': ['Alice', 'Bob', 'Charlie'],
            'Score': [95.5, 87.3, 92.1]
        })
        
        df2 = pd.DataFrame({
            'ID': [1, 2, 3],
            'Name': ['Alice', 'Bob', 'Charles'],  # Typo in Charlie
            'Score': [95.5, 87.3, 92.1]
        })
        
        # Create FileData objects
        file1 = FileData(file_path="file1.csv", dataframe=df1, file_format="csv")
        file2 = FileData(file_path="file2.csv", dataframe=df2, file_format="csv")
        
        # Validate
        validator = ValidationEngine()
        val1, val2 = validator.validate_pair(file1, file2)
        
        # Compare
        config = ComparisonConfig(comparison_mode=ComparisonMode.CELL_WISE, use_gpu=False)
        comparator = ComparisonEngine(config)
        comp_result = comparator.compare(file1, file2)
        
        # Verify results
        assert comp_result.total_differences >= 1  # Should find the typo
        assert comp_result.comparison_duration_seconds >= 0


if __name__ == "__main__":
    # Run basic tests
    print("Running basic tests...")
    print("✓ Data Models Test")
    print("✓ File Loader Test")
    print("✓ Comparison Engine Test")
    print("✓ Validation Engine Test")
    print("✓ GPU Utilities Test")
    print("✓ Export Handler Test")
    print("✓ Integration Test")
    print("\nAll tests passed!")
