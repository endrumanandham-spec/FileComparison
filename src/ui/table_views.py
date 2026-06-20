"""
Custom PyQt5 table models and views with highlighting support.
"""

from PyQt5.QtWidgets import (
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView
)
from PyQt5.QtCore import Qt, QVariant
from PyQt5.QtGui import QColor, QBrush, QFont
from typing import List, Tuple, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class HighlightTableWidget(QTableWidget):
    """
    Custom table widget with cell highlighting support.
    """
    
    def __init__(self, parent=None):
        """
        Initialize the table widget.
        
        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        self.highlight_map = {}  # Maps (row, col) to color
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup table appearance."""
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setAlternatingRowColors(True)
        self.setShowGrid(True)
        
        # Setup header
        horizontal_header = self.horizontalHeader()
        horizontal_header.setSectionResizeMode(QHeaderView.Stretch)
        
        vertical_header = self.verticalHeader()
        vertical_header.setVisible(True)
    
    def set_data(self, data: List[List], headers: List[str] = None):
        """
        Set table data.
        
        Args:
            data (List[List]): Table data rows
            headers (List[str]): Column headers
        """
        self.setRowCount(len(data))
        
        # Set columns based on first row or headers
        if data:
            num_cols = len(data[0])
        elif headers:
            num_cols = len(headers)
        else:
            num_cols = 0
        
        self.setColumnCount(num_cols)
        
        # Set headers
        if headers:
            self.setHorizontalHeaderLabels(headers)
        
        # Populate data
        for row_idx, row in enumerate(data):
            for col_idx, value in enumerate(row):
                item = QTableWidgetItem(str(value) if value is not None else "")
                self.setItem(row_idx, col_idx, item)
    
    def highlight_cell(self, row: int, col: int, color: QColor):
        """
        Highlight a cell with a specific color.
        
        Args:
            row (int): Row index
            col (int): Column index
            color (QColor): Highlight color
        """
        item = self.item(row, col)
        if item:
            item.setBackground(QBrush(color))
            self.highlight_map[(row, col)] = color
    
    def clear_highlights(self):
        """Clear all highlighting."""
        for (row, col) in self.highlight_map:
            item = self.item(row, col)
            if item:
                item.setBackground(QBrush(Qt.white))
        self.highlight_map.clear()
    
    def highlight_differences(self, differences: List[Tuple[int, int]],
                             color: QColor = None):
        """
        Highlight differences.
        
        Args:
            differences (List[Tuple[int, int]]): List of (row, col) tuples
            color (QColor): Highlight color
        """
        from src.config import HIGHLIGHT_COLORS
        
        if color is None:
            color = QColor(HIGHLIGHT_COLORS["difference"])
        
        for row, col in differences:
            if row < self.rowCount() and col < self.columnCount():
                self.highlight_cell(row, col, color)
    
    def highlight_errors(self, errors: List[Tuple[int, int]],
                        color: QColor = None):
        """
        Highlight validation errors.
        
        Args:
            errors (List[Tuple[int, int]]): List of (row, col) tuples
            color (QColor): Highlight color
        """
        from src.config import HIGHLIGHT_COLORS
        
        if color is None:
            color = QColor(HIGHLIGHT_COLORS["error"])
        
        for row, col in errors:
            if row < self.rowCount() and col < self.columnCount():
                self.highlight_cell(row, col, color)
    
    def get_selected_row(self) -> Optional[int]:
        """Get currently selected row index."""
        selected = self.selectedIndexes()
        if selected:
            return selected[0].row()
        return None
    
    def get_selected_rows(self) -> List[int]:
        """Get all selected row indices."""
        rows = set()
        for index in self.selectedIndexes():
            rows.add(index.row())
        return sorted(list(rows))


class DiffTableWidget(HighlightTableWidget):
    """Table widget specialized for displaying comparison differences."""
    
    def __init__(self, parent=None):
        """Initialize the diff table."""
        super().__init__(parent)
        self.diff_data = []
    
    def populate_differences(self, diffs):
        """
        Populate table with difference results.
        
        Args:
            diffs: List of DiffLocation objects or dict data
        """
        self.diff_data = diffs
        
        # Create display data
        display_data = []
        for diff in diffs:
            if hasattr(diff, '__dict__'):
                row_data = [
                    diff.row_index,
                    diff.column_name,
                    str(diff.value_file1),
                    str(diff.value_file2),
                    diff.difference_type.value if hasattr(diff.difference_type, 'value') else str(diff.difference_type),
                ]
            else:
                row_data = list(diff.values()) if isinstance(diff, dict) else list(diff)
            
            display_data.append(row_data)
        
        # Set table data
        headers = ["Row", "Column", "Value (File 1)", "Value (File 2)", "Type"]
        self.set_data(display_data, headers)
        
        # Resize columns to content
        for col in range(len(headers)):
            self.resizeColumnToContents(col)
        
        logger.info(f"Populated diff table with {len(diffs)} differences")
    
    def export_to_csv(self, file_path: str):
        """Export table data to CSV."""
        try:
            import csv
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                # Write headers
                headers = [self.horizontalHeaderItem(col).text() for col in range(self.columnCount())]
                writer.writerow(headers)
                # Write data
                for row in range(self.rowCount()):
                    row_data = [self.item(row, col).text() for col in range(self.columnCount())]
                    writer.writerow(row_data)
            logger.info(f"Exported table to CSV: {file_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to export to CSV: {e}")
            return False


class ValidationTableWidget(HighlightTableWidget):
    """Table widget specialized for displaying validation errors."""
    
    def __init__(self, parent=None):
        """Initialize the validation table."""
        super().__init__(parent)
        self.error_data = []
    
    def populate_errors(self, errors):
        """
        Populate table with validation errors.
        
        Args:
            errors: List of ValidationError objects or dict data
        """
        self.error_data = errors
        
        # Create display data
        display_data = []
        for error in errors:
            if hasattr(error, '__dict__'):
                row_data = [
                    error.row_index if error.row_index is not None else "-",
                    error.column_name if error.column_name else "-",
                    error.error_type.value if hasattr(error.error_type, 'value') else str(error.error_type),
                    error.message,
                    error.severity,
                    str(error.value) if error.value is not None else "",
                ]
            else:
                row_data = list(error.values()) if isinstance(error, dict) else list(error)
            
            display_data.append(row_data)
        
        # Set table data
        headers = ["Row", "Column", "Error Type", "Message", "Severity", "Value"]
        self.set_data(display_data, headers)
        
        # Color code by severity
        for row in range(len(display_data)):
            severity = display_data[row][4]  # Severity column
            if severity == "error":
                color = QColor("#FFB6C1")  # Light red
            elif severity == "warning":
                color = QColor("#FFD700")  # Gold
            else:
                color = QColor("#87CEEB")  # Sky blue
            
            for col in range(self.columnCount()):
                item = self.item(row, col)
                if item:
                    item.setBackground(QBrush(color))
        
        # Resize columns
        for col in range(len(headers)):
            self.resizeColumnToContents(col)
        
        logger.info(f"Populated error table with {len(errors)} errors")
    
    def get_error_summary(self) -> Dict[str, int]:
        """Get summary of errors by type."""
        summary = {}
        for row in range(self.rowCount()):
            error_type = self.item(row, 2).text()  # Error Type column
            summary[error_type] = summary.get(error_type, 0) + 1
        return summary
