"""
Similarity Calculation Module
Implements cosine similarity for face embedding comparison.
"""
import numpy as np
from typing import Optional


def cosine_similarity(embedding1: np.ndarray, embedding2: np.ndarray) -> float:
    """
    Calculate cosine similarity between two embeddings.
    
    Args:
        embedding1: First embedding vector
        embedding2: Second embedding vector
        
    Returns:
        Similarity score between -1 and 1 (higher = more similar)
    """
    # Normalize vectors
    norm1 = np.linalg.norm(embedding1)
    norm2 = np.linalg.norm(embedding2)
    
    if norm1 == 0 or norm2 == 0:
        return 0.0
    
    # Compute cosine similarity
    similarity = np.dot(embedding1, embedding2) / (norm1 * norm2)
    
    return float(similarity)


def euclidean_distance(embedding1: np.ndarray, embedding2: np.ndarray) -> float:
    """
    Calculate Euclidean distance between two embeddings.
    
    Args:
        embedding1: First embedding vector
        embedding2: Second embedding vector
        
    Returns:
        Distance (lower = more similar)
    """
    return float(np.linalg.norm(embedding1 - embedding2))


def normalize_embedding(embedding: np.ndarray) -> np.ndarray:
    """
    L2 normalize an embedding vector.
    
    Args:
        embedding: Input embedding
        
    Returns:
        Normalized embedding
    """
    norm = np.linalg.norm(embedding)
    if norm == 0:
        return embedding
    return embedding / norm


def compare_faces(
    embedding1: np.ndarray, 
    embedding2: np.ndarray,
    threshold: float = 0.5
) -> tuple:
    """
    Compare two face embeddings and determine if they match.
    
    Args:
        embedding1: First face embedding
        embedding2: Second face embedding
        threshold: Similarity threshold for match decision
        
    Returns:
        Tuple of (is_match: bool, similarity: float)
    """
    similarity = cosine_similarity(embedding1, embedding2)
    is_match = similarity >= threshold
    
    return is_match, round(similarity, 4)


def embedding_to_list(embedding: np.ndarray) -> list:
    """
    Convert numpy embedding to Python list for JSON serialization.
    
    Args:
        embedding: Numpy array embedding
        
    Returns:
        Python list
    """
    return embedding.tolist()


def list_to_embedding(embedding_list: list) -> np.ndarray:
    """
    Convert Python list back to numpy embedding.
    
    Args:
        embedding_list: Python list
        
    Returns:
        Numpy array
    """
    return np.array(embedding_list, dtype=np.float32)


def batch_compare(
    query_embedding: np.ndarray,
    embeddings: list,
    threshold: float = 0.5
) -> list:
    """
    Compare a query embedding against multiple embeddings.
    
    Args:
        query_embedding: Query face embedding
        embeddings: List of embeddings to compare against
        threshold: Similarity threshold
        
    Returns:
        List of (index, similarity, is_match) tuples sorted by similarity
    """
    results = []
    for i, emb in enumerate(embeddings):
        is_match, similarity = compare_faces(query_embedding, emb, threshold)
        results.append((i, similarity, is_match))
    
    # Sort by similarity descending
    results.sort(key=lambda x: x[1], reverse=True)
    
    return results
