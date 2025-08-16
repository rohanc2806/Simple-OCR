"""
Translation module using Google Translate API
Handles text translation between languages
"""
from googletrans import Translator, LANGUAGES
import logging
from typing import Tuple, Optional, Dict
from config import DEFAULT_SOURCE_LANG, DEFAULT_TARGET_LANG

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TranslationEngine:
    def __init__(self):
        """Initialize translation engine"""
        self.translator = Translator()
        self.supported_languages = LANGUAGES
        
    def translate_text(self, text: str, target_lang: str = DEFAULT_TARGET_LANG, 
                      source_lang: str = DEFAULT_SOURCE_LANG) -> Tuple[str, dict]:
        """
        Translate text to target language
        
        Args:
            text: Text to translate
            target_lang: Target language code
            source_lang: Source language code ('auto' for auto-detection)
            
        Returns:
            Tuple of (translated_text, translation_info)
        """
        try:
            if not text.strip():
                return "", {"error": "No text to translate"}
            
            # Perform translation
            result = self.translator.translate(
                text, 
                dest=target_lang, 
                src=source_lang if source_lang != 'auto' else None
            )
            
            translation_info = {
                'original_text': text,
                'translated_text': result.text,
                'source_language': result.src,
                'source_language_name': LANGUAGES.get(result.src, result.src),
                'target_language': target_lang,
                'target_language_name': LANGUAGES.get(target_lang, target_lang),
                'pronunciation': getattr(result, 'pronunciation', None)
            }
            
            logger.info(f"Translation completed: {result.src} -> {target_lang}")
            return result.text, translation_info
            
        except Exception as e:
            logger.error(f"Translation error: {str(e)}")
            error_info = {
                "error": str(e),
                "original_text": text,
                "source_language": source_lang,
                "target_language": target_lang
            }
            return text, error_info

    def detect_language(self, text: str) -> dict:
        """
        Detect the language of input text
        
        Args:
            text: Text to analyze
            
        Returns:
            Dictionary with detection results
        """
        try:
            detection = self.translator.detect(text)
            
            result = {
                'language_code': detection.lang,
                'language_name': LANGUAGES.get(detection.lang, detection.lang),
                'confidence': detection.confidence
            }
            
            logger.info(f"Language detected: {result['language_name']} ({result['confidence']:.2f})")
            return result
            
        except Exception as e:
            logger.error(f"Language detection error: {str(e)}")
            return {
                'language_code': 'unknown',
                'language_name': 'Unknown',
                'confidence': 0.0,
                'error': str(e)
            }

    def get_supported_languages(self) -> Dict[str, str]:
        """Get dictionary of supported language codes and names"""
        return self.supported_languages

    def batch_translate(self, texts: list, target_lang: str, 
                       source_lang: str = 'auto') -> list:
        """
        Translate multiple texts at once
        
        Args:
            texts: List of texts to translate
            target_lang: Target language code
            source_lang: Source language code
            
        Returns:
            List of translation results
        """
        results = []
        
        try:
            for text in texts:
                translated_text, info = self.translate_text(text, target_lang, source_lang)
                results.append({
                    'original': text,
                    'translated': translated_text,
                    'info': info
                })
                
            logger.info(f"Batch translation completed: {len(texts)} texts")
            return results
            
        except Exception as e:
            logger.error(f"Batch translation error: {str(e)}")
            return []

    def is_language_supported(self, lang_code: str) -> bool:
        """Check if language code is supported"""
        return lang_code in self.supported_languages

    def get_language_name(self, lang_code: str) -> str:
        """Get language name from language code"""
        return self.supported_languages.get(lang_code, lang_code)
