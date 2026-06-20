"""
Validation panel for displaying validation results and controls.
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel, QCheckBox,
    QPushButton, QTabWidget, QMessageBox, QScrollArea
)
from PyQt5.QtCore import Qt, pyqtSignal, QThread
import logging

from src.ui.table_views import ValidationTableWidget
from src.core.data_models import ValidationResult

logger = logging.getLogger(__name__)


class ValidationThread(QThread):
    """Worker thread for running validation in background."""
    
    progress_updated = pyqtSignal(int)
    validation_complete = pyqtSignal(ValidationResult, ValidationResult)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, engine, file1, file2, validations_to_run):
        """
        Initialize validation thread.
        
        Args:
            engine: Validation engine
            file1: First file data
            file2: Second file data
            validations_to_run: Dict of validations to enable/disable
        """
        super().__init__()
        self.engine = engine
        self.file1 = file1
        self.file2 = file2
        self.validations_to_run = validations_to_run
    
    def run(self):
        """Run validation."""
        try:
            self.progress_updated.emit(0)
            result1, result2 = self.engine.validate_pair(
                self.file1, self.file2, self.validations_to_run
            )
            self.validation_complete.emit(result1, result2)
        except Exception as e:
            self.error_occurred.emit(str(e))
            logger.error(f"Validation error: {e}")


class ValidationPanel(QWidget):
    """Panel for validation controls and results."""
    
    # Signals
    validation_requested = pyqtSignal(dict)
    
    def __init__(self, parent=None):
        """
        Initialize the validation panel.
        
        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        self.validation_result1 = None
        self.validation_result2 = None
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup UI components."""
        main_layout = QVBoxLayout()
        
        # Controls section
        controls_group = self._create_controls_group()
        main_layout.addWidget(controls_group)
        
        # Results tabs
        self.results_tabs = QTabWidget()
        
        # File 1 validation tab
        self.error_table1 = ValidationTableWidget()
        self.results_tabs.addTab(self.error_table1, "File 1 Errors")
        
        # File 2 validation tab
        self.error_table2 = ValidationTableWidget()
        self.results_tabs.addTab(self.error_table2, "File 2 Errors")
        
        # Summary tab
        self.summary_label = QLabel("No validation run yet")
        self.summary_label.setWordWrap(True)
        self.summary_label.setAlignment(Qt.AlignTop)
        
        summary_scroll = QScrollArea()
        summary_scroll.setWidget(self.summary_label)
        summary_scroll.setWidgetResizable(True)
        self.results_tabs.addTab(summary_scroll, "Summary")
        
        main_layout.addWidget(self.results_tabs)
        
        # Export buttons
        export_layout = QHBoxLayout()
        
        self.export_csv_button = QPushButton("Export as CSV")
        self.export_csv_button.clicked.connect(lambda: self._on_export_clicked("csv"))
        self.export_csv_button.setEnabled(False)
        export_layout.addWidget(self.export_csv_button)
        
        self.export_excel_button = QPushButton("Export as Excel")
        self.export_excel_button.clicked.connect(lambda: self._on_export_clicked("xlsx"))
        self.export_excel_button.setEnabled(False)
        export_layout.addWidget(self.export_excel_button)
        
        self.export_json_button = QPushButton("Export as JSON")
        self.export_json_button.clicked.connect(lambda: self._on_export_clicked("json"))
        self.export_json_button.setEnabled(False)
        export_layout.addWidget(self.export_json_button)
        
        main_layout.addLayout(export_layout)
        
        self.setLayout(main_layout)
    
    def _create_controls_group(self) -> QGroupBox:
        """Create validation controls group."""
        group = QGroupBox("Validation Options")
        layout = QVBoxLayout()
        
        # Validation checkboxes (in multiple rows)
        from src.config import DEFAULT_VALIDATIONS_ENABLED
        
        self.validation_checks = {}
        
        # File integrity
        integrity_layout = QHBoxLayout()
        integrity_layout.addWidget(QLabel("<b>File Integrity:</b>"))
        for check_name in ["format_check", "empty_check", "encoding_check"]:
            check = QCheckBox(check_name.replace("_", " ").title())
            check.setChecked(DEFAULT_VALIDATIONS_ENABLED.get(check_name, True))
            self.validation_checks[check_name] = check
            integrity_layout.addWidget(check)
        layout.addLayout(integrity_layout)
        
        # Structural
        struct_layout = QHBoxLayout()
        struct_layout.addWidget(QLabel("<b>Structural:</b>"))
        for check_name in ["header_consistency", "duplicate_headers"]:
            check = QCheckBox(check_name.replace("_", " ").title())
            check.setChecked(DEFAULT_VALIDATIONS_ENABLED.get(check_name, True))
            self.validation_checks[check_name] = check
            struct_layout.addWidget(check)
        layout.addLayout(struct_layout)
        
        # Data quality
        quality_layout = QHBoxLayout()
        quality_layout.addWidget(QLabel("<b>Data Quality:</b>"))
        for check_name in ["null_detection", "duplicate_rows", "whitespace"]:
            check = QCheckBox(check_name.replace("_", " ").title())
            check.setChecked(DEFAULT_VALIDATIONS_ENABLED.get(check_name, False))
            self.validation_checks[check_name] = check
            quality_layout.addWidget(check)
        layout.addLayout(quality_layout)
        
        # Run button
        button_layout = QHBoxLayout()
        self.run_button = QPushButton("Run Validation")
        self.run_button.clicked.connect(self._on_run_validation)
        button_layout.addWidget(self.run_button)
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        group.setLayout(layout)
        return group
    
    def _on_run_validation(self):
        """Handle run validation button click."""
        # Get enabled validations
        validations_to_run = {
            check_name: check.isChecked()
            for check_name, check in self.validation_checks.items()
        }
        
        # Emit signal to parent to run validation
        self.validation_requested.emit(validations_to_run)
        
        # Disable controls during validation
        self.run_button.setEnabled(False)
    
    def display_results(self, result1: ValidationResult, result2: ValidationResult):
        """
        Display validation results.
        
        Args:
            result1 (ValidationResult): Validation result for file 1
            result2 (ValidationResult): Validation result for file 2
        """
        self.validation_result1 = result1
        self.validation_result2 = result2
        
        # Update error tables
        self.error_table1.populate_errors(result1.errors)
        self.error_table2.populate_errors(result2.errors)
        
        # Update summary
        self._update_summary(result1, result2)
        
        # Enable export buttons
        self.export_csv_button.setEnabled(True)
        self.export_excel_button.setEnabled(True)
        self.export_json_button.setEnabled(True)
        
        # Re-enable run button
        self.run_button.setEnabled(True)
        
        logger.info(f"Validation displayed: {result1.error_count} + {result2.error_count} errors")
    
    def _update_summary(self, result1: ValidationResult, result2: ValidationResult):
        """Update summary display."""
        summary_text = f"""
