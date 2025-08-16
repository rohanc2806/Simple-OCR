"""
OCR Engine module using Tesseract
Handles text extraction from images with preprocessing
"""
import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageEnhance, ImageFilter
import platform
import logging
from typing import Tuple, Optional
from config import TESSERACT_CMD_WINDOWS, TESSERACT_CMD_MAC, TESSERACT_CMD_LINUX, OCR_CONFIG

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OCREngine:
    def __init__(self):
        """Initialize OCR engine and set Tesseract path"""
        self.setup_tesseract_path()
        
    def setup_tesseract_path(self):
        """Set the correct Tesseract path based on the operating system"""
        system = platform.system().lower()
        
        if system == "windows":
            pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD_WINDOWS
        elif system == "darwin":  # macOS
            pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD_MAC
        else:  # Linux
            pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD_LINUX
            
        logger.info(f"Tesseract path set for {system}")

    def preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Preprocess image to improve OCR accuracy
        
        Args:
            image: PIL Image object
            
        Returns:
            Preprocessed PIL Image object
        """
        try:
            # Convert to RGB if necessary
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Convert PIL to OpenCV format
            cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            
            # Convert to grayscale
            gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
            
            # Apply Gaussian blur to reduce noise
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # Apply adaptive thresholding
            thresh = cv2.adaptiveThreshold(
                blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                cv2.THRESH_BINARY, 11, 2
            )
            
            # Apply morphological operations to clean up
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
            cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
            
            # Convert back to PIL format
            processed_image = Image.fromarray(cleaned)
            
            # Enhance contrast
            enhancer = ImageEnhance.Contrast(processed_image)
            enhanced = enhancer.enhance(1.5)
            
            logger.info("Image preprocessing completed successfully")
            return enhanced
            
        except Exception as e:
            logger.error(f"Error in image preprocessing: {str(e)}")
            return image  # Return original if preprocessing fails

    def extract_text(self, image_path: str, preprocess: bool = True) -> Tuple[str, float]:
        """
        Extract text from image using OCR
        
        Args:
            image_path: Path to the image file
            preprocess: Whether to apply preprocessing
            
        Returns:
            Tuple of (extracted_text, confidence_score)
        """
        try:
            # Open image
            image = Image.open(image_path)
            
            # Preprocess if requested
            if preprocess:
                image = self.preprocess_image(image)
            
            # Extract text with confidence data
            data = pytesseract.image_to_data(image, config=OCR_CONFIG, output_type=pytesseract.Output.DICT)
            
            # Calculate average confidence (excluding -1 values)
            confidences = [int(conf) for conf in data['conf'] if int(conf) > 0]
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0
            
            # Extract text
            text = pytesseract.image_to_string(image, config=OCR_CONFIG).strip()
            
            logger.info(f"OCR completed. Confidence: {avg_confidence:.2f}%")
            return text, avg_confidence
            
        except Exception as e:
            logger.error(f"Error in OCR processing: {str(e)}")
            return "", 0.0

    def get_available_languages(self) -> list:
        """Get list of available OCR languages"""
        try:
            langs = pytesseract.get_languages(config='')
            return langs
        except Exception as e:
            logger.error(f"Error getting OCR languages: {str(e)}")
            return ['eng']  # Default to English

    def extract_text_with_boxes(self, image_path: str) -> dict:
        """
        Extract text with bounding box information
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary with text and bounding box data
        """
        try:
            image = Image.open(image_path)
            data = pytesseract.image_to_data(image, config=OCR_CONFIG, output_type=pytesseract.Output.DICT)
            
            # Process the data to extract meaningful information
            results = {
                'text_blocks': [],
                'full_text': '',
                'confidence': 0
            }
            
            n_boxes = len(data['level'])
            confidences = []
            
            for i in range(n_boxes):
                if int(data['conf'][i]) > 30:  # Filter low confidence detections
                    text = data['text'][i].strip()
                    if text:  # Only process non-empty text
                        results['text_blocks'].append({
                            'text': text,
                            'confidence': int(data['conf'][i]),
                            'bbox': (data['left'][i], data['top'][i], 
                                   data['width'][i], data['height'][i])
                        })
                        confidences.append(int(data['conf'][i]))
            
            # Calculate overall statistics
            results['full_text'] = ' '.join([block['text'] for block in results['text_blocks']])
            results['confidence'] = sum(confidences) / len(confidences) if confidences else 0
            
            return results
            
        except Exception as e:
            logger.error(f"Error in detailed OCR processing: {str(e)}")
            return {'text_blocks': [], 'full_text': '', 'confidence': 0}
