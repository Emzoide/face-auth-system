"""
Image Preprocessing Module
Handles image decoding, normalization, and preparation for ML models.
"""
import base64
import numpy as np
import cv2
from typing import Optional, Tuple


def decode_base64_image(base64_string: str) -> Optional[np.ndarray]:
    """
    Decode a base64 encoded image to numpy array.
    
    Args:
        base64_string: Base64 encoded image string (may include data URI prefix)
        
    Returns:
        BGR image as numpy array or None if decoding fails
    """
    try:
        # Remove data URI prefix if present
        if ',' in base64_string:
            base64_string = base64_string.split(',')[1]
        
        # Decode base64
        image_bytes = base64.b64decode(base64_string)
        
        # Convert to numpy array
        nparr = np.frombuffer(image_bytes, np.uint8)
        
        # Decode image
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        return image
    except Exception as e:
        print(f"Error decoding image: {e}")
        return None


def encode_image_base64(image: np.ndarray, format: str = '.jpg') -> str:
    """
    Encode a numpy image to base64 string.
    
    Args:
        image: BGR image as numpy array
        format: Image format (.jpg, .png)
        
    Returns:
        Base64 encoded string
    """
    _, buffer = cv2.imencode(format, image)
    return base64.b64encode(buffer).decode('utf-8')


def image_to_bytes(image: np.ndarray, format: str = '.jpg') -> bytes:
    """
    Convert numpy image to bytes for database storage.
    
    Args:
        image: BGR image as numpy array
        format: Image format
        
    Returns:
        Image as bytes
    """
    _, buffer = cv2.imencode(format, image)
    return buffer.tobytes()


def bytes_to_image(image_bytes: bytes) -> Optional[np.ndarray]:
    """
    Convert bytes to numpy image.
    
    Args:
        image_bytes: Image as bytes
        
    Returns:
        BGR image as numpy array
    """
    try:
        nparr = np.frombuffer(image_bytes, np.uint8)
        return cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    except Exception:
        return None


def normalize_image(image: np.ndarray, target_size: Tuple[int, int] = (640, 640)) -> np.ndarray:
    """
    Normalize image for consistent processing.
    
    Args:
        image: BGR image
        target_size: Target dimensions (width, height)
        
    Returns:
        Normalized image
    """
    # Resize maintaining aspect ratio
    h, w = image.shape[:2]
    target_w, target_h = target_size
    
    scale = min(target_w / w, target_h / h)
    new_w, new_h = int(w * scale), int(h * scale)
    
    resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
    
    # Pad to target size
    canvas = np.full((target_h, target_w, 3), 128, dtype=np.uint8)
    x_offset = (target_w - new_w) // 2
    y_offset = (target_h - new_h) // 2
    canvas[y_offset:y_offset + new_h, x_offset:x_offset + new_w] = resized
    
    return canvas


def crop_face(image: np.ndarray, bbox: np.ndarray, margin: float = 0.2) -> np.ndarray:
    """
    Crop face region from image with margin.
    
    Args:
        image: BGR image
        bbox: Face bounding box [x1, y1, x2, y2]
        margin: Margin around face as fraction
        
    Returns:
        Cropped face image
    """
    h, w = image.shape[:2]
    x1, y1, x2, y2 = map(int, bbox)
    
    # Add margin
    face_w, face_h = x2 - x1, y2 - y1
    margin_x = int(face_w * margin)
    margin_y = int(face_h * margin)
    
    x1 = max(0, x1 - margin_x)
    y1 = max(0, y1 - margin_y)
    x2 = min(w, x2 + margin_x)
    y2 = min(h, y2 + margin_y)
    
    return image[y1:y2, x1:x2]


def validate_image(image: np.ndarray) -> Tuple[bool, str]:
    """
    Validate image for face recognition processing.
    
    Args:
        image: BGR image
        
    Returns:
        Tuple of (is_valid, message)
    """
    if image is None:
        return False, "Image is None"
    
    if len(image.shape) != 3:
        return False, "Image must be 3-channel (BGR)"
    
    h, w, c = image.shape
    
    if c != 3:
        return False, "Image must have 3 color channels"
    
    if h < 64 or w < 64:
        return False, "Image too small (minimum 64x64)"
    
    if h > 4096 or w > 4096:
        return False, "Image too large (maximum 4096x4096)"
    
    return True, "OK"
