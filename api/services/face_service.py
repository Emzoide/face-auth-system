"""
Face Service Module
Orchestrates face recognition operations: embedding extraction and comparison.
"""
import numpy as np
from typing import Optional, Tuple

from ml.arcface_loader import extract_embedding, get_face_bbox
from ml.preprocess import decode_base64_image, validate_image, image_to_bytes
from ml.similarity import cosine_similarity, compare_faces, list_to_embedding


class FaceService:
    """
    Service class for face recognition operations.
    """
    
    def __init__(self, similarity_threshold: float = 0.5):
        """
        Initialize face service.
        
        Args:
            similarity_threshold: Threshold for face matching decision
        """
        self.similarity_threshold = similarity_threshold
    
    def process_base64_image(self, base64_string: str) -> Tuple[Optional[np.ndarray], str]:
        """
        Decode and validate a base64 image.
        
        Args:
            base64_string: Base64 encoded image
            
        Returns:
            Tuple of (image array or None, error message)
        """
        image = decode_base64_image(base64_string)
        if image is None:
            return None, "Failed to decode image"
        
        is_valid, message = validate_image(image)
        if not is_valid:
            return None, message
        
        return image, "OK"
    
    def extract_face_embedding(self, image: np.ndarray) -> Tuple[Optional[np.ndarray], str]:
        """
        Extract face embedding from image.
        
        Args:
            image: BGR image array
            
        Returns:
            Tuple of (embedding or None, error message)
        """
        embedding = extract_embedding(image)
        if embedding is None:
            return None, "No face detected in image"
        
        return embedding, "OK"
    
    def get_face_region(self, image: np.ndarray) -> Optional[np.ndarray]:
        """
        Get face bounding box from image.
        
        Args:
            image: BGR image array
            
        Returns:
            Bounding box array or None
        """
        return get_face_bbox(image)
    
    def compare_embeddings(
        self,
        embedding1: np.ndarray,
        embedding2: np.ndarray
    ) -> Tuple[bool, float]:
        """
        Compare two face embeddings.
        
        Args:
            embedding1: First embedding
            embedding2: Second embedding
            
        Returns:
            Tuple of (is_match, similarity_score)
        """
        return compare_faces(embedding1, embedding2, self.similarity_threshold)
    
    def calculate_similarity(
        self,
        embedding1: np.ndarray,
        embedding2: np.ndarray
    ) -> float:
        """
        Calculate similarity between two embeddings.
        
        Args:
            embedding1: First embedding
            embedding2: Second embedding
            
        Returns:
            Similarity score (0-1)
        """
        return cosine_similarity(embedding1, embedding2)
    
    def verify_face(
        self,
        probe_image_b64: str,
        gallery_embedding: list
    ) -> Tuple[bool, float, str]:
        """
        Verify a face against a stored embedding.
        
        Args:
            probe_image_b64: Base64 encoded probe image
            gallery_embedding: Stored embedding as list
            
        Returns:
            Tuple of (is_match, similarity, error_message)
        """
        # Decode probe image
        probe_image, err = self.process_base64_image(probe_image_b64)
        if probe_image is None:
            return False, 0.0, err
        
        # Extract probe embedding
        probe_embedding, err = self.extract_face_embedding(probe_image)
        if probe_embedding is None:
            return False, 0.0, err
        
        # Convert gallery embedding to numpy
        gallery_emb = list_to_embedding(gallery_embedding)
        
        # Compare
        is_match, similarity = self.compare_embeddings(probe_embedding, gallery_emb)
        
        return is_match, similarity, "OK"
    
    def register_face(
        self,
        image_b64: str
    ) -> Tuple[Optional[list], Optional[bytes], str]:
        """
        Process an image for registration.
        
        Args:
            image_b64: Base64 encoded image
            
        Returns:
            Tuple of (embedding as list, image bytes, error message)
        """
        # Decode image
        image, err = self.process_base64_image(image_b64)
        if image is None:
            return None, None, err
        
        # Extract embedding
        embedding, err = self.extract_face_embedding(image)
        if embedding is None:
            return None, None, err
        
        # Convert image to bytes for storage
        image_bytes = image_to_bytes(image)
        
        # Convert embedding to list for database
        embedding_list = embedding.tolist()
        
        return embedding_list, image_bytes, "OK"


# Global service instance
_face_service = None


def get_face_service(threshold: float = 0.5) -> FaceService:
    """Get or create face service singleton."""
    global _face_service
    if _face_service is None:
        _face_service = FaceService(similarity_threshold=threshold)
    return _face_service
