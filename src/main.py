"""
Main entry point for the File Comparison Tool application.
"""

import sys
import logging
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

# Setup logging before importing main window
from src.utils.logger import setup_logging
setup_logging()

from src.ui.main_window import MainWindow
from src.config import APP_NAME, APP_VERSION, WINDOW_WIDTH, WINDOW_HEIGHT

logger = logging.getLogger(__name__)


def main():
    """Main application entry point."""
    logger.info(f"Starting {APP_NAME} v{APP_VERSION}")
    
    # Create Qt application
    app = QApplication(sys.argv)
    
    # Set application properties
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    
    # Create and show main window
    try:
        window = MainWindow()
        window.show()
        
        logger.info("Application window shown")
        
        # Run application
        exit_code = app.exec_()
        
        logger.info(f"Application exiting with code {exit_code}")
        sys.exit(exit_code)
        
    except Exception as e:
        logger.error(f"Failed to start application: {e}", exc_info=True)
        print(f"Error: Failed to start application\n{e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
