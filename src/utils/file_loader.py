"""
File loading utilities for CSV and Excel files.

Handles encoding detection, delimiter detection, and various file formats.
"""

import logging
import os
from typing import Optional, Tuple
import pandas as pd
import numpy as np

from src.core.data_models import FileData

logger = logging.getLogger(__name__)


class FileLoader:
    """Handles loading of CSV and Excel files."""
    
    @staticmethod
    def load_file(file_path: str, encoding: Optional[str] = None,
                 delimiter: Optional[str] = None) -> FileData:
        """
        Load a file (CSV or Excel) into a FileData object.
        
        Args:
            file_path (str): Path to file
            encoding (str): Encoding for CSV (None = auto-detect)
            delimiter (str): Delimiter for CSV (None = auto-detect)
        
        Returns:
            FileData: Loaded file data
        
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file format is not supported
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        file_size = os.path.getsize(file_path)
        file_ext = os.path.splitext(file_path)[1].lower()
        
        logger.info(f"Loading file: {file_path} ({file_size} bytes)")
        
        try:
            if file_ext == ".csv":
                return FileLoader._load_csv(file_path, encoding, delimiter, file_size)
            elif file_ext in [".xlsx", ".xls"]:
                return FileLoader._load_excel(file_path, file_size)
            else:
                raise ValueError(f"Unsupported file format: {file_ext}")
        
        except Exception as e:
            logger.error(f"Failed to load file {file_path}: {e}")
            raise
    
    @staticmethod
    def _load_csv(file_path: str, encoding: Optional[str] = None,
                 delimiter: Optional[str] = None, file_size: int = 0) -> FileData:
        """
        Load a CSV file with encoding and delimiter detection.
        
        Args:
            file_path (str): Path to CSV file
            encoding (str): Encoding (None = auto-detect)
            delimiter (str): Delimiter (None = auto-detect)
            file_size (int): File size in bytes
        
        Returns:
            FileData: Loaded CSV data
        """
        # Auto-detect encoding if not specified
        if encoding is None:
            encoding = FileLoader._detect_encoding(file_path)
        
        # Auto-detect delimiter if not specified
        if delimiter is None:
            delimiter = FileLoader._detect_delimiter(file_path, encoding)
        
        logger.info(f"Loading CSV with encoding='{encoding}', delimiter='{delimiter}'")
        
        try:
            df = pd.read_csv(
                file_path,
                encoding=encoding,
                delimiter=delimiter,
                dtype=str,  # Keep all as strings to avoid type coercion
                na_filter=True  # Detect NaN values
            )
            
            logger.info(f"CSV loaded: {len(df)} rows × {len(df.columns)} columns")
            
            return FileData(
                file_path=file_path,
                dataframe=df,
                encoding=encoding,
                delimiter=delimiter,
                file_format="csv",
                file_size_bytes=file_size
            )
        
        except Exception as e:
            logger.error(f"Failed to load CSV: {e}")
            raise
    
    @staticmethod
    def _load_excel(file_path: str, file_size: int = 0) -> FileData:
        """
        Load an Excel file.
        
        Args:
            file_path (str): Path to Excel file
            file_size (int): File size in bytes
        
        Returns:
            FileData: Loaded Excel data
        """
        logger.info("Loading Excel file")
        
        try:
            # Try to read the first sheet
            df = pd.read_excel(
                file_path,
                dtype=str,  # Keep all as strings
                na_filter=True
            )
            
            file_ext = os.path.splitext(file_path)[1].lower()
            file_format = "xlsx" if file_ext == ".xlsx" else "xls"
            
            logger.info(f"Excel loaded: {len(df)} rows × {len(df.columns)} columns")
            
            return FileData(
                file_path=file_path,
                dataframe=df,
                encoding="utf-8",  # Excel is always UTF-8
                delimiter=None,    # Not applicable for Excel
                file_format=file_format,
                file_size_bytes=file_size
            )
        
        except Exception as e:
            logger.error(f"Failed to load Excel: {e}")
            raise
    
    @staticmethod
    def _detect_encoding(file_path: str) -> str:
        """
        Detect file encoding using chardet.
        
        Args:
            file_path (str): Path to file
        
        Returns:
            str: Detected encoding or 'utf-8' as fallback
        """
        from src.config import CSV_ENCODINGS
        
        # Try each encoding in order
        for encoding in CSV_ENCODINGS:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    f.read(1000)  # Read first 1KB
                logger.info(f"Detected encoding: {encoding}")
                return encoding
            except (UnicodeDecodeError, LookupError):
                continue
        
        # Fallback to utf-8
        logger.warning("Could not detect encoding, using UTF-8")
        return "utf-8"
    
    @staticmethod
    def _detect_delimiter(file_path: str, encoding: str) -> str:
        """
        Detect CSV delimiter by sampling the first few lines.
        
        Args:
            file_path (str): Path to CSV file
            encoding (str): File encoding
        
        Returns:
            str: Detected delimiter or ',' as fallback
        """
        from src.config import CSV_DELIMITERS
        
        try:
            # Read first line
            with open(file_path, 'r', encoding=encoding) as f:
                first_line = f.readline()
            
            # Count occurrences of each delimiter
            delimiter_counts = {d: first_line.count(d) for d in CSV_DELIMITERS}
            
            # Choose delimiter with highest count (excluding newline)
            best_delimiter = max(delimiter_counts, key=delimiter_counts.get)
            
            if delimiter_counts[best_delimiter] > 0:
                logger.info(f"Detected delimiter: '{best_delimiter}' (count: {delimiter_counts[best_delimiter]})")
                return best_delimiter
        
        except Exception as e:
            logger.warning(f"Failed to detect delimiter: {e}")
        
        # Fallback to comma
        logger.info("Using default delimiter: ','")
        return ","
    
    @staticmethod
    def reload_with_options(file_data: FileData, encoding: Optional[str] = None,
                           delimiter: Optional[str] = None) -> FileData:
        """
        Reload a file with different encoding/delimiter options.
        
        Args:
            file_data (FileData): Original file data
            encoding (str): New encoding (None = keep current)
            delimiter (str): New delimiter (None = keep current)
        
        Returns:
            FileData: Reloaded file data
        """
        if file_data.file_format == "csv":
            new_encoding = encoding or file_data.encoding
            new_delimiter = delimiter or file_data.delimiter
            
            logger.info(f"Reloading CSV with encoding='{new_encoding}', delimiter='{new_delimiter}'")
            
            return FileLoader._load_csv(
                file_data.file_path,
                new_encoding,
                new_delimiter,
                file_data.file_size_bytes
            )
        else:
            # For Excel, can't change encoding/delimiter
            logger.info("Reloading Excel file (encoding/delimiter not applicable)")
            return FileLoader._load_excel(file_data.file_path, file_data.file_size_bytes)
    
    @staticmethod
    def validate_file_can_load(file_path: str) -> Tuple[bool, str]:
        """
        Quick validation check without fully loading file.
        
        Args:
            file_path (str): Path to file
        
        Returns:
            Tuple[bool, str]: (is_valid, error_message)
        """
        if not os.path.exists(file_path):
            return False, "File not found"
        
        file_size = os.path.getsize(file_path)
        from src.config import MAX_FILE_SIZE_MB
        
        if file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
            return False, f"File too large (>{MAX_FILE_SIZE_MB}MB)"
        
        file_ext = os.path.splitext(file_path)[1].lower()
        from src.config import SUPPORTED_EXTENSIONS
        
        if file_ext not in SUPPORTED_EXTENSIONS:
            return False, f"Unsupported file format: {file_ext}"
        
        return True, ""
