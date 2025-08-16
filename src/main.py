"""
Main entry point for OCR Translator Application
Run this file to start the application
"""
import sys
import os
from pathlib import Path

# Add src directory to Python path
current_dir = Path(__file__).parent
src_dir = current_dir / "src"
if src_dir.exists():
    sys.path.insert(0, str(src_dir))

try:
    from gui import main
    
    if __name__ == "__main__":
        print("Starting OCR Translator Application...")
        main()
        
except ImportError as e:
    print(f"Error importing modules: {e}")
    print("Make sure all required packages are installed.")
    print("Run: conda activate ocr_translate")
    sys.exit(1)
    
except Exception as e:
    print(f"Application error: {e}")
    sys.exit(1)
