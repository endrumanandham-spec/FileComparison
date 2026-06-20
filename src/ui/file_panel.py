"""
File selection panel for the UI.
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel, QLineEdit,
    QPushButton, QFileDialog, QMessageBox
)
from PyQt5.QtCore import Qt, pyqtSignal
import logging

from src.utils.file_loader import FileLoader
from src.core.data_models import FileData

logger = logging.getLogger(__name__)


class FileSelectionPanel(QWidget):
    """Panel for selecting and loading files."""
    
    # Signals
    file_selected = pyqtSignal(FileData, int)  # FileData, file_index (1 or 2)
    files_ready = pyqtSignal(FileData, FileData)  # Both files selected
    
    def __init__(self, parent=None):
        """
        Initialize the file selection panel.
        
        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        self.file1_data: FileData = None
        self.file2_data: FileData = None
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup UI components."""
        main_layout = QVBoxLayout()
        
        # File 1 section
        file1_group = self._create_file_selection_group("File 1", 1)
        main_layout.addWidget(file1_group)
        
        # File 2 section
        file2_group = self._create_file_selection_group("File 2", 2)
        main_layout.addWidget(file2_group)
        
        # Status and action buttons
        button_layout = QHBoxLayout()
        
        self.compare_button = QPushButton("Start Comparison")
        self.compare_button.setEnabled(False)
        self.compare_button.clicked.connect(self._on_compare_clicked)
        button_layout.addWidget(self.compare_button)
        
        self.clear_button = QPushButton("Clear All")
        self.clear_button.clicked.connect(self._on_clear_clicked)
        button_layout.addWidget(self.clear_button)
        
        main_layout.addLayout(button_layout)
        self.setLayout(main_layout)
    
    def _create_file_selection_group(self, title: str, file_index: int) -> QGroupBox:
        """
        Create a file selection group box.
        
        Args:
            title (str): Group title
            file_index (int): File index (1 or 2)
        
        Returns:
            QGroupBox: Group box widget
        """
        group = QGroupBox(title)
        layout = QVBoxLayout()
        
        # File path display
        path_layout = QHBoxLayout()
        path_label = QLabel("File Path:")
        file_input = QLineEdit()
        file_input.setReadOnly(True)
        file_input.setObjectName(f"file_path_{file_index}")
        path_layout.addWidget(path_label)
        path_layout.addWidget(file_input)
        layout.addLayout(path_layout)
        
        # File info display
        info_label = QLabel("No file selected")
        info_label.setObjectName(f"file_info_{file_index}")
        layout.addWidget(info_label)
        
        # Button layout
        button_layout = QHBoxLayout()
        
        browse_button = QPushButton("Browse...")
        browse_button.clicked.connect(lambda: self._on_browse_clicked(file_index))
        button_layout.addWidget(browse_button)
        
        from_recent = QPushButton("Recent...")
        from_recent.clicked.connect(lambda: self._on_recent_clicked(file_index))
        button_layout.addWidget(from_recent)
        
        layout.addLayout(button_layout)
        group.setLayout(layout)
        
        return group
    
    def _on_browse_clicked(self, file_index: int):
        """Handle browse button click."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            f"Select File {file_index}",
            "",
            "Supported Files (*.csv *.xlsx *.xls);;CSV Files (*.csv);;Excel Files (*.xlsx *.xls);;All Files (*)"
        )
        
        if file_path:
            self._load_file(file_path, file_index)
    
    def _on_recent_clicked(self, file_index: int):
        """Handle recent files button click."""
        # TODO: Implement recent files list
        QMessageBox.information(self, "Recent Files", "Recent files feature coming soon!")
    
    def _load_file(self, file_path: str, file_index: int):
        """
        Load a file.
        
        Args:
            file_path (str): Path to file
            file_index (int): File index (1 or 2)
        """
        try:
            # Validate file
            is_valid, error_msg = FileLoader.validate_file_can_load(file_path)
            if not is_valid:
                QMessageBox.critical(self, "Invalid File", f"Cannot load file:\n{error_msg}")
                return
            
            # Load file
            self.statusChanged.emit(f"Loading {file_path}...")
            file_data = FileLoader.load_file(file_path)
            
            # Update UI
            if file_index == 1:
                self.file1_data = file_data
            else:
                self.file2_data = file_data
            
            self._update_file_display(file_index, file_data)
            self._check_both_files_loaded()
            
            logger.info(f"Loaded file {file_index}: {file_path}")
            self.file_selected.emit(file_data, file_index)
            
        except Exception as e:
            QMessageBox.critical(self, "Load Error", f"Failed to load file:\n{str(e)}")
            logger.error(f"Failed to load file: {e}")
    
    def _update_file_display(self, file_index: int, file_data: FileData):
        """Update file display in UI."""
        path_input = self.findChild(QLineEdit, f"file_path_{file_index}")
        info_label = self.findChild(QLabel, f"file_info_{file_index}")
        
        if path_input:
            path_input.setText(file_data.file_path)
        
        if info_label:
            info_text = (
                f"{file_data.row_count} rows × {file_data.column_count} columns | "
                f"Format: {file_data.file_format} | "
                f"Encoding: {file_data.encoding}"
            )
            info_label.setText(info_text)
    
    def _check_both_files_loaded(self):
        """Check if both files are loaded and enable compare button."""
        if self.file1_data and self.file2_data:
            self.compare_button.setEnabled(True)
            self.files_ready.emit(self.file1_data, self.file2_data)
        else:
            self.compare_button.setEnabled(False)
    
    def _on_compare_clicked(self):
        """Handle compare button click."""
        if self.file1_data and self.file2_data:
            self.files_ready.emit(self.file1_data, self.file2_data)
    
    def _on_clear_clicked(self):
        """Handle clear button click."""
        self.file1_data = None
        self.file2_data = None
        
        self.findChild(QLineEdit, "file_path_1").setText("")
        self.findChild(QLabel, "file_info_1").setText("No file selected")
        
        self.findChild(QLineEdit, "file_path_2").setText("")
        self.findChild(QLabel, "file_info_2").setText("No file selected")
        
        self.compare_button.setEnabled(False)
        logger.info("Cleared all file selections")
    
    def get_files(self) -> tuple:
        """Get loaded files."""
        return (self.file1_data, self.file2_data)
    
    def set_status(self, message: str):
        """Set status message (for parent to implement)."""
        self.statusChanged.emit(message)
    
    # Signal to emit status changes
    statusChanged = pyqtSignal(str)
