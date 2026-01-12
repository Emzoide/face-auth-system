"""
ArcFace Loader Module - Singleton wrapper for InsightFace FaceAnalysis
Uses the 'buffalo_l' model for face detection and embedding extraction.
"""
import os
import numpy as np
from typing import Optional, List
import threading

# Lazy import to avoid loading heavy dependencies at module import
_face_app = None
_lock = threading.Lock()


def get_face_app():
    """
    Get or initialize the FaceAnalysis singleton.
    Thread-safe initialization.
    """
    global _face_app
    if _face_app is None:
        with _lock:
            if _face_app is None:
                try:
                    import insightface
                    from insightface.app import FaceAnalysis
                    
                    # Initialize FaceAnalysis with buffalo_l model
                    # This model provides good accuracy for face recognition
                    _face_app = FaceAnalysis(
                        name='buffalo_l',
                        providers=['CPUExecutionProvider']  # Use CPU for compatibility
                    )
                    # Prepare for detection with context size
                    _face_app.prepare(ctx_id=-1, det_size=(640, 640))
                except ImportError as e:
                    raise ImportError(
                        "InsightFace is not installed. Install it with: pip install insightface onnxruntime"
                    ) from e
                except Exception as e:
                    raise RuntimeError(
                        f"Failed to initialize FaceAnalysis: {e}. "
                        "This may be due to missing model files or incompatible dependencies."
                    ) from e
    return _face_app


def extract_embedding(image: np.ndarray) -> Optional[np.ndarray]:
    """
    Extract face embedding from an image using ArcFace.
    
    Args:
        image: BGR image as numpy array (OpenCV format)
        
    Returns:
        512-dimensional embedding vector or None if no face detected
    """
    app = get_face_app()
    faces = app.get(image)
    
    if len(faces) == 0:
        return None
    
    # Return embedding of the largest/first detected face
    # Embeddings are 512-dimensional vectors
    return faces[0].embedding


def extract_all_embeddings(image: np.ndarray) -> List[np.ndarray]:
    """
    Extract embeddings for all faces in an image.
    
    Args:
        image: BGR image as numpy array
        
    Returns:
        List of 512-dimensional embedding vectors
    """
    app = get_face_app()
    faces = app.get(image)
    return [face.embedding for face in faces]


def get_face_bbox(image: np.ndarray) -> Optional[np.ndarray]:
    """
    Get bounding box of the first detected face.
    
    Args:
        image: BGR image as numpy array
        
    Returns:
        Bounding box as [x1, y1, x2, y2] or None
    """
    app = get_face_app()
    faces = app.get(image)
    
    if len(faces) == 0:
        return None
    
    return faces[0].bbox


def get_face_landmarks(image: np.ndarray) -> Optional[np.ndarray]:
    """
    Get facial landmarks of the first detected face.
    
    Args:
        image: BGR image as numpy array
        
    Returns:
        Landmark points array or None
    """
    app = get_face_app()
    faces = app.get(image)
    
    if len(faces) == 0:
        return None
    
    return faces[0].landmark_2d_106 if hasattr(faces[0], 'landmark_2d_106') else faces[0].kps
