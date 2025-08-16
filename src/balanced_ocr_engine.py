
"""
Balanced OCR Engine - Adaptive preprocessing for both simple and complex text
Maintains accuracy for simple text while improving complex font recognition
"""
import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageEnhance, ImageFilter
import platform
import logging
from typing import Tuple, Optional, List
from config import TESSERACT_CMD_WINDOWS, TESSERACT_CMD_MAC, TESSERACT_CMD_LINUX, OCR_CONFIG

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AdaptiveOCREngine:
    def __init__(self):
        """Initialize adaptive OCR engine with intelligent preprocessing"""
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

    def analyze_image_complexity(self, image: Image.Image) -> dict:
        """
        Analyze image to determine if it contains simple or complex text
        Returns complexity metrics to guide preprocessing intensity
        """
        try:
            # Convert to OpenCV format for analysis
            cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)

            # Calculate various image properties
            height, width = gray.shape

            # 1. Calculate contrast (standard deviation of pixel values)
            contrast = np.std(gray)

            # 2. Calculate edge density (indicates text complexity/stylization)
            edges = cv2.Canny(gray, 50, 150)
            edge_density = np.sum(edges > 0) / (height * width)

            # 3. Check image resolution
            total_pixels = height * width
            is_high_res = total_pixels > 500000  # > 0.5MP
            is_low_res = total_pixels < 100000   # < 0.1MP

            # 4. Analyze text-to-background ratio
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            text_ratio = np.sum(binary == 0) / total_pixels  # Assuming black text

            # 5. Check for uniform text blocks vs scattered text
            # Find contours to analyze text distribution
            contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            contour_count = len(contours)

            # Determine complexity level
            complexity_score = 0

            # Low contrast suggests stylized/fancy fonts
            if contrast < 60:
                complexity_score += 2
            elif contrast < 80:
                complexity_score += 1

            # High edge density suggests decorative elements
            if edge_density > 0.15:
                complexity_score += 2
            elif edge_density > 0.08:
                complexity_score += 1

            # Low resolution needs more enhancement
            if is_low_res:
                complexity_score += 2
            elif not is_high_res:
                complexity_score += 1

            # Scattered/sparse text is more complex
            if contour_count > 20:
                complexity_score += 1

            # Determine processing approach
            if complexity_score >= 4:
                processing_level = "complex"
            elif complexity_score >= 2:
                processing_level = "moderate"
            else:
                processing_level = "simple"

            analysis = {
                'processing_level': processing_level,
                'complexity_score': complexity_score,
                'contrast': contrast,
                'edge_density': edge_density,
                'resolution': 'high' if is_high_res else 'low' if is_low_res else 'medium',
                'text_ratio': text_ratio,
                'contour_count': contour_count,
                'dimensions': (width, height)
            }

            logger.info(f"Image analysis: {processing_level} text (score: {complexity_score})")
            return analysis

        except Exception as e:
            logger.error(f"Error in image analysis: {str(e)}")
            return {'processing_level': 'moderate', 'complexity_score': 2}

    def simple_preprocessing(self, image: Image.Image) -> Image.Image:
        """
        Light preprocessing for simple, clean text
        Maintains original quality while making minimal improvements
        """
        try:
            # Convert to RGB if necessary
            if image.mode != 'RGB':
                image = image.convert('RGB')

            # Very gentle enhancement to avoid degrading clean text
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(1.1)  # Subtle contrast boost

            # Light sharpening only if needed
            enhancer = ImageEnhance.Sharpness(image)
            image = enhancer.enhance(1.1)  # Very light sharpening

            logger.info("Applied simple preprocessing")
            return image

        except Exception as e:
            logger.error(f"Error in simple preprocessing: {str(e)}")
            return image

    def moderate_preprocessing(self, image: Image.Image) -> Image.Image:
        """
        Balanced preprocessing for moderately complex text
        """
        try:
            if image.mode != 'RGB':
                image = image.convert('RGB')

            # Moderate upscaling if image is small
            width, height = image.size
            if width < 800 or height < 600:
                scale_factor = max(800 / width, 600 / height)
                new_size = (int(width * scale_factor), int(height * scale_factor))
                image = image.resize(new_size, Image.Resampling.LANCZOS)

            # Moderate contrast enhancement
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(1.4)

            # Moderate sharpening
            enhancer = ImageEnhance.Sharpness(image)
            image = enhancer.enhance(1.3)

            # Light noise reduction
            image = image.filter(ImageFilter.GaussianBlur(radius=0.5))
            image = image.filter(ImageFilter.SHARPEN)

            logger.info("Applied moderate preprocessing")
            return image

        except Exception as e:
            logger.error(f"Error in moderate preprocessing: {str(e)}")
            return image

    def complex_preprocessing(self, image: Image.Image) -> List[Image.Image]:
        """
        Advanced preprocessing for complex/stylized text
        Returns multiple variations to try
        """
        try:
            processed_images = []

            if image.mode != 'RGB':
                image = image.convert('RGB')

            # Aggressive upscaling for low-res stylized text
            width, height = image.size
            if width < 1000 or height < 700:
                scale_factor = max(1000 / width, 700 / height, 1.5)
                new_size = (int(width * scale_factor), int(height * scale_factor))
                image = image.resize(new_size, Image.Resampling.LANCZOS)

            # Strong enhancement for stylized fonts
            enhancer = ImageEnhance.Contrast(image)
            enhanced = enhancer.enhance(2.0)

            enhancer = ImageEnhance.Sharpness(enhanced)
            enhanced = enhancer.enhance(2.2)

            # Convert to OpenCV for advanced processing
            cv_image = cv2.cvtColor(np.array(enhanced), cv2.COLOR_RGB2BGR)
            gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)

            # Method 1: CLAHE enhancement
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
            clahe_enhanced = clahe.apply(gray)
            processed_images.append(Image.fromarray(clahe_enhanced))

            # Method 2: Adaptive threshold
            adaptive_thresh = cv2.adaptiveThreshold(
                clahe_enhanced, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                cv2.THRESH_BINARY, 11, 2
            )
            processed_images.append(Image.fromarray(adaptive_thresh))

            # Method 3: Edge enhancement for decorative fonts
            bilateral = cv2.bilateralFilter(gray, 9, 75, 75)
            edges = cv2.Canny(bilateral, 30, 80)
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
            dilated = cv2.dilate(edges, kernel, iterations=1)
            inverted = cv2.bitwise_not(dilated)
            processed_images.append(Image.fromarray(inverted))

            logger.info(f"Generated {len(processed_images)} complex preprocessing variations")
            return processed_images

        except Exception as e:
            logger.error(f"Error in complex preprocessing: {str(e)}")
            return [image]

    def extract_text(self, image_path: str, preprocess: bool = True) -> Tuple[str, float]:
        """
        Adaptive text extraction that chooses preprocessing based on image complexity
        """
        try:
            # Load original image
            original_image = Image.open(image_path)

            if not preprocess:
                # Basic extraction without preprocessing
                text = pytesseract.image_to_string(original_image, config=OCR_CONFIG).strip()
                data = pytesseract.image_to_data(original_image, config=OCR_CONFIG, 
                                                output_type=pytesseract.Output.DICT)
                confidences = [int(conf) for conf in data['conf'] if int(conf) > 0]
                avg_confidence = sum(confidences) / len(confidences) if confidences else 0
                return text, avg_confidence

            # Analyze image complexity
            analysis = self.analyze_image_complexity(original_image)
            processing_level = analysis['processing_level']

            # Choose appropriate preprocessing
            if processing_level == "simple":
                # Use simple preprocessing to preserve quality
                processed_image = self.simple_preprocessing(original_image)

                # Try with default PSM first (PSM 3 - automatic)
                try:
                    config = '--oem 3 --psm 3'
                    text = pytesseract.image_to_string(processed_image, config=config).strip()

                    if text:  # If we got good results, calculate confidence
                        data = pytesseract.image_to_data(processed_image, config=config,
                                                       output_type=pytesseract.Output.DICT)
                        confidences = [int(conf) for conf in data['conf'] if int(conf) > 0]
                        confidence = sum(confidences) / len(confidences) if confidences else 0

                        logger.info(f"Simple processing successful: {confidence:.1f}% confidence")
                        return text, confidence
                except:
                    pass

                # If PSM 3 failed, try PSM 6 (single block)
                try:
                    config = '--oem 3 --psm 6'
                    text = pytesseract.image_to_string(processed_image, config=config).strip()

                    if text:
                        data = pytesseract.image_to_data(processed_image, config=config,
                                                       output_type=pytesseract.Output.DICT)
                        confidences = [int(conf) for conf in data['conf'] if int(conf) > 0]
                        confidence = sum(confidences) / len(confidences) if confidences else 0

                        logger.info(f"Simple processing (PSM 6) successful: {confidence:.1f}% confidence")
                        return text, confidence
                except:
                    pass

            elif processing_level == "moderate":
                # Use moderate preprocessing
                processed_image = self.moderate_preprocessing(original_image)

                # Try PSM modes suitable for moderate complexity
                for psm in [3, 6, 11]:
                    try:
                        config = f'--oem 3 --psm {psm}'
                        text = pytesseract.image_to_string(processed_image, config=config).strip()

                        if text:
                            data = pytesseract.image_to_data(processed_image, config=config,
                                                           output_type=pytesseract.Output.DICT)
                            confidences = [int(conf) for conf in data['conf'] if int(conf) > 0]
                            confidence = sum(confidences) / len(confidences) if confidences else 0

                            if confidence > 30:  # Reasonable confidence threshold
                                logger.info(f"Moderate processing (PSM {psm}) successful: {confidence:.1f}% confidence")
                                return text, confidence
                    except:
                        continue

            else:  # Complex processing
                # Use advanced preprocessing with multiple attempts
                processed_images = self.complex_preprocessing(original_image)

                best_result = ""
                best_confidence = 0.0

                # Try different combinations
                for i, processed_img in enumerate(processed_images):
                    for psm in [6, 8, 11, 13]:
                        for use_whitelist in [True, False]:
                            try:
                                if use_whitelist:
                                    config = f'--oem 3 --psm {psm} -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,!?\'-: '
                                else:
                                    config = f'--oem 3 --psm {psm}'

                                text = pytesseract.image_to_string(processed_img, config=config).strip()

                                if text and len(text) > len(best_result):
                                    data = pytesseract.image_to_data(processed_img, config=config,
                                                                   output_type=pytesseract.Output.DICT)
                                    confidences = [int(conf) for conf in data['conf'] if int(conf) > 0]
                                    confidence = sum(confidences) / len(confidences) if confidences else 0

                                    if confidence > best_confidence or (confidence > 20 and len(text) > len(best_result) * 1.2):
                                        best_result = text
                                        best_confidence = confidence

                            except:
                                continue

                if best_result:
                    logger.info(f"Complex processing successful: {best_confidence:.1f}% confidence")
                    return best_result, best_confidence

                # Final fallback to EasyOCR for very difficult cases
                try:
                    import easyocr
                    logger.info("Falling back to EasyOCR for complex text...")

                    reader = easyocr.Reader(['en'], gpu=False)
                    results = reader.readtext(image_path, detail=1)

                    if results:
                        easyocr_text = ' '.join([result[1] for result in results])
                        easyocr_confidence = sum([result[2] for result in results]) / len(results) * 100

                        logger.info(f"EasyOCR result: {easyocr_confidence:.1f}% confidence")
                        return easyocr_text.strip(), easyocr_confidence

                except ImportError:
                    logger.info("EasyOCR not available")
                except Exception as e:
                    logger.warning(f"EasyOCR failed: {str(e)}")

            # If all methods failed, return empty result
            logger.warning("All OCR methods failed to extract text")
            return "", 0.0

        except Exception as e:
            logger.error(f"Error in adaptive text extraction: {str(e)}")
            return "", 0.0

    def preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Legacy method for backward compatibility
        Uses adaptive preprocessing based on image analysis
        """
        analysis = self.analyze_image_complexity(image)

        if analysis['processing_level'] == 'simple':
            return self.simple_preprocessing(image)
        elif analysis['processing_level'] == 'moderate':
            return self.moderate_preprocessing(image)
        else:
            # For complex images, return the first variation
            variations = self.complex_preprocessing(image)
            return variations[0] if variations else image

    def get_available_languages(self) -> list:
        """Get list of available OCR languages"""
        try:
            langs = pytesseract.get_languages(config='')
            return langs
        except Exception as e:
            logger.error(f"Error getting OCR languages: {str(e)}")
            return ['eng']

    def extract_text_with_boxes(self, image_path: str) -> dict:
        """
        Extract text with bounding box information using adaptive preprocessing
        """
        try:
            image = Image.open(image_path)
            analysis = self.analyze_image_complexity(image)

            if analysis['processing_level'] == 'simple':
                processed_image = self.simple_preprocessing(image)
                config = '--oem 3 --psm 3'
            else:
                processed_image = self.moderate_preprocessing(image)
                config = '--oem 3 --psm 6'

            data = pytesseract.image_to_data(processed_image, config=config, 
                                           output_type=pytesseract.Output.DICT)

            results = {
                'text_blocks': [],
                'full_text': '',
                'confidence': 0
            }

            n_boxes = len(data['level'])
            confidences = []

            confidence_threshold = 30 if analysis['processing_level'] == 'simple' else 20

            for i in range(n_boxes):
                if int(data['conf'][i]) > confidence_threshold:
                    text = data['text'][i].strip()
                    if text:
                        results['text_blocks'].append({
                            'text': text,
                            'confidence': int(data['conf'][i]),
                            'bbox': (data['left'][i], data['top'][i], 
                                   data['width'][i], data['height'][i])
                        })
                        confidences.append(int(data['conf'][i]))

            results['full_text'] = ' '.join([block['text'] for block in results['text_blocks']])
            results['confidence'] = sum(confidences) / len(confidences) if confidences else 0

            return results

        except Exception as e:
            logger.error(f"Error in detailed OCR processing: {str(e)}")
            return {'text_blocks': [], 'full_text': '', 'confidence': 0}

    def extract_text_with_fallback(self, image_path: str, preprocess: bool = True):
        """Enhanced extraction with EasyOCR fallback for stylized text"""
        import re
        
        def is_garbage_text(text: str, confidence: float) -> bool:
            if not text or confidence < 25:
                return True
            symbol_count = len(re.findall(r'[^a-zA-Z0-9\s]', text))
            letter_count = len(re.findall(r'[a-zA-Z]', text))
            return symbol_count > letter_count or text.count(' ') > len(text.replace(' ', '')) * 0.5
        
        # Try your existing method first
        text, confidence = self.extract_text(image_path, preprocess)
        
        # If garbage detected, use EasyOCR
        if is_garbage_text(text, confidence) or confidence < 35:
            try:
                import easyocr
                reader = easyocr.Reader(['en'], gpu=False)
                results = reader.readtext(image_path, detail=1)
                
                if results:
                    easyocr_text = ' '.join([result[1] for result in results])
                    easyocr_confidence = sum([result[2] for result in results]) / len(results) * 100
                    
                    if not is_garbage_text(easyocr_text, easyocr_confidence):
                        return easyocr_text.strip(), easyocr_confidence
            except:
                pass
        
        return text, confidence



# For backward compatibility, keep the original class name
class OCREngine(AdaptiveOCREngine):
    pass
