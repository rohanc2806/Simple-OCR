"""
Main GUI module for OCR Translation Application
Creates the user interface using Tkinter
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from tkinter import font as tkFont
from PIL import Image, ImageTk
import threading
from pathlib import Path
import webbrowser
from typing import Optional

from config import *
# from ocr_engine import OCREngine
# from updated_ocr_engine import OCREngine
from balanced_ocr_engine import AdaptiveOCREngine
from translator import TranslationEngine
from utils import FileManager, ValidationUtils, UIHelpers, TextProcessor

class OCRTranslatorGUI:
    def __init__(self):
        """Initialize the main application window"""
        self.root = tk.Tk()
        self.setup_window()
        self.setup_variables()
        self.setup_engines()
        self.create_widgets()
        self.setup_layout()
        
    def setup_window(self):
        """Configure main window properties"""
        self.root.title(APP_NAME)
        self.root.geometry(WINDOW_SIZE)
        self.root.minsize(800, 600)
        
        # Set application icon (if available)
        try:
            icon_path = RESOURCES_DIR / "icon.ico"
            if icon_path.exists():
                self.root.iconbitmap(str(icon_path))
        except:
            pass
        
        # Configure window closing behavior
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
    def setup_variables(self):
        """Initialize tkinter variables"""
        self.selected_image_path = tk.StringVar()
        self.source_language = tk.StringVar(value=DEFAULT_SOURCE_LANG)
        self.target_language = tk.StringVar(value=DEFAULT_TARGET_LANG)
        self.ocr_confidence = tk.DoubleVar()
        self.processing_status = tk.StringVar(value="Ready")
        
        # Processing states
        self.is_processing = False
        self.current_image = None
        self.current_results = {}
        
    def setup_engines(self):
        """Initialize OCR and translation engines"""
        try:
            # self.ocr_engine = OCREngine()
            # self.updated_ocr_engine = OCREngine()
            self.balanced_ocr_engine = AdaptiveOCREngine()
            self.translator = TranslationEngine()
            self.processing_status.set("Engines initialized successfully")
        except Exception as e:
            messagebox.showerror("Initialization Error", 
                               f"Failed to initialize engines: {str(e)}")
            
    def create_widgets(self):
        """Create all GUI widgets"""
        self.create_menu()
        self.create_toolbar()
        self.create_main_frame()
        self.create_image_frame()
        self.create_controls_frame()
        self.create_results_frame()
        self.create_status_bar()
        
    def create_menu(self):
        """Create application menu bar"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Open Image...", command=self.select_image, 
                             accelerator="Ctrl+O")
        file_menu.add_separator()
        file_menu.add_command(label="Save Original Text...", command=self.save_original_text)
        file_menu.add_command(label="Save Translated Text...", command=self.save_translated_text)
        file_menu.add_command(label="Save All Results...", command=self.save_all_results)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_closing)
        
        # Edit menu
        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Edit", menu=edit_menu)
        edit_menu.add_command(label="Copy Original", command=self.copy_original_text)
        edit_menu.add_command(label="Copy Translation", command=self.copy_translated_text)
        edit_menu.add_separator()
        edit_menu.add_command(label="Clear Results", command=self.clear_results)
        
        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label="Language Detection", command=self.detect_language)
        tools_menu.add_command(label="OCR Settings...", command=self.show_ocr_settings)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self.show_about)
        help_menu.add_command(label="User Guide", command=self.show_help)
        
        # Keyboard shortcuts
        self.root.bind('<Control-o>', lambda e: self.select_image())
        self.root.bind('<Control-s>', lambda e: self.save_all_results())
        
    def create_toolbar(self):
        """Create application toolbar"""
        toolbar_frame = tk.Frame(self.root, relief=tk.RAISED, bd=1)
        toolbar_frame.pack(side=tk.TOP, fill=tk.X)
        
        # Toolbar buttons
        btn_font = tkFont.Font(size=9)
        
        self.btn_select_image = tk.Button(toolbar_frame, text="📁 Select Image", 
                                         command=self.select_image, font=btn_font)
        self.btn_select_image.pack(side=tk.LEFT, padx=2, pady=2)
        
        self.btn_process = tk.Button(toolbar_frame, text="🔄 Process", 
                                    command=self.process_image, font=btn_font,
                                    state=tk.DISABLED)
        self.btn_process.pack(side=tk.LEFT, padx=2, pady=2)
        
        self.btn_clear = tk.Button(toolbar_frame, text="🗑️ Clear", 
                                  command=self.clear_results, font=btn_font)
        self.btn_clear.pack(side=tk.LEFT, padx=2, pady=2)
        
        # Separator
        separator = tk.Frame(toolbar_frame, width=2, bg='gray', relief=tk.SUNKEN)
        separator.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=2)
        
        self.btn_save = tk.Button(toolbar_frame, text="💾 Save Results", 
                                 command=self.save_all_results, font=btn_font,
                                 state=tk.DISABLED)
        self.btn_save.pack(side=tk.LEFT, padx=2, pady=2)
        
    def create_main_frame(self):
        """Create main container frame"""
        self.main_frame = tk.Frame(self.root)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Configure grid weights
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(1, weight=2)
        self.main_frame.grid_rowconfigure(0, weight=1)
        
    def create_image_frame(self):
        """Create frame for image display and controls"""
        self.image_frame = tk.LabelFrame(self.main_frame, text="Image", 
                                        font=tkFont.Font(weight="bold"))
        self.image_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        
        # Image display
        self.image_label = tk.Label(self.image_frame, text="No image selected", 
                                   bg="white", relief=tk.SUNKEN, bd=2,
                                   width=40, height=20)
        self.image_label.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Image info frame
        info_frame = tk.Frame(self.image_frame)
        info_frame.pack(fill=tk.X, padx=5, pady=5)
        
        tk.Label(info_frame, text="File:").grid(row=0, column=0, sticky="w")
        self.lbl_filename = tk.Label(info_frame, text="", fg="blue")
        self.lbl_filename.grid(row=0, column=1, sticky="w", padx=(5, 0))
        
        tk.Label(info_frame, text="OCR Confidence:").grid(row=1, column=0, sticky="w")
        self.lbl_confidence = tk.Label(info_frame, text="")
        self.lbl_confidence.grid(row=1, column=1, sticky="w", padx=(5, 0))
        
    def create_controls_frame(self):
        """Create language selection and processing controls"""
        controls_frame = tk.LabelFrame(self.main_frame, text="Translation Settings", 
                                      font=tkFont.Font(weight="bold"))
        controls_frame.grid(row=1, column=0, sticky="ew", padx=(0, 5), pady=(5, 0))
        
        # Source language
        tk.Label(controls_frame, text="From:").grid(row=0, column=0, sticky="w", 
                                                   padx=5, pady=2)
        self.combo_source = ttk.Combobox(controls_frame, textvariable=self.source_language,
                                        state="readonly", width=15)
        self.combo_source.grid(row=0, column=1, padx=5, pady=2, sticky="ew")
        
        # Target language
        tk.Label(controls_frame, text="To:").grid(row=1, column=0, sticky="w", 
                                                 padx=5, pady=2)
        self.combo_target = ttk.Combobox(controls_frame, textvariable=self.target_language,
                                        state="readonly", width=15)
        self.combo_target.grid(row=1, column=1, padx=5, pady=2, sticky="ew")
        
        # Populate language comboboxes
        self.populate_language_combos()
        
        # Configure grid weights
        controls_frame.grid_columnconfigure(1, weight=1)
        
    def create_results_frame(self):
        """Create frame for displaying OCR and translation results"""
        self.results_frame = tk.LabelFrame(self.main_frame, text="Results", 
                                          font=tkFont.Font(weight="bold"))
        self.results_frame.grid(row=0, column=1, rowspan=2, sticky="nsew", 
                               padx=(5, 0))
        
        # Create notebook for tabbed interface
        self.notebook = ttk.Notebook(self.results_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Original text tab
        self.original_frame = tk.Frame(self.notebook)
        self.notebook.add(self.original_frame, text="Original Text")
        
        self.text_original = scrolledtext.ScrolledText(self.original_frame, 
                                                      wrap=tk.WORD, font=('Arial', 11))
        self.text_original.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Translated text tab
        self.translated_frame = tk.Frame(self.notebook)
        self.notebook.add(self.translated_frame, text="Translation")
        
        self.text_translated = scrolledtext.ScrolledText(self.translated_frame, 
                                                        wrap=tk.WORD, font=('Arial', 11))
        self.text_translated.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Results info tab
        self.info_frame = tk.Frame(self.notebook)
        self.notebook.add(self.info_frame, text="Details")
        
        self.text_info = scrolledtext.ScrolledText(self.info_frame, wrap=tk.WORD, 
                                                  font=('Courier', 9))
        self.text_info.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
    def create_status_bar(self):
        """Create status bar at bottom of window"""
        self.status_frame = tk.Frame(self.root, relief=tk.SUNKEN, bd=1)
        self.status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.status_label = tk.Label(self.status_frame, textvariable=self.processing_status,
                                    anchor=tk.W)
        self.status_label.pack(side=tk.LEFT, padx=5, pady=2)
        
        # Progress bar
        self.progress_bar = ttk.Progressbar(self.status_frame, mode='indeterminate')
        self.progress_bar.pack(side=tk.RIGHT, padx=5, pady=2)
        
    def setup_layout(self):
        """Final layout configuration"""
        pass  # Layout is already configured in create methods
        
    def populate_language_combos(self):
        """Populate language selection comboboxes"""
        try:
            languages = self.translator.get_supported_languages()
            
            # Create list of language display names with codes
            lang_options = ['auto (Auto-detect)'] + [f"{name} ({code})" 
                           for code, name in sorted(languages.items())]
            
            self.combo_source['values'] = lang_options
            self.combo_source.set('auto (Auto-detect)')
            
            # Target language excludes auto-detect
            target_options = [f"{name} ({code})" 
                             for code, name in sorted(languages.items())]
            self.combo_target['values'] = target_options
            self.combo_target.set('English (en)')
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load languages: {str(e)}")
            
    def select_image(self):
        """Handle image file selection"""
        file_path = filedialog.askopenfilename(
            title="Select Image File",
            filetypes=SUPPORTED_IMAGE_FORMATS
        )
        
        if file_path:
            if ValidationUtils.validate_image_file(file_path):
                self.selected_image_path.set(file_path)
                self.load_and_display_image(file_path)
                self.btn_process.config(state=tk.NORMAL)
                self.processing_status.set(f"Image loaded: {Path(file_path).name}")
            else:
                messagebox.showerror("Invalid File", 
                                   "Please select a valid image file.")
                
    def load_and_display_image(self, file_path):
        """Load and display selected image"""
        try:
            # Open and resize image for display
            image = Image.open(file_path)
            
            # Calculate display size (maintain aspect ratio)
            display_width = 400
            display_height = 300
            
            image_width, image_height = image.size
            ratio = min(display_width / image_width, display_height / image_height)
            new_size = (int(image_width * ratio), int(image_height * ratio))
            
            display_image = image.resize(new_size, Image.Resampling.LANCZOS)
            self.current_image = ImageTk.PhotoImage(display_image)
            
            # Update image label
            self.image_label.config(image=self.current_image, text="")
            
            # Update file info
            filename = Path(file_path).name
            self.lbl_filename.config(text=filename)
            self.lbl_confidence.config(text="")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load image: {str(e)}")
            
    def process_image(self):
        """Process selected image (OCR + Translation)"""
        if not self.selected_image_path.get():
            messagebox.showwarning("No Image", "Please select an image first.")
            return
            
        if self.is_processing:
            return
            
        # Start processing in separate thread to avoid GUI freeze
        self.start_processing()
        threading.Thread(target=self._process_image_thread, daemon=True).start()
        
    def _process_image_thread(self):
        """Background thread for image processing"""
        try:
            image_path = self.selected_image_path.get()
            
            # Update status
            self.root.after(0, lambda: self.processing_status.set("Extracting text..."))
            
            # Perform OCR
            # original_text, confidence = self.ocr_engine.extract_text(image_path)
            # original_text, confidence = self.updated_ocr_engine.extract_text(image_path)
            original_text, confidence = self.balanced_ocr_engine.extract_text_with_fallback(image_path)
            
            if not original_text.strip():
                self.root.after(0, lambda: self.show_no_text_error())
                return
                
            # Update confidence display
            self.root.after(0, lambda: self.lbl_confidence.config(
                text=f"{confidence:.1f}%",
                fg="green" if confidence > 70 else "orange" if confidence > 40 else "red"
            ))
            
            # Get language codes from selections
            source_code = self.extract_language_code(self.source_language.get())
            target_code = self.extract_language_code(self.target_language.get())
            
            # Update status
            self.root.after(0, lambda: self.processing_status.set("Translating text..."))
            
            # Perform translation
            translated_text, translation_info = self.translator.translate_text(
                original_text, target_code, source_code
            )
            
            # Store results
            self.current_results = {
                'image_path': image_path,
                'original_text': original_text,
                'translated_text': translated_text,
                'translation_info': translation_info,
                'ocr_confidence': confidence
            }
            
            # Update GUI in main thread
            self.root.after(0, self.display_results)
            
        except Exception as e:
            self.root.after(0, lambda: self.show_processing_error(str(e)))
        finally:
            self.root.after(0, self.finish_processing)
            
    def start_processing(self):
        """Start processing state"""
        self.is_processing = True
        self.progress_bar.start()
        self.btn_process.config(state=tk.DISABLED, text="Processing...")
        
    def finish_processing(self):
        """Finish processing state"""
        self.is_processing = False
        self.progress_bar.stop()
        self.btn_process.config(state=tk.NORMAL, text="🔄 Process")
        self.btn_save.config(state=tk.NORMAL)
        self.processing_status.set("Processing completed")
        
    def display_results(self):
        """Display processing results in GUI"""
        if not self.current_results:
            return
            
        # Display original text
        self.text_original.delete(1.0, tk.END)
        self.text_original.insert(1.0, self.current_results['original_text'])
        
        # Display translated text
        self.text_translated.delete(1.0, tk.END)
        self.text_translated.insert(1.0, self.current_results['translated_text'])
        
        # Display detailed information
        self.display_detailed_info()
        
        # Switch to results tab
        self.notebook.select(0)
        
    def display_detailed_info(self):
        """Display detailed processing information"""
        info = self.current_results.get('translation_info', {})
        
        details = f"""OCR Processing Results:
========================
Confidence Score: {self.current_results.get('ocr_confidence', 0):.1f}%
Characters Extracted: {len(self.current_results.get('original_text', ''))}

Translation Details:
===================
Source Language: {info.get('source_language_name', 'Unknown')} ({info.get('source_language', '')})
Target Language: {info.get('target_language_name', 'Unknown')} ({info.get('target_language', '')})
Translation Method: Google Translate

Image Information:
=================
File Path: {self.current_results.get('image_path', '')}
File Name: {Path(self.current_results.get('image_path', '')).name}
"""
        
        self.text_info.delete(1.0, tk.END)
        self.text_info.insert(1.0, details)
        
    def extract_language_code(self, selection: str) -> str:
        """Extract language code from combobox selection"""
        if selection.startswith('auto'):
            return 'auto'
        
        # Extract code from "Language Name (code)" format
        if '(' in selection and ')' in selection:
            return selection.split('(')[-1].split(')')[0]
        
        return selection
        
    def show_no_text_error(self):
        """Show error when no text is detected"""
        messagebox.showwarning("No Text Detected", 
                             "No text was detected in the image. "
                             "Please try with a clearer image or check OCR settings.")
        
    def show_processing_error(self, error_msg: str):
        """Show processing error"""
        messagebox.showerror("Processing Error", 
                           f"An error occurred during processing:\n\n{error_msg}")
        
    def copy_original_text(self):
        """Copy original text to clipboard"""
        if self.current_results and 'original_text' in self.current_results:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.current_results['original_text'])
            self.processing_status.set("Original text copied to clipboard")
            
    def copy_translated_text(self):
        """Copy translated text to clipboard"""
        if self.current_results and 'translated_text' in self.current_results:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.current_results['translated_text'])
            self.processing_status.set("Translated text copied to clipboard")
            
    def save_original_text(self):
        """Save original text to file"""
        if not self.current_results or 'original_text' not in self.current_results:
            messagebox.showwarning("No Data", "No original text to save.")
            return
            
        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            
            if filename:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(self.current_results['original_text'])
                self.processing_status.set(f"Original text saved to {Path(filename).name}")
                
        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save file: {str(e)}")
            
    def save_translated_text(self):
        """Save translated text to file"""
        if not self.current_results or 'translated_text' not in self.current_results:
            messagebox.showwarning("No Data", "No translated text to save.")
            return
            
        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            
            if filename:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(self.current_results['translated_text'])
                self.processing_status.set(f"Translated text saved to {Path(filename).name}")
                
        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save file: {str(e)}")
            
    def save_all_results(self):
        """Save complete results to JSON file"""
        if not self.current_results:
            messagebox.showwarning("No Data", "No results to save.")
            return
            
        try:
            filepath = FileManager.save_translation_result(self.current_results)
            self.processing_status.set(f"Results saved to {Path(filepath).name}")
            
        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save results: {str(e)}")
            
    def clear_results(self):
        """Clear all results and reset interface"""
        self.text_original.delete(1.0, tk.END)
        self.text_translated.delete(1.0, tk.END)
        self.text_info.delete(1.0, tk.END)
        
        self.current_results = {}
        self.selected_image_path.set("")
        
        self.image_label.config(image="", text="No image selected")
        self.lbl_filename.config(text="")
        self.lbl_confidence.config(text="")
        
        self.btn_process.config(state=tk.DISABLED)
        self.btn_save.config(state=tk.DISABLED)
        
        self.processing_status.set("Ready")
        
    def detect_language(self):
        """Detect language of original text"""
        if not self.current_results or 'original_text' not in self.current_results:
            messagebox.showwarning("No Text", "No text available for language detection.")
            return
            
        try:
            text = self.current_results['original_text']
            detection = self.translator.detect_language(text)
            
            message = f"Detected Language: {detection['language_name']}\n"
            message += f"Language Code: {detection['language_code']}\n"
            message += f"Confidence: {detection['confidence']:.2f}"
            
            messagebox.showinfo("Language Detection", message)
            
        except Exception as e:
            messagebox.showerror("Detection Error", f"Failed to detect language: {str(e)}")
            
    def show_ocr_settings(self):
        """Show OCR settings dialog"""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("OCR Settings")
        settings_window.geometry("400x300")
        settings_window.transient(self.root)
        settings_window.grab_set()
        
        UIHelpers.center_window(settings_window, 400, 300)
        
        # Add OCR configuration options here
        tk.Label(settings_window, text="OCR Configuration", 
                font=tkFont.Font(size=12, weight="bold")).pack(pady=10)
        
        tk.Label(settings_window, text="Current Settings:").pack(anchor="w", padx=20)
        tk.Label(settings_window, text=f"Engine: Tesseract OCR", 
                anchor="w").pack(anchor="w", padx=40)
        tk.Label(settings_window, text=f"Config: {OCR_CONFIG}", 
                anchor="w").pack(anchor="w", padx=40)
        
        tk.Button(settings_window, text="Close", 
                 command=settings_window.destroy).pack(pady=20)
        
    def show_about(self):
        """Show about dialog"""
        about_text = f"""{APP_NAME} v{APP_VERSION}

A desktop application for extracting text from images 
and translating it to different languages.

Features:
• OCR text extraction using Tesseract
• Translation to 100+ languages
• User-friendly interface
• Export results to various formats

Developed with Python and Tkinter
© 2025 OCR Translator Project"""

        messagebox.showinfo("About", about_text)
        
    def show_help(self):
        """Show help information"""
        help_text = """User Guide:

1. Click 'Select Image' to choose an image file
2. Select source and target languages
3. Click 'Process' to extract and translate text
4. View results in the tabs on the right
5. Use File menu or buttons to save results

Supported formats: PNG, JPG, JPEG, GIF, BMP, TIFF

For best OCR results:
• Use clear, high-contrast images
• Ensure text is not rotated
• Avoid blurry or low-resolution images"""

        messagebox.showinfo("Help", help_text)
        
    def on_closing(self):
        """Handle application closing"""
        if self.is_processing:
            if not messagebox.askyesno("Processing", "Processing is in progress. Exit anyway?"):
                return
                
        self.root.destroy()
        
    def run(self):
        """Start the application"""
        self.root.mainloop()


def main():
    """Main function to run the application"""
    app = OCRTranslatorGUI()
    app.run()

if __name__ == "__main__":
    main()
