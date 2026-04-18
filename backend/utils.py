import base64
from io import BytesIO
from PIL import Image, ImageEnhance
import imagehash
import pytesseract

def extract_text_from_base64_image(base64_str: str) -> str:
    """
    Extracts text from a base64 encoded image using pytesseract.
    Preprocesses the image (grayscale, contrast, thresholding) for better accuracy.
    Returns the extracted text, or an empty string if it fails.
    """
    try:
        if "base64," in base64_str:
            base64_str = base64_str.split("base64,")[1]
            
        image_data = base64.b64decode(base64_str)
        image = Image.open(BytesIO(image_data))
        
        # --- Preprocessing ---
        # 1. Convert to grayscale
        image = image.convert('L')
        
        # 2. Enhance contrast to separate text from background
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(2.0)
        
        # 3. Apply basic thresholding (binarization) to remove noise
        image = image.point(lambda p: 255 if p > 150 else 0)
        
        # Extract text
        text = pytesseract.image_to_string(image)
        clean_text = text.strip()
        
        # Log preview
        print(f"\n--- OCR Extracted Text (First 300 chars) ---\n{clean_text[:300]}\n--------------------------------------------\n")
        
        return clean_text
    except Exception as e:
        print(f"Error extracting text with OCR: {e}")
        return ""

def get_image_hash(base64_str: str) -> str:
    """
    Computes a perceptual hash of a base64 encoded image string.
    This helps in identifying duplicate or very similar screenshots.
    """
    try:
        # Some base64 strings have a data URI prefix, remove it if present
        if "base64," in base64_str:
            base64_str = base64_str.split("base64,")[1]
            
        image_data = base64.b64decode(base64_str)
        image = Image.open(BytesIO(image_data))
        
        # Calculate perceptual hash
        h = imagehash.phash(image)
        return str(h)
    except Exception as e:
        print(f"Error computing image hash: {e}")
        return ""

def is_duplicate_hash(new_hash: str, existing_hashes: list[str], threshold: int = 5) -> bool:
    """
    Check if the new hash is functionally identical to existing ones.
    Using Hamming distance threshold.
    """
    if not new_hash:
        return False
        
    try:
        new_h = imagehash.hex_to_hash(new_hash)
        for ex_hash in existing_hashes:
            ex_h = imagehash.hex_to_hash(ex_hash)
            if new_h - ex_h <= threshold:
                return True
    except Exception as e:
        print(f"Error comparing hashes: {e}")
    return False
