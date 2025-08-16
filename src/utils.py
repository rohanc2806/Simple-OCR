"""
Utility functions for the OCR Translation application
"""
import os
import json
import datetime
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
import tkinter as tk
from tkinter import messagebox
from config import OUTPUT_DIR, RESOURCES_DIR

class FileManager:
    """Handle file operations for the application"""
    
    @staticmethod
    def save_text_to_file(text: str, filename: str = None) -> str:
        """
        Save text to a file in the output directory
        
        Args:
            text: Text content to save
            filename: Optional filename (auto-generated if not provided)
            
        Returns:
            Path to the saved file
        """
        try:
            if not filename:
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"ocr_result_{timestamp}.txt"
            
            filepath = OUTPUT_DIR / filename
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(text)
                
            return str(filepath)
            
        except Exception as e:
            raise Exception(f"Error saving file: {str(e)}")

    @staticmethod
    def save_translation_result(result_data: Dict[Any, Any], filename: str = None) -> str:
        """
        Save complete translation result as JSON
        
        Args:
            result_data: Dictionary containing translation results
            filename: Optional filename
            
        Returns:
            Path to the saved file
        """
        try:
            if not filename:
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"translation_result_{timestamp}.json"
            
            filepath = OUTPUT_DIR / filename
            
            # Ensure all data is serializable
            serializable_data = {
                'timestamp': datetime.datetime.now().isoformat(),
                'original_text': result_data.get('original_text', ''),
                'translated_text': result_data.get('translated_text', ''),
                'source_language': result_data.get('source_language', ''),
                'target_language': result_data.get('target_language', ''),
                'ocr_confidence': result_data.get('ocr_confidence', 0),
                'image_path': result_data.get('image_path', '')
            }
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(serializable_data, f, indent=2, ensure_ascii=False)
                
            return str(filepath)
            
        except Exception as e:
            raise Exception(f"Error saving translation result: {str(e)}")

    @staticmethod
    def load_languages_config() -> Dict[str, str]:
        """Load language configuration from JSON file"""
        try:
            config_path = RESOURCES_DIR / "languages.json"
            
            if config_path.exists():
                with open(config_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                # Create default config if it doesn't exist
                from config import LANGUAGES
                with open(config_path, 'w', encoding='utf-8') as f:
                    json.dump(LANGUAGES, f, indent=2, ensure_ascii=False)
                return LANGUAGES
                
        except Exception as e:
            print(f"Error loading languages config: {e}")
            from config import LANGUAGES
            return LANGUAGES


class ValidationUtils:
    """Utility functions for data validation"""
    
    @staticmethod
    def validate_image_file(filepath: str) -> bool:
        """Validate if file is a supported image format"""
        if not filepath or not os.path.exists(filepath):
            return False
            
        valid_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.tif'}
        file_extension = Path(filepath).suffix.lower()
        
        return file_extension in valid_extensions

    @staticmethod
    def validate_text_input(text: str, max_length: int = 5000) -> Tuple[bool, str]:
        """
        Validate text input for processing
        
        Args:
            text: Text to validate
            max_length: Maximum allowed length
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not text or not text.strip():
            return False, "Text is empty or contains only whitespace"
        
        if len(text) > max_length:
            return False, f"Text exceeds maximum length of {max_length} characters"
        
        return True, ""


class UIHelpers:
    """Helper functions for UI operations"""
    
    @staticmethod
    def center_window(window: tk.Toplevel, width: int = 400, height: int = 300):
        """Center a window on the screen"""
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        
        window.geometry(f"{width}x{height}+{x}+{y}")

    @staticmethod
    def show_info_dialog(title: str, message: str, parent: tk.Widget = None):
        """Show information dialog"""
        if parent:
            messagebox.showinfo(title, message, parent=parent)
        else:
            messagebox.showinfo(title, message)

    @staticmethod
    def show_error_dialog(title: str, message: str, parent: tk.Widget = None):
        """Show error dialog"""
        if parent:
            messagebox.showerror(title, message, parent=parent)
        else:
            messagebox.showerror(title, message)

    @staticmethod
    def show_warning_dialog(title: str, message: str, parent: tk.Widget = None):
        """Show warning dialog"""
        if parent:
            messagebox.showwarning(title, message, parent=parent)
        else:
            messagebox.showwarning(title, message)

    @staticmethod
    def ask_yes_no(title: str, message: str, parent: tk.Widget = None) -> bool:
        """Ask yes/no question"""
        if parent:
            return messagebox.askyesno(title, message, parent=parent)
        else:
            return messagebox.askyesno(title, message)


class TextProcessor:
    """Text processing utilities"""
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Clean and normalize text for better processing"""
        if not text:
            return ""
        
        # Remove excessive whitespace
        cleaned = ' '.join(text.split())
        
        # Remove special characters that might interfere with translation
        # (keep basic punctuation)
        import re
        cleaned = re.sub(r'[^\w\s.,!?;:()\-]', '', cleaned)
        
        return cleaned.strip()

    @staticmethod
    def split_long_text(text: str, max_chunk_size: int = 4000) -> list:
        """Split long text into smaller chunks for processing"""
        if len(text) <= max_chunk_size:
            return [text]
        
        chunks = []
        words = text.split()
        current_chunk = []
        current_length = 0
        
        for word in words:
            word_length = len(word) + 1  # +1 for space
            
            if current_length + word_length > max_chunk_size and current_chunk:
                chunks.append(' '.join(current_chunk))
                current_chunk = [word]
                current_length = word_length
            else:
                current_chunk.append(word)
                current_length += word_length
        
        if current_chunk:
            chunks.append(' '.join(current_chunk))
        
        return chunks

    @staticmethod
    def format_text_for_display(text: str, max_line_length: int = 80) -> str:
        """Format text for better display in GUI"""
        if not text:
            return ""
        
        import textwrap
        return '\n'.join(textwrap.fill(line, max_line_length) 
                        for line in text.split('\n'))
