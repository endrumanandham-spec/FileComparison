"""
GPU utilities for CUDA-accelerated processing using CuPy.

This module handles GPU detection, memory management, and array conversion
between NumPy (CPU) and CuPy (GPU) formats.
"""

import logging
from typing import Optional, Tuple
import numpy as np

logger = logging.getLogger(__name__)

# Try to import CuPy for GPU support
_GPU_AVAILABLE = False
_CUPY_MODULE = None

try:
    import cupy as cp
    from cupy.cuda import runtime
    _GPU_AVAILABLE = True
    _CUPY_MODULE = cp
    logger.info("CuPy successfully imported - GPU acceleration available")
except ImportError:
    logger.warning("CuPy not available - GPU acceleration disabled. "
                   "Install cupy-cuda12x for GPU support.")
except Exception as e:
    logger.warning(f"GPU detection failed: {e} - falling back to CPU")


def is_gpu_available() -> bool:
    """
    Check if GPU is available and properly initialized.
    
    Returns:
        bool: True if GPU is available and ready for use
    """
    return _GPU_AVAILABLE


def get_available_gpu_memory() -> float:
    """
    Get available GPU memory in MB.
    
    Returns:
        float: Available GPU memory in MB, or 0 if GPU unavailable
    """
    if not _GPU_AVAILABLE:
        return 0.0
    
    try:
        # Get memory pool stats
        mempool = _CUPY_MODULE.get_default_memory_pool()
        available = runtime.Device().mem_info[0] / (1024 * 1024)  # Convert to MB
        return available
    except Exception as e:
        logger.error(f"Failed to get GPU memory info: {e}")
        return 0.0


def get_total_gpu_memory() -> float:
    """
    Get total GPU memory in MB.
    
    Returns:
        float: Total GPU memory in MB, or 0 if GPU unavailable
    """
    if not _GPU_AVAILABLE:
        return 0.0
    
    try:
        total = runtime.Device().mem_info[1] / (1024 * 1024)  # Convert to MB
        return total
    except Exception as e:
        logger.error(f"Failed to get total GPU memory: {e}")
        return 0.0


def get_gpu_memory_usage() -> float:
    """
    Get current GPU memory usage in MB.
    
    Returns:
        float: GPU memory usage in MB, or 0 if GPU unavailable
    """
    total = get_total_gpu_memory()
    available = get_available_gpu_memory()
    return max(0, total - available)


def should_use_gpu(num_rows: int, gpu_memory_threshold_mb: int = 512,
                   gpu_row_threshold: int = 100_000) -> bool:
    """
    Determine whether GPU acceleration should be used based on data size and memory.
    
    Args:
        num_rows (int): Number of rows in dataset
        gpu_memory_threshold_mb (int): Minimum available GPU memory in MB
        gpu_row_threshold (int): Minimum rows to justify GPU overhead
    
    Returns:
        bool: True if GPU should be used for this dataset
    """
    if not is_gpu_available():
        return False
    
    # GPU is only beneficial for large datasets
    if num_rows < gpu_row_threshold:
        return False
    
    # Check if enough GPU memory is available
    available_gpu_mb = get_available_gpu_memory()
    if available_gpu_mb < gpu_memory_threshold_mb:
        logger.warning(
            f"Insufficient GPU memory: {available_gpu_mb:.1f}MB available, "
            f"need {gpu_memory_threshold_mb}MB"
        )
        return False
    
    return True


def numpy_to_cupy(arr: np.ndarray) -> 'cp.ndarray':
    """
    Convert NumPy array to CuPy array (copy to GPU).
    
    Args:
        arr (np.ndarray): NumPy array
    
    Returns:
        cp.ndarray: CuPy array on GPU (or original if GPU unavailable)
    """
    if not _GPU_AVAILABLE:
        logger.debug("GPU not available, returning NumPy array")
        return arr
    
    try:
        gpu_arr = _CUPY_MODULE.asarray(arr)
        logger.debug(f"Copied array {arr.shape} to GPU")
        return gpu_arr
    except Exception as e:
        logger.error(f"Failed to copy array to GPU: {e}")
        return arr


