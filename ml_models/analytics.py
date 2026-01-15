"""
Analytics and Trend Detection Module for DataAADHAR
Provides trend metrics, change point detection using CUSUM, and statistical analysis
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional
from scipy import stats

from config import (
    TREND_SLOPE_MIN,
    ROLLING_WINDOW_PERCENT,
    ROLLING_WINDOW_MIN,
    CHANGE_POINT_METHOD,
    CHANGE_POINT_THRESHOLD,
    CHANGE_POINT_DRIFT,
    CHANGE_POINT_THRESHOLD_PARAM,
)
from utils.logger import get_logger

logger = get_logger(__name__)


def calculate_trend_metrics(
    series: pd.Series,
    period_label: str = "Period"
) -> Optional[Dict[str, any]]:
    """
    Calculate comprehensive trend metrics for a time series.
    
    Computes:
    - Slope (linear regression)
    - Direction (Up/Down/Flat)
    - Strength (based on R² value)
    - Growth rate (% change from start to end)
    - Latest value
    
    Args:
        series: Pandas Series with numeric values
        period_label: Label for the period (for logging)
        
    Returns:
        dict with keys: slope, direction, strength, growth_rate_pct, r_squared, latest_value
        None if series too short
    """
    if len(series) < 2:
        logger.warning(f"Series too short for trend analysis: {len(series)} points")
        return None
    
    try:
        # ====== Linear Regression ======
        # X: time indices, Y: values
        y = series.values.astype(float)
        x = np.arange(len(y))
        
        slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
        r_squared = r_value ** 2
        
        # ====== Growth Rate ======
        start_val = series.iloc[0]
        end_val = series.iloc[-1]
        
        if start_val == 0:
            growth_rate = 0.0
        else:
            growth_rate = ((end_val - start_val) / start_val) * 100
        
        # ====== Direction (based on slope) ======
        if slope > TREND_SLOPE_MIN:
            direction = "Up"
        elif slope < -TREND_SLOPE_MIN:
            direction = "Down"
        else:
            direction = "Flat"
        
        # ====== Strength (based on R² and consistency) ======
        if r_squared > 0.7:
            strength = "Strong"
        elif r_squared > 0.3:
            strength = "Medium"
        else:
            strength = "Weak"
        
        # ====== Statistical Significance ======
        # P-value from linear regression
        is_significant = p_value < 0.05
        
        logger.info(
            f"Trend metrics: slope={slope:.4f}, r²={r_squared:.3f}, "
            f"growth={growth_rate:.1f}%, direction={direction}, strength={strength}"
        )
        
        return {
            "slope": round(slope, 6),
            "intercept": round(intercept, 6),
            "direction": direction,
            "strength": strength,
            "growth_rate_pct": round(growth_rate, 2),
            "r_squared": round(r_squared, 3),
            "p_value": round(p_value, 6),
            "is_significant": is_significant,
            "latest_value": float(end_val),
            "start_value": float(start_val),
            "num_points": len(series)
        }
        
    except Exception as e:
        logger.error(f"Error calculating trend metrics: {e}")
        return None


def detect_change_points(
    series: pd.Series,
    method: Optional[str] = None,
    window: Optional[int] = None
) -> List[any]:
    """
    Detect change points (structural breaks) in time series data.
    
    Uses CUSUM (Cumulative Sum Control Chart) algorithm:
    - Statistical approach to detect mean shifts
    - More robust than simple threshold methods
    - Based on cumulative sum of standardized deviations
    
    Args:
        series: Pandas Series with numeric values
        method: "cusum" or "threshold" (defaults to config)
        window: Rolling window size (defaults to ~10% of data)
        
    Returns:
        List of indices/dates where change points are detected
    """
    if len(series) < 10:
        logger.warning(f"Series too short for change point detection: {len(series)} points")
        return []
    
    method = method or CHANGE_POINT_METHOD
    
    try:
        if method == "cusum":
            return _detect_change_points_cusum(series, window)
        else:
            return _detect_change_points_threshold(series, window)
    except Exception as e:
        logger.error(f"Change point detection failed: {e}")
        return []


def _detect_change_points_cusum(series: pd.Series, window: Optional[int] = None) -> List[any]:
    """
    Detect change points using CUSUM algorithm.
    
    CUSUM tracks cumulative deviations from the mean.
    A change point is where the cumulative sum shows significant drift.
    
    Args:
        series: Time series data
        window: Smoothing window (optional)
        
    Returns:
        List of indices where changes are detected
    """
    y = series.values.astype(float)
    mean = np.mean(y)
    std = np.std(y)
    
    if std == 0:
        logger.warning("Series has zero variance, no change points detected")
        return []
    
    # Standardize
    z = (y - mean) / std
    
    # CUSUM parameters
    drift = CHANGE_POINT_DRIFT / 100.0  # Convert % to decimal
    threshold = CHANGE_POINT_THRESHOLD_PARAM
    
    # Upper and lower cumulative sums
    cusum_pos = np.zeros(len(z))
    cusum_neg = np.zeros(len(z))
    
    for t in range(1, len(z)):
        # Positive CUSUM: detects upward shifts
        cusum_pos[t] = max(0, cusum_pos[t-1] + z[t] - drift)
        # Negative CUSUM: detects downward shifts
        cusum_neg[t] = min(0, cusum_neg[t-1] + z[t] + drift)
    
    # Find change points where CUSUM exceeds threshold
    change_mask = (np.abs(cusum_pos) > threshold) | (np.abs(cusum_neg) > threshold)
    change_indices = np.where(change_mask)[0]
    
    # Cluster nearby change points (within window)
    if len(change_indices) == 0:
        logger.info("No change points detected using CUSUM")
        return []
    
    # Remove consecutive points, keep only significant shifts
    clustered = [change_indices[0]]
    for idx in change_indices[1:]:
        if idx - clustered[-1] > 3:  # At least 3 points apart
            clustered.append(idx)
    
    change_points = [series.index[i] if hasattr(series, 'index') and i < len(series.index) else i 
                     for i in clustered]
    
    logger.info(f"[OK] Detected {len(change_points)} change points using CUSUM")
    
    return change_points


def _detect_change_points_threshold(series: pd.Series, window: Optional[int] = None) -> List[any]:
    """
    Detect change points using percentage threshold method.
    
    Simple approach: identifies large percentage changes in consecutive values.
    
    Args:
        series: Time series data
        window: Rolling mean window size
        
    Returns:
        List of indices where significant changes occur
    """
    if window is None:
        window = max(ROLLING_WINDOW_MIN, int(len(series) * ROLLING_WINDOW_PERCENT))
    
    # Calculate rolling mean
    rolling_mean = series.rolling(window=window, center=False).mean()
    
    # Find percentage changes in the rolling mean
    pct_change = rolling_mean.pct_change().abs()
    
    # Identify significant shifts (above threshold)
    significant_shifts = pct_change[pct_change > (CHANGE_POINT_THRESHOLD / 100.0)]
    
    change_points = significant_shifts.index.tolist()
    
    logger.info(f"[OK] Detected {len(change_points)} change points using threshold method")
    
    return change_points


def aggregate_time_series(
    df: pd.DataFrame,
    time_col: str,
    value_col: str,
    method: str = "sum"
) -> pd.Series:
    """
    Aggregate time series data (centralized function to avoid duplication).
    
    Args:
        df: DataFrame with time and value columns
        time_col: Name of time column
        value_col: Name of value column to aggregate
        method: "sum", "mean", "count", or "median"
        
    Returns:
        pd.Series: Aggregated time series
    """
    try:
        # Parse dates
        df = df.copy()
        df[time_col] = pd.to_datetime(df[time_col], dayfirst=True, errors='coerce')
        df = df.dropna(subset=[time_col])
        
        # Aggregate
        if method == "sum":
            ts = df.groupby(time_col)[value_col].sum()
        elif method == "mean":
            ts = df.groupby(time_col)[value_col].mean()
        elif method == "count":
            ts = df.groupby(time_col)[value_col].count()
        elif method == "median":
            ts = df.groupby(time_col)[value_col].median()
        else:
            raise ValueError(f"Unknown aggregation method: {method}")
        
        # Sort by time
        ts = ts.sort_index()
        
        logger.info(f"✓ Aggregated to {len(ts)} time points using '{method}'")
        
        return ts
        
    except Exception as e:
        logger.error(f"Error aggregating time series: {e}")
        raise
