"""
Export handlers for saving comparison and validation results.

Supports multiple export formats: CSV, Excel, JSON
"""

import logging
import json
from typing import Optional, Dict, Any
from pathlib import Path
import pandas as pd

from src.core.data_models import DiffResult, ValidationResult

logger = logging.getLogger(__name__)


class ExportHandler:
    """Handles exporting comparison and validation results."""
    
    @staticmethod
    def export_diff_result(result: DiffResult, output_path: str,
                          format: str = "csv") -> bool:
        """
        Export comparison results to file.
        
        Args:
            result (DiffResult): Comparison result
            output_path (str): Output file path
            format (str): Export format ('csv', 'xlsx', 'json')
        
        Returns:
            bool: True if successful
        """
        logger.info(f"Exporting diff result to {output_path} (format={format})")
        
        try:
            # Create DataFrame from differences
            diffs_list = []
            for diff in result.differences:
                diffs_list.append({
                    "Row": diff.row_index,
                    "Column": diff.column_name,
                    "Value_File1": str(diff.value_file1),
                    "Value_File2": str(diff.value_file2),
                    "Type": diff.difference_type.value,
                })
            
            diffs_df = pd.DataFrame(diffs_list)
            
            # Export based on format
            if format.lower() == "csv":
                ExportHandler._export_csv(diffs_df, output_path)
            elif format.lower() == "xlsx":
                ExportHandler._export_excel(diffs_df, output_path, result)
            elif format.lower() == "json":
                ExportHandler._export_json_diff(result, output_path)
            else:
                raise ValueError(f"Unknown export format: {format}")
            
            logger.info(f"Successfully exported {len(diffs_list)} differences")
            return True
        
        except Exception as e:
            logger.error(f"Failed to export diff result: {e}")
            return False
    
    @staticmethod
    def export_validation_result(result: ValidationResult, output_path: str,
                                format: str = "csv") -> bool:
        """
        Export validation results to file.
        
        Args:
            result (ValidationResult): Validation result
            output_path (str): Output file path
            format (str): Export format ('csv', 'xlsx', 'json')
        
        Returns:
            bool: True if successful
        """
        logger.info(f"Exporting validation result to {output_path} (format={format})")
        
        try:
            # Create DataFrame from errors
            errors_list = []
            for error in result.errors:
                errors_list.append({
                    "Row": error.row_index,
                    "Column": error.column_name,
                    "Error_Type": error.error_type.value,
                    "Message": error.message,
                    "Severity": error.severity,
                    "Value": str(error.value) if error.value is not None else "",
                })
            
            errors_df = pd.DataFrame(errors_list)
            
            # Export based on format
            if format.lower() == "csv":
                ExportHandler._export_csv(errors_df, output_path)
            elif format.lower() == "xlsx":
                ExportHandler._export_excel(errors_df, output_path, result)
            elif format.lower() == "json":
                ExportHandler._export_json_validation(result, output_path)
            else:
                raise ValueError(f"Unknown export format: {format}")
            
            logger.info(f"Successfully exported {len(errors_list)} validation errors")
            return True
        
        except Exception as e:
            logger.error(f"Failed to export validation result: {e}")
            return False
    
    @staticmethod
    def _export_csv(df: pd.DataFrame, output_path: str) -> None:
        """Export DataFrame to CSV."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        df.to_csv(output_path, index=False, encoding="utf-8")
        logger.debug(f"CSV exported to {output_path}")
    
    @staticmethod
    def _export_excel(df: pd.DataFrame, output_path: str,
                     result_metadata: Any = None) -> None:
        """Export DataFrame to Excel with metadata."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # Main data
            df.to_excel(writer, sheet_name='Results', index=False)
            
            # Summary sheet if available
            if result_metadata:
                summary_data = ExportHandler._create_summary_data(result_metadata)
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, sheet_name='Summary', index=False)
        
        logger.debug(f"Excel exported to {output_path}")
    
    @staticmethod
    def _export_json_diff(result: DiffResult, output_path: str) -> None:
        """Export difference results to JSON."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        from src.config import JSON_INDENT
        
        json_data = {
            "file1": result.file1_path,
            "file2": result.file2_path,
            "comparison_mode": result.comparison_mode.value,
            "total_differences": result.total_differences,
            "comparison_duration_seconds": result.comparison_duration_seconds,
            "gpu_used": result.used_gpu,
            "gpu_memory_used_mb": result.gpu_memory_used_mb,
            "summary": result.summary,
            "differences": [
                {
                    "row": diff.row_index,
                    "column": diff.column_name,
                    "value_file1": str(diff.value_file1),
                    "value_file2": str(diff.value_file2),
                    "type": diff.difference_type.value,
                }
                for diff in result.differences
            ]
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=JSON_INDENT)
        
        logger.debug(f"JSON exported to {output_path}")
    
    @staticmethod
    def _export_json_validation(result: ValidationResult, output_path: str) -> None:
        """Export validation results to JSON."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        from src.config import JSON_INDENT
        
        json_data = {
            "file": result.file_path,
            "is_valid": result.is_valid,
            "total_errors": result.error_count,
            "total_warnings": result.warning_count,
            "validation_duration_seconds": result.validation_duration_seconds,
            "validations_run": result.validations_run,
            "error_summary": result.error_count_by_type,
            "errors": [
                {
                    "row": error.row_index,
                    "column": error.column_name,
                    "type": error.error_type.value,
                    "message": error.message,
                    "severity": error.severity,
                    "value": str(error.value) if error.value is not None else None,
                }
                for error in result.errors
            ]
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=JSON_INDENT)
        
        logger.debug(f"JSON exported to {output_path}")
    
    @staticmethod
    def _create_summary_data(result: Any) -> list:
        """Create summary data for Excel sheet."""
        from src.core.data_models import DiffResult, ValidationResult
        
        if isinstance(result, DiffResult):
            return [
                {"Metric": "Total Differences", "Value": result.total_differences},
                {"Metric": "Comparison Mode", "Value": result.comparison_mode.value},
                {"Metric": "Duration (seconds)", "Value": f"{result.comparison_duration_seconds:.2f}"},
                {"Metric": "GPU Used", "Value": "Yes" if result.used_gpu else "No"},
                {"Metric": "GPU Memory (MB)", "Value": f"{result.gpu_memory_used_mb:.1f}"},
            ]
        elif isinstance(result, ValidationResult):
            return [
                {"Metric": "Is Valid", "Value": "Yes" if result.is_valid else "No"},
                {"Metric": "Total Errors", "Value": result.error_count},
                {"Metric": "Total Warnings", "Value": result.warning_count},
                {"Metric": "Duration (seconds)", "Value": f"{result.validation_duration_seconds:.2f}"},
                {"Metric": "Validations Run", "Value": len(result.validations_run)},
            ]
        return []
    
    @staticmethod
    def export_comparison_summary(result: DiffResult, output_path: str) -> bool:
        """
        Export a human-readable summary of comparison.
        
        Args:
            result (DiffResult): Comparison result
            output_path (str): Output file path
        
        Returns:
            bool: True if successful
        """
        try:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            lines = [
                "FILE COMPARISON SUMMARY",
                "=" * 80,
                "",
                f"File 1: {result.file1_path}",
                f"File 2: {result.file2_path}",
                f"Comparison Mode: {result.comparison_mode.value}",
                "",
                "RESULTS",
                "-" * 80,
                f"Total Differences: {result.total_differences}",
                f"Comparison Duration: {result.comparison_duration_seconds:.2f} seconds",
                f"GPU Used: {'Yes' if result.used_gpu else 'No'}",
                f"GPU Memory Used: {result.gpu_memory_used_mb:.1f} MB",
                "",
                "SUMMARY BY TYPE",
                "-" * 80,
            ]
            
            for diff_type, count in result.summary.items():
                lines.append(f"  {diff_type}: {count}")
            
            lines.extend([
                "",
                "TOP 20 DIFFERENCES",
                "-" * 80,
            ])
            
            for i, diff in enumerate(result.differences[:20]):
                lines.append(
                    f"  Row {diff.row_index}, Column '{diff.column_name}': "
                    f"{diff.value_file1} → {diff.value_file2}"
                )
            
            if len(result.differences) > 20:
                lines.append(f"  ... and {len(result.differences) - 20} more differences")
            
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines))
            
            logger.info(f"Summary exported to {output_path}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to export summary: {e}")
            return False
    
    @staticmethod
    def export_validation_summary(result: ValidationResult, output_path: str) -> bool:
        """
        Export a human-readable summary of validation.
        
        Args:
            result (ValidationResult): Validation result
            output_path (str): Output file path
        
        Returns:
            bool: True if successful
        """
        try:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            lines = [
                "FILE VALIDATION SUMMARY",
                "=" * 80,
                "",
                f"File: {result.file_path}",
                f"Status: {'✓ VALID' if result.is_valid else '✗ INVALID'}",
                f"Validation Duration: {result.validation_duration_seconds:.2f} seconds",
                "",
                "RESULTS",
                "-" * 80,
                f"Total Errors: {result.error_count}",
                f"Total Warnings: {result.warning_count}",
                f"Validations Run: {len(result.validations_run)}",
                "",
                "ERROR SUMMARY BY TYPE",
                "-" * 80,
            ]
            
            for error_type, count in result.error_count_by_type.items():
                lines.append(f"  {error_type}: {count}")
            
            lines.extend([
                "",
                "TOP 20 ERRORS",
                "-" * 80,
            ])
            
            for i, error in enumerate(result.errors[:20]):
                location = ""
                if error.row_index is not None and error.column_name:
                    location = f"Row {error.row_index}, Column '{error.column_name}'"
                elif error.row_index is not None:
                    location = f"Row {error.row_index}"
                elif error.column_name:
                    location = f"Column '{error.column_name}'"
                
                lines.append(
                    f"  [{error.severity.upper()}] {error.error_type.value}: {error.message}"
                )
                if location:
                    lines.append(f"           at {location}")
            
            if len(result.errors) > 20:
                lines.append(f"  ... and {len(result.errors) - 20} more errors")
            
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines))
            
            logger.info(f"Validation summary exported to {output_path}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to export validation summary: {e}")
            return False
