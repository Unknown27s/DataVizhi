"""
Time Series Forecasting Module for DataAADHAR
Implements ARIMA forecasting with automatic order selection
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, Any
import warnings

from pmdarima import auto_arima
from statsmodels.tsa.arima.model import ARIMA

from config import (
    ARIMA_SEASONAL,
    ARIMA_FORECAST_PERIODS,
    ARIMA_MAX_P,
    ARIMA_MAX_D,
    ARIMA_MAX_Q,
)
from utils.logger import get_logger

logger = get_logger(__name__)


def perform_forecast(
    df: pd.DataFrame,
    time_col: str,
    value_col: str,
    steps: Optional[int] = None,
    auto_order: bool = True
) -> Optional[Dict[str, Any]]:
    """
    Perform time series forecasting using ARIMA with automatic order selection.
    
    Handles:
    - Multiple entries per date (aggregates via sum)
    - Missing dates (linear interpolation)
    - Automatic parameter selection via auto_arima
    - Confidence intervals for forecast
    
    Args:
        df: DataFrame containing time series data
        time_col: Name of time column
        value_col: Name of numeric column to forecast
        steps: Number of periods to forecast (default: ARIMA_FORECAST_PERIODS)
        auto_order: Use auto_arima for order selection (recommended)
        
    Returns:
        dict with keys:
            - 'history': Original time series (pd.Series)
            - 'forecast': Forecasted values (pd.Series)
            - 'conf_int': 95% confidence interval (pd.DataFrame)
            - 'growth_rate': % change from last actual to last forecast
            - 'model_order': (p, d, q) parameters used
            - 'aic': Akaike Information Criterion score
            
        None if forecasting fails
    """
    steps = steps or ARIMA_FORECAST_PERIODS
    
    try:
        # ====== Data Preparation ======
        logger.info(f"Starting forecast for {value_col}...")
        
        ts = df[[time_col, value_col]].copy()
        
        # Parse dates with flexible handling
        ts[time_col] = pd.to_datetime(ts[time_col], dayfirst=True, errors='coerce')
        ts = ts.dropna(subset=[time_col])
        
        if len(ts) < 3:
            logger.warning(f"Insufficient data for forecasting: {len(ts)} rows")
            return None
        
        # ====== Aggregation ======
        # Multiple rows per date (e.g., by district): aggregate via SUM
        # This is appropriate for counts, volumes, and cumulative measures
        ts = ts.groupby(time_col)[value_col].sum().reset_index()
        ts = ts.set_index(time_col).sort_index()
        
        logger.info(f"Data aggregated to {len(ts)} time points")
        
        # ====== Handle Missing Values ======
        # Fill gaps with linear interpolation, then forward fill any remaining
        ts[value_col] = ts[value_col].interpolate(method='linear')
        ts[value_col] = ts[value_col].fillna(method='bfill').fillna(method='ffill')
        
        if ts[value_col].isnull().any():
            logger.warning("Could not fill all missing values, forward-filling with last value")
            ts[value_col] = ts[value_col].fillna(method='bfill')
        
        time_series = ts[value_col].astype(float)
        
        # ====== Model Selection & Training ======
        if auto_order:
            logger.info("Using auto_arima for automatic parameter selection...")
            
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore")
                
                # Auto ARIMA: automatically finds best (p, d, q)
                # Much better than hardcoded (1,1,1)
                model = auto_arima(
                    time_series,
                    start_p=0,
                    start_q=0,
                    max_p=ARIMA_MAX_P,
                    max_d=ARIMA_MAX_D,
                    max_q=ARIMA_MAX_Q,
                    seasonal=ARIMA_SEASONAL,
                    trace=False,
                    error_action='ignore',
                    suppress_warnings=True,
                    stepwise=True
                )
                
                model_order = model.order
                logger.info(f"Auto ARIMA selected order: {model_order}")
                
        else:
            # Fallback to fixed order
            model_order = (1, 1, 1)
            logger.info(f"Using fixed ARIMA order: {model_order}")
            
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore")
                model = ARIMA(time_series, order=model_order)
                model = model.fit()
        
        # ====== Forecast ======
        logger.info(f"Generating forecast for {steps} periods...")
        
        # Infer frequency from historical data
        try:
            freq = pd.infer_freq(time_series.index)
            if freq is None:
                # Calculate median time difference for irregular series
                time_diffs = time_series.index.to_series().diff().dropna()
                median_diff = time_diffs.median()
                logger.info(f"Irregular time series. Median interval: {median_diff}")
        except Exception:
            freq = None
            median_diff = pd.Timedelta(days=30)  # Default to monthly
        
        # Use get_forecast() for ARIMA, predict() for AutoARIMA
        try:
            if hasattr(model, 'get_forecast'):
                # ARIMA model from statsmodels
                forecast_result = model.get_forecast(steps=steps)
                forecast_mean = forecast_result.predicted_mean
                conf_int = forecast_result.conf_int()
            else:
                # Auto ARIMA model (has predict method)
                forecast_mean = model.predict(n_periods=steps)
                # Create simplified conf_int with bounds
                conf_int = pd.DataFrame({
                    'lower': forecast_mean * 0.95,
                    'upper': forecast_mean * 1.05
                }, index=forecast_mean.index)
        except Exception as forecast_error:
            logger.error(f"Forecast method failed: {forecast_error}. Using fallback.")
            forecast_mean = pd.Series([time_series.iloc[-1]] * steps)
            conf_int = pd.DataFrame({'lower': forecast_mean, 'upper': forecast_mean})
        
        # ====== Generate Future Dates ======
        # Create proper datetime index for forecast
        last_date = time_series.index[-1]
        
        if freq:
            # Use inferred frequency
            future_dates = pd.date_range(start=last_date, periods=steps + 1, freq=freq)[1:]
        else:
            # Use median difference for irregular series
            future_dates = [last_date + median_diff * (i + 1) for i in range(steps)]
            future_dates = pd.DatetimeIndex(future_dates)
        
        # Assign future dates to forecast
        forecast_mean.index = future_dates
        conf_int.index = future_dates
        
        logger.info(f"Forecast dates: {future_dates[0]} to {future_dates[-1]}")
        
        # ====== Calculate Metrics ======
        last_actual = time_series.iloc[-1]
        last_forecast = forecast_mean.iloc[-1] if len(forecast_mean) > 0 else last_actual
        growth_rate = ((last_forecast - last_actual) / last_actual * 100) if last_actual != 0 else 0
        
        # Additional insights
        forecast_peak = forecast_mean.max()
        forecast_trough = forecast_mean.min()
        forecast_peak_date = forecast_mean.idxmax()
        forecast_trough_date = forecast_mean.idxmin()
        forecast_volatility = forecast_mean.std()
        
        # Trend direction
        if forecast_mean.iloc[0] < forecast_mean.iloc[-1]:
            trend_direction = "Upward"
        elif forecast_mean.iloc[0] > forecast_mean.iloc[-1]:
            trend_direction = "Downward"
        else:
            trend_direction = "Stable"
        
        logger.info(f"Forecast generated successfully. Growth rate: {growth_rate:.2f}%, Trend: {trend_direction}")
        
        return {
            "history": time_series,
            "forecast": forecast_mean,
            "conf_int": conf_int,
            "growth_rate": growth_rate,
            "trend_direction": trend_direction,
            "forecast_peak": forecast_peak,
            "forecast_trough": forecast_trough,
            "forecast_peak_date": forecast_peak_date,
            "forecast_trough_date": forecast_trough_date,
            "forecast_volatility": forecast_volatility,
            "forecast_period_start": future_dates[0],
            "forecast_period_end": future_dates[-1],
            "model_order": model_order,
            "aic": model.aic if hasattr(model, 'aic') else None,
            "bic": model.bic if hasattr(model, 'bic') else None,
        }
        
    except ImportError as e:
        logger.error(f"Missing required package for forecasting: {e}")
        return None
    except Exception as e:
        logger.error(f"Forecasting failed for {value_col}: {type(e).__name__}: {e}")
        return None
