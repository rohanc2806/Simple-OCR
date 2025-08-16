# Test script to verify the fix
from balanced_ocr_engine import AdaptiveOCREngine

ocr = AdaptiveOCREngine()

# Test simple text (should be fast and accurate)
text1, conf1 = ocr.extract_text("D:/Projects/ocr-project/resources/sample_images/file2.png")
print(f"Simple text: {text1[:50]}... ({conf1:.1f}% confidence)")

# Test complex text (should be much better than before)
text2, conf2 = ocr.extract_text("D:/Projects/ocr-project/resources/sample_images/file9.png")  
print(f"Complex text: {text2[:50]}... ({conf2:.1f}% confidence)")
