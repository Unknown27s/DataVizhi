"""
Input validation utilities for DataAADHAR
Provides validation functions for dataframes and analysis parameters
"""

import pandas as pd
import numpy as np
from typing import Tuple, List, Optional

from config import (
    MIN_ROWS_FOR_ANALYSIS,
    MIN_NUMERIC_COLS,
    MIN_ROWS_FOR_FORECAST,
    MIN_ROWS_FOR_CLUSTERING,
)
from utils.logger import get_logger

logger = get_logger(__name__)


class ValidationError(Exception):
    """Custom exception for validation errors"""
    pass


def validate_dataframe(df: pd.DataFrame, name: str = "Data") -> Tuple[bool, str]:
    """
    Validate basic dataframe structure and content
    
    Args:
        df: DataFrame to validate
        name: Name of dataframe for error messages
        
    Returns:
        Tuple[bool, str]: (is_valid, message)
    """
    try:
        if df is None or df.empty:
            return False, f"{name} is empty"
        
        if len(df) < MIN_ROWS_FOR_ANALYSIS:
            return False, f"{name} has only {len(df)} rows, minimum {MIN_ROWS_FOR_ANALYSIS} required"
        
        if df.shape[1] == 0:
            return False, f"{name} has no columns"
        
        # Check for all null columns
        all_null_cols = df.columns[df.isnull().all()].tolist()
        if all_null_cols:
            return False, f"{name} has completely null columns: {all_null_cols}"
        
        logger.info(f"[OK] {name} validation passed: {len(df)} rows, {len(df.columns)} columns")
        return True, "Valid"
        
    except Exception as e:
        return False, f"Error validating {name}: {str(e)}"


def validate_numeric_data(df: pd.DataFrame) -> Tuple[bool, str, List[str]]:
    """
    Validate that dataframe has sufficient numeric columns
    
    Args:
        df: DataFrame to validate
        
    Returns:
        Tuple[bool, str, List[str]]: (is_valid, message, numeric_columns)
    """
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    
    if len(numeric_cols) < MIN_NUMERIC_COLS:
        return False, f"Need at least {MIN_NUMERIC_COLS} numeric columns, found {len(numeric_cols)}", []
    
    logger.info(f"[OK] Found {len(numeric_cols)} numeric columns: {numeric_cols}")
    return True, "Valid", numeric_cols


def validate_time_column(df: pd.DataFrame, time_col: str) -> Tuple[bool, str]:
    """
    Validate that a column can be used as time column
    
    Args:
        df: DataFrame containing the column
        time_col: Name of time column
        
    Returns:
        Tuple[bool, str]: (is_valid, message)
    """
    try:
        if time_col not in df.columns:
            return False, f"Column '{time_col}' not found in dataframe"
        
        # Try to parse as datetime
        pd.to_datetime(df[time_col], errors='coerce')
        
        # Check how many dates could be parsed
        valid_dates = pd.to_datetime(df[time_col], errors='coerce').notna().sum()
        valid_ratio = valid_dates / len(df)
        
        if valid_ratio < 0.8:
            return False, f"Only {valid_ratio*100:.1f}% of '{time_col}' could be parsed as dates"
        
        logger.info(f"[OK] Time column '{time_col}' is valid ({valid_ratio*100:.1f}% parseable)")
        return True, "Valid"
        
    except Exception as e:
        return False, f"Error validating time column: {str(e)}"


def validate_forecast_readiness(df: pd.DataFrame, time_col: str, value_col: str) -> Tuple[bool, str]:
    """
    Validate that data is suitable for time series forecasting
    
    Args:
        df: DataFrame to validate
        time_col: Time column name
        value_col: Value column name
        
    Returns:
        Tuple[bool, str]: (is_valid, message)
    """
    try:
        if value_col not in df.columns:
            return False, f"Value column '{value_col}' not found"
        
        if len(df) < MIN_ROWS_FOR_FORECAST:
            return False, f"Need at least {MIN_ROWS_FOR_FORECAST} rows for forecasting, have {len(df)}"
        
        # Check if value column is numeric
        if not pd.api.types.is_numeric_dtype(df[value_col]):
            return False, f"Column '{value_col}' is not numeric"
        
        # Check for sufficient non-null values
        non_null_ratio = df[value_col].notna().sum() / len(df)
        if non_null_ratio < 0.8:
            return False, f"Column '{value_col}' is only {non_null_ratio*100:.1f}% non-null, need 80%+"
        
        logger.info(f"[OK] Data is ready for forecasting ({len(df)} rows, {non_null_ratio*100:.1f}% complete)")
        return True, "Ready for forecasting"
        
    except Exception as e:
        return False, f"Error validating forecast readiness: {str(e)}"


