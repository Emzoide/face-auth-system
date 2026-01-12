"""
PAD Service Module
Orchestrates Presentation Attack Detection operations.
"""
import numpy as np
from typing import Tuple, Optional

from ml.pad_model import detect_spoof, get_pad_detector
from ml.preprocess import decode_base64_image


class PADService:
    """
    Service class for Presentation Attack Detection.
    """
    
    def __init__(self, threshold: float = 0.55):
        """
        Initialize PAD service.
        
        Args:
            threshold: Detection threshold
        """
        self.threshold = threshold
        self.detector = get_pad_detector(threshold)
    
    def analyze_image(
        self,
        image: np.ndarray,
        face_bbox: Optional[np.ndarray] = None
    ) -> Tuple[str, float]:
        """
        Analyze an image for presentation attacks.
        
        Args:
            image: BGR image array
            face_bbox: Optional face bounding box
            
        Returns:
            Tuple of (result: "real"/"fake", confidence)
        """
        # We discard details here for backward compatibility if needed, 
        # but ideally we should update this signature or use predict_pad instead
        pred, conf, _ = self.detector.predict(image, face_bbox)
        return pred, conf
    
    def predict_pad(
        self,
        image: np.ndarray,
        face_bbox: Optional[np.ndarray] = None
    ) -> Tuple[float, str, str]:
        """
        Predict if image is a presentation attack.
        
        Args:
            image: BGR image array
            face_bbox: Optional face bounding box
            
        Returns:
            Dictionary containing score, label, and error_message
        """
        try:
            # Call detector directly to get details
            label, confidence, details = self.detector.predict(image, face_bbox)
            
            # Use model output directly (no inversion)
            # confidence = final_score from model (0-1, higher = more real)
            # label = "real" if final_score >= threshold else "fake"
            score = confidence
            final_label = label

            return {
                "score": score,
                "label": final_label,
                "error_message": "",
                "confidence": confidence,
                "raw_label": label,
                "details": details
            }
        except Exception as e:
            # Log critical error
            error_msg = f"PAD CRITICAL ERROR: {str(e)}"
            print(error_msg)
            try:
                with open(r"c:\proyectos\tesis\face_auth_system\pad_error_system.log", "a") as f:
                    import datetime
                    f.write(f"{datetime.datetime.now()} - {error_msg}\n")
            except: pass
            
            return {
                "score": 0.5,
                "label": "unknown",
                "error_message": str(e),
                "confidence": 0.5,
                "raw_label": "unknown"
            }
    
    def analyze_base64_image(
        self,
        image_b64: str,
        face_bbox: Optional[np.ndarray] = None
    ) -> Tuple[str, float, str]:
        """
        Analyze a base64 encoded image for presentation attacks.
        
        Args:
            image_b64: Base64 encoded image
            face_bbox: Optional face bounding box
            
        Returns:
            Tuple of (result, confidence, error_message)
        """
        image = decode_base64_image(image_b64)
        if image is None:
            return "unknown", 0.0, "Failed to decode image"
        
        result, confidence = self.analyze_image(image, face_bbox)
        return result, confidence, "OK"


# Global service instance
_pad_service = None


def get_pad_service(threshold: float = 0.55) -> PADService:
    """Get or create PAD service singleton."""
    global _pad_service
    if _pad_service is None:
        _pad_service = PADService(threshold=threshold)
    return _pad_service