def cupy_to_numpy(gpu_arr) -> np.ndarray:
    """
    Convert CuPy array to NumPy array (copy from GPU to CPU).
    
    Args:
        gpu_arr: CuPy array or NumPy array
    
    Returns:
        np.ndarray: NumPy array on CPU
    """
    if not _GPU_AVAILABLE:
        # Already a NumPy array
        if isinstance(gpu_arr, np.ndarray):
            return gpu_arr
        # Fallback to conversion
        return np.asarray(gpu_arr)
    
    try:
        # Check if it's a CuPy array
        if isinstance(gpu_arr, _CUPY_MODULE.ndarray):
            cpu_arr = _CUPY_MODULE.asnumpy(gpu_arr)
            logger.debug(f"Copied array {gpu_arr.shape} from GPU to CPU")
            return cpu_arr
        else:
            # Already NumPy
            return gpu_arr
    except Exception as e:
        logger.error(f"Failed to copy array from GPU: {e}")
        if isinstance(gpu_arr, np.ndarray):
            return gpu_arr
        return np.asarray(gpu_arr)


def split_array_for_gpu(arr: np.ndarray, chunk_size: int) -> list:
    """
    Split array into chunks suitable for GPU processing.
    
    Args:
        arr (np.ndarray): Input array (rows × columns)
        chunk_size (int): Number of rows per chunk
    
    Returns:
        list: List of NumPy arrays, each with at most chunk_size rows
    """
    if len(arr) <= chunk_size:
        return [arr]
    
    chunks = []
    for i in range(0, len(arr), chunk_size):
        chunks.append(arr[i:i + chunk_size])
    
    logger.debug(f"Split array {arr.shape} into {len(chunks)} chunks")
    return chunks


def concatenate_arrays(arrays: list, use_gpu: bool = False):
    """
    Concatenate multiple arrays along rows.
    
    Args:
        arrays (list): List of NumPy or CuPy arrays
        use_gpu (bool): If True and GPU available, concatenate on GPU
    
    Returns:
        Array (NumPy or CuPy depending on use_gpu)
    """
    if not arrays:
        return None
    
    if use_gpu and _GPU_AVAILABLE:
        try:
            gpu_arrays = [numpy_to_cupy(arr) if isinstance(arr, np.ndarray) else arr
                         for arr in arrays]
            result = _CUPY_MODULE.vstack(gpu_arrays)
            logger.debug(f"Concatenated {len(arrays)} arrays on GPU")
            return result
        except Exception as e:
            logger.error(f"GPU concatenation failed: {e}, falling back to CPU")
    
    # CPU fallback
    result = np.vstack(arrays)
    logger.debug(f"Concatenated {len(arrays)} arrays on CPU")
    return result


def get_gpu_info() -> dict:
    """
    Get detailed GPU information.
    
    Returns:
        dict: GPU info or empty dict if GPU unavailable
    """
    if not _GPU_AVAILABLE:
        return {"gpu_available": False}
    
    try:
        device = runtime.Device()
        total_mem = device.mem_info[1]
        available_mem = device.mem_info[0]
        
        return {
            "gpu_available": True,
            "device_name": device.id,
            "total_memory_mb": total_mem / (1024 * 1024),
            "available_memory_mb": available_mem / (1024 * 1024),
            "used_memory_mb": (total_mem - available_mem) / (1024 * 1024),
            "compute_capability": f"{device.attributes['ComputeCapabilityMajor']}."
                                 f"{device.attributes['ComputeCapabilityMinor']}"
        }
    except Exception as e:
        logger.error(f"Failed to get GPU info: {e}")
        return {"gpu_available": False, "error": str(e)}


def clear_gpu_cache():
    """Clear GPU memory cache to free up space."""
    if not _GPU_AVAILABLE:
        return
    
    try:
        mempool = _CUPY_MODULE.get_default_memory_pool()
        mempool.free_all_blocks()
        logger.debug("GPU memory cache cleared")
    except Exception as e:
        logger.error(f"Failed to clear GPU cache: {e}")


def estimate_gpu_memory_needed(num_rows: int, num_cols: int,
                               dtype_size_bytes: int = 8) -> float:
    """
    Estimate GPU memory needed for processing.
    
    Args:
        num_rows (int): Number of rows
        num_cols (int): Number of columns
        dtype_size_bytes (int): Size of each element (default 8 for float64)
    
    Returns:
        float: Estimated memory needed in MB
    """
    # Assume we need at least 2 copies (original + working)
    bytes_needed = num_rows * num_cols * dtype_size_bytes * 2
    mb_needed = bytes_needed / (1024 * 1024)
    return mb_needed
