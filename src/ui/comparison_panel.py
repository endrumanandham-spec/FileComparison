"""
Comparison panel for displaying comparison results and controls.
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel, QComboBox,
    QCheckBox, QPushButton, QTabWidget, QProgressBar, QMessageBox
)
from PyQt5.QtCore import Qt, pyqtSignal, QThread
import logging

from src.core.data_models import ComparisonMode, ComparisonConfig, DiffResult
from src.ui.table_views import DiffTableWidget

logger = logging.getLogger(__name__)


class ComparisonThread(QThread):
    """Worker thread for running comparison in background."""
    
    progress_updated = pyqtSignal(int)
    comparison_complete = pyqtSignal(DiffResult)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, engine, file1, file2, config):
        """
        Initialize comparison thread.
        
        Args:
            engine: Comparison engine
            file1: First file data
            file2: Second file data
            config: Comparison config
        """
        super().__init__()
        self.engine = engine
        self.file1 = file1
        self.file2 = file2
        self.config = config
    
    def run(self):
        """Run comparison."""
        try:
            self.progress_updated.emit(0)
            result = self.engine.compare(self.file1, self.file2)
            self.comparison_complete.emit(result)
        except Exception as e:
            self.error_occurred.emit(str(e))
            logger.error(f"Comparison error: {e}")


class ComparisonPanel(QWidget):
    """Panel for comparison controls and results."""
    
    # Signals
    comparison_requested = pyqtSignal(ComparisonConfig)
    
    def __init__(self, parent=None):
        """
        Initialize the comparison panel.
        
        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        self.comparison_result = None
        self.comparison_thread = None
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup UI components."""
        main_layout = QVBoxLayout()
        
        # Controls section
        controls_group = self._create_controls_group()
        main_layout.addWidget(controls_group)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)
        
        # Results tabs
        self.results_tabs = QTabWidget()
        
        # Differences tab
        self.diff_table = DiffTableWidget()
        self.results_tabs.addTab(self.diff_table, "Differences")
        
        # Summary tab
        self.summary_label = QLabel("No comparison run yet")
        self.summary_label.setWordWrap(True)
        self.results_tabs.addTab(self.summary_label, "Summary")
        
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
        """Create comparison controls group."""
        group = QGroupBox("Comparison Options")
        layout = QVBoxLayout()
        
        # Comparison mode
        mode_layout = QHBoxLayout()
        mode_label = QLabel("Comparison Mode:")
        self.mode_combo = QComboBox()
        self.mode_combo.addItems([
            "Cell-wise (compare every cell)",
            "Row-wise (find matching rows)",
            "Column-wise (find matching columns)"
        ])
        self.mode_combo.setCurrentIndex(0)
        mode_layout.addWidget(mode_label)
        mode_layout.addWidget(self.mode_combo)
        mode_layout.addStretch()
        layout.addLayout(mode_layout)
        
        # Options checkboxes
        options_layout = QHBoxLayout()
        
        self.case_sensitive_check = QCheckBox("Case Sensitive")
        self.case_sensitive_check.setChecked(True)
        options_layout.addWidget(self.case_sensitive_check)
        
        self.ignore_whitespace_check = QCheckBox("Ignore Whitespace")
        self.ignore_whitespace_check.setChecked(False)
        options_layout.addWidget(self.ignore_whitespace_check)
        
        self.include_headers_check = QCheckBox("Include Headers")
        self.include_headers_check.setChecked(True)
        options_layout.addWidget(self.include_headers_check)
        
        self.use_gpu_check = QCheckBox("Use GPU")
        self.use_gpu_check.setChecked(True)
        options_layout.addWidget(self.use_gpu_check)
        
        options_layout.addStretch()
        layout.addLayout(options_layout)
        
        # Run button
        button_layout = QHBoxLayout()
        self.run_button = QPushButton("Run Comparison")
        self.run_button.clicked.connect(self._on_run_comparison)
        button_layout.addWidget(self.run_button)
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        group.setLayout(layout)
        return group
    
    def _on_run_comparison(self):
        """Handle run comparison button click."""
        # Get configuration
        mode_index = self.mode_combo.currentIndex()
        modes = [ComparisonMode.CELL_WISE, ComparisonMode.ROW_WISE, ComparisonMode.COLUMN_WISE]
        
        config = ComparisonConfig(
            comparison_mode=modes[mode_index],
            case_sensitive=self.case_sensitive_check.isChecked(),
            ignore_whitespace=self.ignore_whitespace_check.isChecked(),
            include_headers=self.include_headers_check.isChecked(),
            use_gpu=self.use_gpu_check.isChecked()
        )
        
        # Emit signal to parent to run comparison
        self.comparison_requested.emit(config)
        
        # Disable controls during comparison
        self.run_button.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
    
    def display_results(self, result: DiffResult):
        """
        Display comparison results.
        
        Args:
            result (DiffResult): Comparison result
        """
        self.comparison_result = result
        
        # Update differences table
        self.diff_table.populate_differences(result.differences)
        
        # Update summary
        self._update_summary(result)
        
        # Enable export buttons
        self.export_csv_button.setEnabled(True)
        self.export_excel_button.setEnabled(True)
        self.export_json_button.setEnabled(True)
        
        # Re-enable run button
        self.run_button.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        logger.info(f"Results displayed: {result.total_differences} differences found")
    
    def _update_summary(self, result: DiffResult):
        """Update summary display."""
        summary_text = f"""
<b>Comparison Summary</b>
<hr>
<b>File 1:</b> {result.file1_path}
<b>File 2:</b> {result.file2_path}
<hr>
<b>Mode:</b> {result.comparison_mode.value}
<b>Total Differences:</b> {result.total_differences}
<b>Duration:</b> {result.comparison_duration_seconds:.2f} seconds
<b>GPU Used:</b> {'Yes' if result.used_gpu else 'No'}
<b>GPU Memory:</b> {result.gpu_memory_used_mb:.1f} MB
<hr>
<b>Breakdown by Type:</b>
"""
        for diff_type, count in sorted(result.summary.items()):
            summary_text += f"<li>{diff_type}: {count}</li>"
        
        self.summary_label.setText(summary_text)
    
    def _on_export_clicked(self, format: str):
        """Handle export button click."""
        if not self.comparison_result:
            QMessageBox.warning(self, "No Results", "No comparison results to export")
            return
        
        from PyQt5.QtWidgets import QFileDialog
        from src.utils.export_handler import ExportHandler
        
        file_ext = f".{format}"
        filter_str = f"{format.upper()} Files (*{file_ext})"
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            f"Export Comparison Results",
            f"comparison_results{file_ext}",
            filter_str
        )
        
        if file_path:
            try:
                success = ExportHandler.export_diff_result(
                    self.comparison_result, file_path, format
                )
                if success:
                    QMessageBox.information(
                        self, "Export Successful",
                        f"Results exported to:\n{file_path}"
                    )
                    logger.info(f"Exported results to {file_path}")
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
        self.comparison_result = None
        self.diff_table.clear()
        self.summary_label.setText("No comparison run yet")
        self.export_csv_button.setEnabled(False)
        self.export_excel_button.setEnabled(False)
        self.export_json_button.setEnabled(False)
        self.run_button.setEnabled(True)
        self.progress_bar.setVisible(False)
