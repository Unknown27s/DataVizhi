"""
Data Ingestion Module for DataAADHAR
Handles loading and preprocessing of CSV and Excel files
"""

import pandas as pd
import numpy as np
import os
from typing import Optional

from config import MAX_ROWS_FOR_ANALYSIS, DATA_SAMPLE_SIZE
from utils.logger import get_logger
from utils.validators import sanitize_column_names

logger = get_logger(__name__)


def load_file(file) -> pd.DataFrame:
    """
    Load CSV or Excel file with intelligent sampling for large files.
    
    Features:
    - Supports CSV and Excel (.xlsx, .xls) formats
    - Handles files larger than RAM via sampling
    - Cleans and validates column names
    - Error handling and logging
    
    Args:
        file: File path (str) or file-like object (Streamlit UploadedFile)
        
    Returns:
        pd.DataFrame: Loaded and preprocessed data
        
    Raises:
        ValueError: If file cannot be processed
        FileNotFoundError: If file path doesn't exist
    """
    try:
        # ====== Determine filename and format ======
        filename = _get_filename(file)
        logger.info(f"Loading file: {filename}")
        
        # Determine file type
        if filename.lower().endswith('.csv'):
            df = _load_csv(file)
        elif filename.lower().endswith(('.xlsx', '.xls')):
            df = _load_excel(file)
        else:
            raise ValueError(f"Unsupported file format: {filename}")
        
        # ====== Validation ======
        if df is None or df.empty:
            raise ValueError("File contains no data")
        
        logger.info(f"Initial data shape: {df.shape}")
        
        # ====== Sampling for large files ======
        if len(df) > MAX_ROWS_FOR_ANALYSIS:
            logger.warning(f"File has {len(df)} rows, sampling to {MAX_ROWS_FOR_ANALYSIS}")
            df = df.sample(n=MAX_ROWS_FOR_ANALYSIS, random_state=42)
        
        # ====== Cleaning ======
        df = _clean_dataframe(df)
        
        logger.info(f"[OK] File loaded successfully: {df.shape}")
        return df
        
    except Exception as e:
        logger.error(f"Error loading file: {type(e).__name__}: {e}")
        raise ValueError(f"Failed to process file: {str(e)}")


def _get_filename(file) -> str:
    """Extract filename from file path or file-like object"""
    if isinstance(file, str):
        if not os.path.exists(file):
            raise FileNotFoundError(f"File not found: {file}")
        return os.path.basename(file)
    elif hasattr(file, 'name'):
        return file.name
    else:
        return "uploaded_file"


def _load_csv(file) -> Optional[pd.DataFrame]:
    """Load CSV file with error handling"""
    try:
        df = pd.read_csv(file, on_bad_lines='skip', low_memory=False)
        logger.info(f"CSV loaded: {len(df)} rows, {len(df.columns)} columns")
        return df
    except MemoryError:
        logger.warning("Memory error on full read, using chunked loading...")
        return _load_csv_chunked(file)
    except Exception as e:
        logger.error(f"Error loading CSV: {e}")
        raise


def _load_csv_chunked(file, chunk_size: int = 100000) -> Optional[pd.DataFrame]:
    """Load CSV in chunks to avoid memory issues"""
    try:
        chunks = []
        
        if hasattr(file, 'seek'):
            file.seek(0)
        
        for chunk_idx, chunk in enumerate(pd.read_csv(
            file,
            chunksize=chunk_size,
            on_bad_lines='skip',
            low_memory=False
        )):
            chunks.append(chunk)
            if chunk_idx >= 500:  # Safety limit: ~50M rows
                logger.warning("Reached chunk limit during loading")
                break
        
        if not chunks:
            return None
        
        df = pd.concat(chunks, ignore_index=True)
        logger.info(f"CSV loaded (chunked): {len(df)} rows from {len(chunks)} chunks")
        return df
        
    except Exception as e:
        logger.error(f"Error in chunked CSV loading: {e}")
        raise


def _load_excel(file) -> Optional[pd.DataFrame]:
    """Load Excel file with error handling"""
    try:
        df = pd.read_excel(file)
        logger.info(f"Excel loaded: {len(df)} rows, {len(df.columns)} columns")
        return df
    except Exception as e:
        logger.error(f"Error loading Excel: {e}")
        raise


def _clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Clean and standardize dataframe"""
    try:
        df = df.copy()
        
        # Remove whitespace from column names
        df.columns = df.columns.str.strip()
        
        # Sanitize column names
        df = sanitize_column_names(df)
        
        # Remove completely empty rows and columns
        df = df.dropna(how='all')
        df = df.dropna(axis=1, how='all')
        
        # Remove exact duplicates
        initial_rows = len(df)
        df = df.drop_duplicates()
        dropped = initial_rows - len(df)
        
        if dropped > 0:
            logger.info(f"Removed {dropped} duplicate rows")
        
        return df
        
    except Exception as e:
        logger.error(f"Error cleaning dataframe: {e}")
        raise
