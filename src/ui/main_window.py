"""
Main application window orchestrating all UI components.
"""

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QStatusBar, QMenuBar, QMenu, QAction, QMessageBox
)
from PyQt5.QtCore import Qt, QThread
from PyQt5.QtGui import QIcon
import logging

from src.core.comparison_engine import ComparisonEngine
from src.core.validation_engine import ValidationEngine
from src.core.data_models import ComparisonConfig
from src.ui.file_panel import FileSelectionPanel
from src.ui.comparison_panel import ComparisonPanel, ComparisonThread
from src.ui.validation_panel import ValidationPanel, ValidationThread
from src.utils.logger import get_logger

logger = get_logger(__name__)


class MainWindow(QMainWindow):
    """Main application window."""
    
    def __init__(self):
        """Initialize the main window."""
        super().__init__()
        self.setWindowTitle("File Comparison Tool - GPU Accelerated")
        self.setGeometry(100, 100, 1400, 900)
        
        # Initialize engines
        self.comparison_engine = ComparisonEngine()
        self.validation_engine = ValidationEngine()
        
        # Worker threads
        self.comparison_thread = None
        self.validation_thread = None
        
        # Setup UI
        self._setup_ui()
        self._setup_menus()
        
        logger.info("Main window initialized")
    
    def _setup_ui(self):
        """Setup main UI layout."""
        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout()
        
        # File selection panel
        self.file_panel = FileSelectionPanel()
        self.file_panel.files_ready.connect(self._on_files_ready)
        main_layout.addWidget(self.file_panel)
        
        # Tabs for comparison and validation
        tabs = QTabWidget()
        
        # Comparison tab
        self.comparison_panel = ComparisonPanel()
        self.comparison_panel.comparison_requested.connect(self._on_comparison_requested)
        tabs.addTab(self.comparison_panel, "Comparison")
        
        # Validation tab
        self.validation_panel = ValidationPanel()
        self.validation_panel.validation_requested.connect(self._on_validation_requested)
        tabs.addTab(self.validation_panel, "Validation")
        
        main_layout.addWidget(tabs)
        
        # Set layout
        central_widget.setLayout(main_layout)
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")
    
    def _setup_menus(self):
        """Setup menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("File")
        
        open_action = QAction("Open Files...", self)
        open_action.triggered.connect(self._on_open_files)
        file_menu.addAction(open_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Tools menu
        tools_menu = menubar.addMenu("Tools")
        
        gpu_info_action = QAction("GPU Information", self)
        gpu_info_action.triggered.connect(self._on_gpu_info)
        tools_menu.addAction(gpu_info_action)
        
        clear_action = QAction("Clear All", self)
        clear_action.triggered.connect(self._on_clear_all)
        tools_menu.addAction(clear_action)
        
        # Help menu
        help_menu = menubar.addMenu("Help")
        
        about_action = QAction("About", self)
        about_action.triggered.connect(self._on_about)
        help_menu.addAction(about_action)
    
    def _on_files_ready(self, file1, file2):
        """Handle files ready signal from file panel."""
        logger.info(f"Files ready: {file1.file_path} and {file2.file_path}")
        self.status_bar.showMessage(f"Files loaded: {len(file1.dataframe)} and {len(file2.dataframe)} rows")
    
    def _on_comparison_requested(self, config: ComparisonConfig):
        """Handle comparison requested."""
        file1, file2 = self.file_panel.get_files()
        
        if not (file1 and file2):
            QMessageBox.warning(self, "Missing Files", "Please load both files first")
            return
        
        logger.info(f"Comparison started with mode: {config.comparison_mode.value}")
        self.status_bar.showMessage("Running comparison...")
        
        # Update engine config
        self.comparison_engine.set_config(config)
        
        # Run in background thread
        self.comparison_thread = ComparisonThread(
            self.comparison_engine, file1, file2, config
        )
        self.comparison_thread.comparison_complete.connect(self._on_comparison_complete)
        self.comparison_thread.error_occurred.connect(self._on_comparison_error)
        self.comparison_thread.start()
    
    def _on_comparison_complete(self, result):
        """Handle comparison complete."""
        logger.info(f"Comparison complete: {result.total_differences} differences found")
        self.status_bar.showMessage(
            f"Comparison complete: {result.total_differences} differences in {result.comparison_duration_seconds:.2f}s"
        )
        
        self.comparison_panel.display_results(result)
        
        if self.comparison_thread:
            self.comparison_thread.quit()
    
    def _on_comparison_error(self, error_msg: str):
        """Handle comparison error."""
        logger.error(f"Comparison error: {error_msg}")
        self.status_bar.showMessage("Comparison failed")
        QMessageBox.critical(self, "Comparison Error", f"Comparison failed:\n{error_msg}")
        
        if self.comparison_thread:
            self.comparison_thread.quit()
    
    def _on_validation_requested(self, validations_to_run: dict):
        """Handle validation requested."""
        file1, file2 = self.file_panel.get_files()
        
        if not (file1 and file2):
            QMessageBox.warning(self, "Missing Files", "Please load both files first")
            return
        
        logger.info(f"Validation started with {sum(validations_to_run.values())} validations enabled")
        self.status_bar.showMessage("Running validation...")
        
        # Run in background thread
        self.validation_thread = ValidationThread(
            self.validation_engine, file1, file2, validations_to_run
        )
        self.validation_thread.validation_complete.connect(self._on_validation_complete)
        self.validation_thread.error_occurred.connect(self._on_validation_error)
        self.validation_thread.start()
    
    def _on_validation_complete(self, result1, result2):
        """Handle validation complete."""
        total_errors = result1.error_count + result2.error_count
        logger.info(f"Validation complete: {total_errors} errors found")
        self.status_bar.showMessage(
            f"Validation complete: {total_errors} total errors in {result1.validation_duration_seconds + result2.validation_duration_seconds:.2f}s"
        )
        
        self.validation_panel.display_results(result1, result2)
        
        if self.validation_thread:
            self.validation_thread.quit()
    
    def _on_validation_error(self, error_msg: str):
        """Handle validation error."""
        logger.error(f"Validation error: {error_msg}")
        self.status_bar.showMessage("Validation failed")
        QMessageBox.critical(self, "Validation Error", f"Validation failed:\n{error_msg}")
        
        if self.validation_thread:
            self.validation_thread.quit()
    
    def _on_open_files(self):
        """Handle open files menu action."""
        self.file_panel.findChild(type(None), "Browse Button")  # Placeholder
        logger.info("Open files action triggered")
    
    def _on_gpu_info(self):
        """Show GPU information."""
        from src.gpu import cuda_utils
        
        gpu_info = cuda_utils.get_gpu_info()
        
        if gpu_info.get("gpu_available"):
            info_text = f"""