def validate_clustering_readiness(df: pd.DataFrame, numeric_cols: List[str]) -> Tuple[bool, str]:
    """
    Validate that data is suitable for clustering analysis
    
    Args:
        df: DataFrame to validate
        numeric_cols: List of numeric columns to use
        
    Returns:
        Tuple[bool, str]: (is_valid, message)
    """
    try:
        if len(df) < MIN_ROWS_FOR_CLUSTERING:
            return False, f"Need at least {MIN_ROWS_FOR_CLUSTERING} rows for clustering, have {len(df)}"
        
        if not numeric_cols:
            return False, "No numeric columns available for clustering"
        
        # Check for sufficient variance (avoid constant columns)
        for col in numeric_cols:
            if df[col].std() == 0:
                return False, f"Column '{col}' has no variance (constant values)"
        
        logger.info(f"[OK] Data is ready for clustering ({len(df)} rows, {len(numeric_cols)} features)")
        return True, "Ready for clustering"
        
    except Exception as e:
        return False, f"Error validating clustering readiness: {str(e)}"


def validate_categorical_column(df: pd.DataFrame, cat_col: str) -> Tuple[bool, str]:
    """
    Validate that a column is suitable for categorical analysis
    
    Args:
        df: DataFrame containing the column
        cat_col: Name of categorical column
        
    Returns:
        Tuple[bool, str]: (is_valid, message)
    """
    try:
        if cat_col not in df.columns:
            return False, f"Column '{cat_col}' not found"
        
        # Check number of unique values
        unique_count = df[cat_col].nunique()
        
        if unique_count < 2:
            return False, f"Column '{cat_col}' has only 1 unique value"
        
        if unique_count > 100:
            return False, f"Column '{cat_col}' has {unique_count} unique values (too many for meaningful categories)"
        
        logger.info(f"[OK] Categorical column '{cat_col}' is valid ({unique_count} unique values)")
        return True, "Valid"
        
    except Exception as e:
        return False, f"Error validating categorical column: {str(e)}"


def get_suitable_analyses(df: pd.DataFrame, time_col: Optional[str] = None) -> dict:
    """
    Determine which analyses are suitable for the given data
    
    Args:
        df: DataFrame to analyze
        time_col: Optional time column name
        
    Returns:
        dict: Mapping of analysis type to (is_suitable, reason)
    """
    results = {}
    
    # Check basic validity
    is_valid, msg = validate_dataframe(df)
    if not is_valid:
        return {"all": (False, msg)}
    
    # Check numeric columns
    has_numeric, _, numeric_cols = validate_numeric_data(df)
    
    # Forecasting - needs time column
    if time_col:
        is_ready, msg = validate_forecast_readiness(df, time_col, numeric_cols[0] if numeric_cols else None)
        results["forecasting"] = (is_ready, msg)
    else:
        results["forecasting"] = (False, "No time column provided")
    
    # Clustering - needs numeric data
    is_ready, msg = validate_clustering_readiness(df, numeric_cols)
    results["clustering"] = (is_ready, msg)
    
    # Anomaly detection - needs numeric data
    results["anomaly_detection"] = (has_numeric, "Requires numeric data")
    
    # Trend analysis - needs time column and numeric data
    if time_col and has_numeric:
        results["trend_analysis"] = (True, "Suitable for trend analysis")
    else:
        results["trend_analysis"] = (False, "Requires time column and numeric data")
    
    return results


def sanitize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """
    Sanitize dataframe column names for compatibility
    
    Args:
        df: DataFrame with column names to sanitize
        
    Returns:
        pd.DataFrame: DataFrame with cleaned column names
    """
    # Remove leading/trailing whitespace
    df.columns = df.columns.str.strip()
    
    # Replace special characters with underscores
    df.columns = df.columns.str.replace(r'[^\w\s]', '_', regex=True)
    
    # Replace spaces with underscores
    df.columns = df.columns.str.replace(r'\s+', '_', regex=True)
    
    # Remove duplicate underscores
    df.columns = df.columns.str.replace(r'_+', '_', regex=True)
    
    logger.info(f"Sanitized column names: {df.columns.tolist()}")
    
    return df
