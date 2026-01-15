"""
Schema Analysis Module for DataAADHAR
Automatically detects column types, roles, and data characteristics
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional

from config import DATE_DETECTION_SAMPLE_ROWS
from utils.logger import get_logger

logger = get_logger(__name__)


def analyze_schema(df: pd.DataFrame) -> Dict:
    """
    Analyze dataframe structure to identify column roles and data characteristics.
    
    Detects:
    - Time columns (datetime types or parseable date columns)
    - Numeric columns (for analysis)
    - Categorical columns (for grouping)
    - Geographic columns (for regional analysis)
    - ID columns (excluded from analysis)
    
    Args:
        df: Pandas DataFrame to analyze
        
    Returns:
        dict with keys:
            - 'time_column': Name of primary time column (or None)
            - 'numeric_columns': List of numeric feature columns
            - 'categorical_columns': List of categorical columns
            - 'geo_columns': Geographic/location columns
            - 'id_columns': ID/reference columns (excluded from analysis)
            - 'summary_stats': Statistical summaries per column
    """
    logger.info("Starting schema analysis...")
    
    schema = {
        "time_column": None,
        "numeric_columns": [],
        "categorical_columns": [],
        "geo_columns": [],
        "id_columns": [],
        "summary_stats": {}
    }
    
    # ====== 1. DETECT TIME COLUMN ======
    schema["time_column"] = _detect_time_column(df)
    if schema["time_column"]:
        logger.info(f"  [OK] Time column detected: {schema['time_column']}")
    else:
        logger.info("  - No time column detected")
    
    # ====== 2. IDENTIFY ID COLUMNS ======
    # Must be done first to exclude them from other categories
    id_keywords = ['pincode', 'pin_code', 'zip', 'mobile', 'phone', 'id', 'aadhar', 'uid', 'code']
    schema["id_columns"] = [col for col in df.columns if any(k in col.lower() for k in id_keywords)]
    logger.info(f"  [OK] Identified {len(schema['id_columns'])} ID columns (excluded from analysis)")
    
    # ====== 3. IDENTIFY NUMERIC COLUMNS ======
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    
    # Remove ID and time columns
    numeric_cols = [c for c in numeric_cols if c not in schema["id_columns"] and c != schema["time_column"]]
    
    schema["numeric_columns"] = numeric_cols
    logger.info(f"  [OK] Found {len(numeric_cols)} numeric columns: {numeric_cols[:5]}...")
    
    # ====== 4. IDENTIFY CATEGORICAL COLUMNS ======
    categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
    
    # Remove ID and time columns
    categorical_cols = [c for c in categorical_cols if c not in schema["id_columns"] and c != schema["time_column"]]
    
    schema["categorical_columns"] = categorical_cols
    logger.info(f"  [OK] Found {len(categorical_cols)} categorical columns: {categorical_cols[:5]}...")
    
    # ====== 5. DETECT GEOGRAPHIC COLUMNS ======
    geo_keywords = ['state', 'district', 'city', 'country', 'pincode', 'zip', 'lat', 'lon', 'region', 'area', 'place']
    geo_cols = [col for col in df.columns if any(keyword in col.lower() for keyword in geo_keywords)]
    schema["geo_columns"] = geo_cols
    logger.info(f"  [OK] Found {len(geo_cols)} geographic columns: {geo_cols}")
    
    # ====== 6. COMPUTE SUMMARY STATISTICS ======
    _compute_summary_stats(df, schema)
    
    logger.info("[OK] Schema analysis complete")
    return schema


def _detect_time_column(df: pd.DataFrame) -> Optional[str]:
    """
    Detect time column using multiple strategies.
    
    Strategy 1: Check for explicit datetime types
    Strategy 2: Check column names for date/time keywords
    Strategy 3: Attempt to parse object columns as dates
    
    Args:
        df: DataFrame to analyze
        
    Returns:
        str: Name of time column, or None if not found
    """
    # ===== Strategy 1: Explicit datetime type =====
    datetime_cols = [col for col in df.columns if pd.api.types.is_datetime64_any_dtype(df[col])]
    if datetime_cols:
        return datetime_cols[0]
    
    # ===== Strategy 2: Check column name keywords =====
    date_keywords = ['date', 'time', 'timestamp', 'year', 'month', 'day']
    for col in df.columns:
        if any(k in col.lower() for k in date_keywords):
            # Try to parse this column
            if _is_date_column(df, col):
                return col
    
    # ===== Strategy 3: Try parsing all object/int columns =====
    # Sample multiple random rows, not just first 100
    for col in df.select_dtypes(include=['object', 'int64', 'int32']).columns:
        if _is_date_column(df, col):
            return col
    
    return None


def _is_date_column(df: pd.DataFrame, col: str, sample_size: Optional[int] = None) -> bool:
    """
    Check if a column can be successfully parsed as dates.
    
    Uses random sampling to avoid bias toward file start/end.
    
    Args:
        df: DataFrame containing the column
        col: Column name to test
        sample_size: Number of rows to sample (default: config)
        
    Returns:
        bool: True if column is parseable as dates
    """
    sample_size = sample_size or DATE_DETECTION_SAMPLE_ROWS
    
    try:
        # Sample rows strategically
        if len(df) <= sample_size:
            sample = df[col].dropna()
        else:
            # Mix of start, middle, end, and random samples
            indices = np.concatenate([
                np.arange(0, min(20, len(df))),  # First 20
                np.arange(len(df) // 2 - 10, len(df) // 2 + 10),  # Middle 20
                np.arange(len(df) - 20, len(df)),  # Last 20
                np.random.choice(len(df), min(sample_size - 60, len(df)), replace=False)  # Random
            ])
            sample = df[col].iloc[np.unique(indices)].dropna()
        
        if len(sample) == 0:
            return False
        
        # Try to parse as datetime
        parsed = pd.to_datetime(sample, dayfirst=True, errors='coerce')
        
        # If >80% parseable, consider it a date column
        parse_ratio = parsed.notna().sum() / len(sample)
        
        return parse_ratio > 0.8
        
    except Exception:
        return False


def _compute_summary_stats(df: pd.DataFrame, schema: Dict) -> None:
    """
    Compute summary statistics for each column.
    
    Args:
        df: DataFrame
        schema: Schema dict to populate with stats
    """
    try:
        # Numeric columns: mean, std, min, max
        for col in schema["numeric_columns"]:
            try:
                schema["summary_stats"][col] = {
                    "mean": float(df[col].mean()),
                    "median": float(df[col].median()),
                    "std": float(df[col].std()),
                    "min": float(df[col].min()),
                    "max": float(df[col].max()),
                    "missing": int(df[col].isnull().sum())
                }
            except Exception as e:
                logger.warning(f"Could not compute stats for {col}: {e}")
                schema["summary_stats"][col] = {"error": str(e)}
        
        # Categorical columns: cardinality, mode, missing
        for col in schema["categorical_columns"]:
            try:
                mode_value = df[col].mode()
                schema["summary_stats"][col] = {
                    "cardinality": int(df[col].nunique()),
                    "mode": str(mode_value[0]) if len(mode_value) > 0 else None,
                    "missing": int(df[col].isnull().sum())
                }
            except Exception as e:
                logger.warning(f"Could not compute stats for {col}: {e}")
                schema["summary_stats"][col] = {"error": str(e)}
        
    except Exception as e:
        logger.error(f"Error computing summary statistics: {e}")