GPU Information:
Device: {gpu_info.get('device_name', 'Unknown')}
Total Memory: {gpu_info.get('total_memory_mb', 0):.1f} MB
Available Memory: {gpu_info.get('available_memory_mb', 0):.1f} MB
Used Memory: {gpu_info.get('used_memory_mb', 0):.1f} MB
Compute Capability: {gpu_info.get('compute_capability', 'Unknown')}
"""
        else:
            info_text = "GPU not available. Using CPU-only mode."
        
        QMessageBox.information(self, "GPU Information", info_text)
    
    def _on_clear_all(self):
        """Clear all data."""
        self.file_panel._on_clear_clicked()
        self.comparison_panel.clear_results()
        self.validation_panel.clear_results()
        self.status_bar.showMessage("Cleared all data")
        logger.info("Cleared all data")
    
    def _on_about(self):
        """Show about dialog."""
        from src.config import APP_NAME, APP_VERSION
        
        about_text = f"""
<b>{APP_NAME}</b>
Version {APP_VERSION}

A GPU-accelerated file comparison tool built with PyQt5.

Features:
• Multiple comparison modes (cell-wise, row-wise, column-wise)
• CUDA GPU acceleration for large datasets
• Comprehensive data validation
• Multi-format export (CSV, Excel, JSON)

Built with PyQt5, Pandas, CuPy, and Numba
"""
        QMessageBox.about(self, "About", about_text)
    
    def closeEvent(self, event):
        """Handle window close event."""
        logger.info("Application closing")
        
        # Stop any running threads
        if self.comparison_thread and self.comparison_thread.isRunning():
            self.comparison_thread.quit()
            self.comparison_thread.wait()
        
        if self.validation_thread and self.validation_thread.isRunning():
            self.validation_thread.quit()
            self.validation_thread.wait()
        
        event.accept()
