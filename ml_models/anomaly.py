import pandas as pd
from sklearn.ensemble import IsolationForest

def detect_anomalies(df, numeric_cols):
    """
    Detects anomalies in the specified numeric columns using Isolation Forest.
    
    Args:
        df: Pandas DataFrame.
        numeric_cols: List of column names to include in detection.
        
    Returns:
        pd.DataFrame: DataFrame with 'is_anomaly' (-1 for outlier, 1 for inlier) added.
        dict: Summary metrics (count of anomalies).
    """
    if not numeric_cols:
        return df, {}
    
    # Handle NaN
    data_for_model = df[numeric_cols].fillna(df[numeric_cols].mean())
    
    # Check data sufficiency
    if len(data_for_model) < 5:
        # Too few samples for meaningful isolation forest
        return df, {"anomaly_count": 0}

    # Model
    iso = IsolationForest(contamination='auto', random_state=42)
    predictions = iso.fit_predict(data_for_model)
    
    # Add to DF
    df_out = df.copy()
    df_out['is_anomaly'] = predictions # -1 is anomaly
    
    # Context: Deviation from Mean
    # For each column, calculate % diff from mean
    # We take the max deviation across the numeric cols for the "Reason"
    means = df[numeric_cols].mean()
    
    def get_max_deviation(row):
        max_dev = 0
        reason = ""
        for col in numeric_cols:
            if means[col] == 0: continue
            dev = ((row[col] - means[col]) / means[col]) * 100
            if abs(dev) > abs(max_dev):
                max_dev = dev
                reason = f"{col} ({'+' if dev>0 else ''}{int(dev)}%)"
        return reason, max_dev

    # Only calc for anomalies to save time? No, vectorization hard. 
    # Let's apply to all or just anomalies.
    
    anomalies = df_out[df_out['is_anomaly'] == -1]
    if not anomalies.empty:
        # This is slow for 50M rows, but we are working on "Processed/Sampled" DF here.
        # Still, loop is bad. 
        # Vectorized:
        devs = (df[numeric_cols] - means) / means * 100
        # Find col with max abs deviation
        max_col = devs.abs().idxmax(axis=1)
        
        # Optimized lookup (Pandas lookup is deprecated)
        # We need the value from 'devs' at (index, max_col)
        # Using numpy indexing
        idx = df.index.get_indexer(devs.index)
        col_idx = df.columns.get_indexer(max_col)
        # This is tricky because max_col contains column NAMES.
        # Simpler: use apply for safety or melt? 
        # Apply is safer for now.
        max_val = devs.apply(lambda x: x[max_col[x.name]], axis=1)
        
        df_out['anomaly_deviation'] = max_val
        df_out['anomaly_reason'] = max_col
        
        # Format "Reason" string
        df_out['anomaly_context'] = df_out.apply(
            lambda x: f"{x['anomaly_reason']}: {x['anomaly_deviation']:.1f}%" if x['is_anomaly'] == -1 else "", axis=1
        )
    else:
        df_out['anomaly_context'] = ""

    # Summary
    anomaly_count = (predictions == -1).sum()
    
    return df_out, {"anomaly_count": int(anomaly_count)}
