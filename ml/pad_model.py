"""
Presentation Attack Detection (PAD) Module
Implements texture-based spoofing detection using Local Binary Patterns (LBP).
"""
import numpy as np
import cv2
import typing
from datetime import datetime
from typing import Tuple, Optional
from skimage.feature import local_binary_pattern


class PADDetector:
    """
    Presentation Attack Detector using LBP texture analysis.
    
    This detector analyzes facial texture patterns to distinguish
    between real faces and presentation attacks (printed photos, screens, masks).
    """
    
    def __init__(self, threshold: float = 0.55):
        """
        Initialize PAD detector.
        
        Args:
            threshold: Decision threshold for real/fake classification.
        """
        self.threshold = threshold
        self.radius = 3
        self.n_points = 8 * self.radius
        self.method = 'uniform'
        
    def compute_lbp_histogram(self, image: np.ndarray) -> np.ndarray:
        """
        Compute LBP histogram for texture analysis.
        """
        # Compute LBP
        lbp = local_binary_pattern(
            image, 
            self.n_points, 
            self.radius, 
            method=self.method
        )
        
        # Compute histogram
        n_bins = self.n_points + 2
        hist, _ = np.histogram(
            lbp.ravel(), 
            bins=n_bins, 
            range=(0, n_bins),
            density=True
        )
        
        return hist
    
    def analyze_frequency_moire(self, image_gray: np.ndarray) -> float:
        """
        Analyze frequency domain to detect Moiré patterns common in screens.
        Screens usually emit high frequency patterns (pixels grid) that form Moiré aliasing.
        
        Args:
            image_gray: Grayscale face image
            
        Returns:
            Frequency score (higher = more likely real, lower = screen/moire detected)
        """
        # Perform FFT
        f = np.fft.fft2(image_gray)
        fshift = np.fft.fftshift(f)
        magnitude_spectrum = 20 * np.log(np.abs(fshift) + 1e-10)
        
        # Calculate mean magnitude at high frequencies
        h, w = magnitude_spectrum.shape
        center_h, center_w = h // 2, w // 2
        
        # Mask center (low frequencies - structural info)
        mask_radius = min(h, w) // 8
        y, x = np.ogrid[:h, :w]
        mask = (x - center_w)**2 + (y - center_h)**2 > mask_radius**2
        
        # Analyze high frequency energy
        high_freq_energy = np.mean(magnitude_spectrum[mask])
        
        # Screen captures often have strictly ordered high freq patterns (peaks)
        # while real faces have more chaotic/smooth high freq decay.
        # This is a simplified heuristic: extremely high energy at high freq usually means noise or pixel grid.
        
        # Normalize: Real samples usually have lower high-freq energy than screens with pixel grids
        # If energy is too high, it's likely a screen
        score = 1.0 - min(high_freq_energy / 200.0, 1.0) # Empirical normalization
        
        return max(0.0, score)
    
    def detect_device_borders(self, image_bgr: np.ndarray) -> float:
        """
        Detect straight lines/borders indicative of a phone/tablet frame.
        Optimized: Resizes image to speed up processing.
        
        Args:
            image_bgr: BGR color image (entire frame)
            
        Returns:
            Border score (higher = no borders detected = real)
        """
        # Resize for performance if image is huge
        height, width = image_bgr.shape[:2]
        max_dim = 640
        if width > max_dim or height > max_dim:
            scale = max_dim / max(width, height)
            new_w = int(width * scale)
            new_h = int(height * scale)
            proc_img = cv2.resize(image_bgr, (new_w, new_h))
        else:
            proc_img = image_bgr

        gray = cv2.cvtColor(proc_img, cv2.COLOR_BGR2GRAY)
        # Use simple blurring to reduce noise before edge detection
        gray = cv2.GaussianBlur(gray, (5, 5), 0)
        
        edges = cv2.Canny(gray, 50, 150, apertureSize=3)
        
        # Probabilistic Hough Line Transform
        # Adjusted parameters for smaller image
        lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=80, minLineLength=50, maxLineGap=10)
        
        if lines is None:
            return 1.0 # No clear borders found
            
        # Count significant vertical/horizontal lines
        border_lines = 0
        for line in lines:
            x1, y1, x2, y2 = line[0]
            angle = np.abs(np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi)
            
            # Check for vertical (near 90) or horizontal (near 0/180) lines
            if angle < 10 or angle > 170 or (80 < angle < 100):
                border_lines += 1
                
        # If many structural lines found, likely a device frame or photo edge
        if border_lines > 5:
            return 0.2
        elif border_lines > 2:
            return 0.5
            
        return 1.0

    def analyze_texture_variance(self, image: np.ndarray) -> float:
        # Same as before, logic kept for continuity
        laplacian = cv2.Laplacian(image, cv2.CV_64F)
        variance = laplacian.var()
        normalized = min(variance / 500.0, 1.0)
        return normalized
    
    def analyze_color_distribution(self, image_bgr: np.ndarray) -> float:
        # Same as before
        ycrcb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2YCrCb)
        cr = ycrcb[:, :, 1]
        cb = ycrcb[:, :, 2]
        cr_mean = np.mean(cr)
        cb_mean = np.mean(cb)
        cr_score = 1.0 if 130 < cr_mean < 175 else 0.5
        cb_score = 1.0 if 100 < cb_mean < 130 else 0.5
        return (cr_score + cb_score) / 2
    
    def analyze_reflection(self, image_gray: np.ndarray) -> float:
        # Same as before
        _, bright_spots = cv2.threshold(image_gray, 250, 255, cv2.THRESH_BINARY)
        bright_ratio = np.sum(bright_spots > 0) / bright_spots.size
        # Lower tolerance for bright spots (screens reflect light)
        if bright_ratio > 0.02: 
            return 0.3
        return 1.0
    
    def predict(self, image_bgr: np.ndarray, face_region: Optional[np.ndarray] = None) -> Tuple[str, float]:
        """
        Predict if the face is real or a presentation attack.
        Enhanced with FFT and Border detection.
        """
        # 1. Analyze entire image for device borders FIRST (before cropping)
        border_score = self.detect_device_borders(image_bgr)
        
        # 2. Prepare face crop
        if face_region is not None:
            x1, y1, x2, y2 = map(int, face_region)
            # Add padding for better context
            h, w, _ = image_bgr.shape
            pad_x = int((x2 - x1) * 0.2)
            pad_y = int((y2 - y1) * 0.2)
            x1 = max(0, x1 - pad_x)
            y1 = max(0, y1 - pad_y)
            x2 = min(w, x2 + pad_x)
            y2 = min(h, y2 + pad_y)
            face_img = image_bgr[y1:y2, x1:x2]
        else:
            face_img = image_bgr
        
        # Resize for consistent analysis
        if face_img.size == 0: return "fake", 0.0
            
        face_resized = cv2.resize(face_img, (224, 224))
        gray = cv2.cvtColor(face_resized, cv2.COLOR_BGR2GRAY)
        
        # 3. Compute Features
        texture_score = self.analyze_texture_variance(gray)
        color_score = self.analyze_color_distribution(face_resized)
        reflection_score = self.analyze_reflection(gray)
        moire_score = self.analyze_frequency_moire(gray)
        
        # LBP
        lbp_hist = self.compute_lbp_histogram(gray)
        lbp_entropy = -np.sum(lbp_hist * np.log2(lbp_hist + 1e-10))
        lbp_score = min(lbp_entropy / 4.0, 1.0)
        
        # 4. Weighted Scoring - No veto system
        # Heavily weight Moire and Border to penalize screens/devices
        final_score = (
            0.15 * texture_score +
            0.10 * color_score +
            0.05 * reflection_score + 
            0.10 * lbp_score +
            0.30 * moire_score +      # Screens have low moire (~0.28)
            0.30 * border_score       # Devices have low border (~0.20)
        )
            
        log_msg = (
            f"\n--- PAD DEBUG (BALANCED) ---\n"
            f"Timestamp: {datetime.now()}\n"
            f"Texture: {texture_score:.3f}\n"
            f"Color:   {color_score:.3f}\n"
            f"Reflect: {reflection_score:.3f}\n"
            f"LBP:     {lbp_score:.3f}\n"
            f"Moire:   {moire_score:.3f}\n"
            f"Border:  {border_score:.3f}\n"
            f"FINAL:   {final_score:.3f} (Threshold: {self.threshold})\n"
            f"Decision: {'REAL' if final_score >= self.threshold else 'FAKE'}\n"
            f"-----------------\n"
        )
        print(log_msg)
        
        try:
            with open(r"c:\proyectos\tesis\face_auth_system\pad_debug.log", "a") as f:
                f.write(log_msg)
        except: pass
        
        # Classification
        prediction = "real" if final_score >= self.threshold else "fake"
        confidence = final_score if prediction == "real" else (1 - final_score)
        
        def safe_float(name, val):
            if np.isnan(val) or np.isinf(val):
                print(f"!!! MATH ERROR: {name} is {val} !!!")
                return 0.0
            return float(round(val, 3))

        details = {
            "texture_score": safe_float("texture_score", texture_score),
            "color_score": safe_float("color_score", color_score),
            "reflection_score": safe_float("reflection_score", reflection_score),
            "lbp_score": safe_float("lbp_score", lbp_score),
            "moire_score": safe_float("moire_score", moire_score),
            "border_score": safe_float("border_score", border_score),
            "final_score": safe_float("final_score", final_score),
            "threshold": float(self.threshold)
        }
        
        return prediction, round(confidence, 3), details


# Global detector instance
_detector = None


def get_pad_detector(threshold: float = 0.35) -> PADDetector:
    """Get or create PAD detector singleton."""
    global _detector
    if _detector is None:
        _detector = PADDetector(threshold=threshold)
    return _detector


def detect_spoof(image_bgr: np.ndarray, face_bbox: Optional[np.ndarray] = None) -> Tuple[str, float]:
    """
    Convenience function for spoof detection.
    
    Args:
        image_bgr: BGR color image
        face_bbox: Optional face bounding box
        
    Returns:
        Tuple of (prediction, confidence, details)
    """
    detector = get_pad_detector()
    return detector.predict(image_bgr, face_bbox)
    