<b>Validation Summary</b>
<hr>
<b>File 1: {result1.file_path}</b>
<ul>
<li><b>Status:</b> {'✓ VALID' if result1.is_valid else '✗ INVALID'}</li>
<li><b>Errors:</b> {result1.error_count}</li>
<li><b>Warnings:</b> {result1.warning_count}</li>
<li><b>Duration:</b> {result1.validation_duration_seconds:.2f} seconds</li>
</ul>

<b>Error Breakdown (File 1):</b>
<ul>
"""
        for error_type, count in sorted(result1.error_count_by_type.items()):
            summary_text += f"<li>{error_type}: {count}</li>"
        
        summary_text += f"""
</ul>

<b>File 2: {result2.file_path}</b>
<ul>
<li><b>Status:</b> {'✓ VALID' if result2.is_valid else '✗ INVALID'}</li>
<li><b>Errors:</b> {result2.error_count}</li>
<li><b>Warnings:</b> {result2.warning_count}</li>
<li><b>Duration:</b> {result2.validation_duration_seconds:.2f} seconds</li>
</ul>

<b>Error Breakdown (File 2):</b>
<ul>
"""
        for error_type, count in sorted(result2.error_count_by_type.items()):
            summary_text += f"<li>{error_type}: {count}</li>"
        
        summary_text += "</ul>"
        
        self.summary_label.setText(summary_text)
    
    def _on_export_clicked(self, format: str):
        """Handle export button click."""
        if not (self.validation_result1 and self.validation_result2):
            QMessageBox.warning(self, "No Results", "No validation results to export")
            return
        
        from PyQt5.QtWidgets import QFileDialog
        from src.utils.export_handler import ExportHandler
        
        file_ext = f".{format}"
        filter_str = f"{format.upper()} Files (*{file_ext})"
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            f"Export Validation Results",
            f"validation_results{file_ext}",
            filter_str
        )
        
        if file_path:
            try:
                success1 = ExportHandler.export_validation_result(
                    self.validation_result1, file_path.replace(file_ext, f"_file1{file_ext}"), format
                )
                success2 = ExportHandler.export_validation_result(
                    self.validation_result2, file_path.replace(file_ext, f"_file2{file_ext}"), format
                )
                
                if success1 and success2:
                    QMessageBox.information(
                        self, "Export Successful",
                        f"Results exported to:\n{file_path}"
                    )
                    logger.info(f"Exported validation results")
                else:
                    QMessageBox.warning(
                        self, "Export Failed",
                        "Failed to export results. Check logs for details."
                    )
            except Exception as e:
                QMessageBox.critical(
                    self, "Export Error",
                    f"Failed to export:\n{str(e)}"
                )
                logger.error(f"Export error: {e}")
    
    def clear_results(self):
        """Clear all results."""
        self.validation_result1 = None
        self.validation_result2 = None
        self.error_table1.clear()
        self.error_table2.clear()
        self.summary_label.setText("No validation run yet")
        self.export_csv_button.setEnabled(False)
        self.export_excel_button.setEnabled(False)
        self.export_json_button.setEnabled(False)
        self.run_button.setEnabled(True)
