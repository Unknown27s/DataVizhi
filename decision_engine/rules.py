def decide_analysis(schema):
    """
    Decides which analysis modules to run based on the schema.
    
    Args:
        schema: The dictionary output from schema/analyzer.py
        
    Returns:
        dict: A dictionary of boolean flags and configuration.
    """
    decisions = {
        "run_forecast": False,
        "run_anomaly": False,
        "run_clustering": False,
        "target_columns": []
    }
    
    # 1. Forecasting Decision
    # Rule: Needs a detected time column and at least one numeric column
    if schema.get("time_column") and len(schema.get("numeric_columns", [])) > 0:
        decisions["run_forecast"] = True
        
    # 2. Clustering Decision
    # Rule: Needs at least 2 numeric columns (or 1 numeric + 1 categorical that could be encoded - but let's stick to 2 numeric for K-Means simplicity)
    # Or if explicit Geo columns exist, we might want to cluster on them (but that's complex without lat/lon).
    # Let's demand 2 numeric columns for Multi-variate clustering, or just 1 numeric for 1D clustering (grouping).
    if len(schema.get("numeric_columns", [])) >= 1:
        decisions["run_clustering"] = True
        
    # 3. Anomaly Detection Decision
    # Rule: Run on numeric columns if any exist. High variance isn't strictly needed to *run* it, but useful context.
    if len(schema.get("numeric_columns", [])) > 0:
        decisions["run_anomaly"] = True
        
    # Set targets
    # For now, we target all numeric columns for potential analysis
    decisions["target_columns"] = schema.get("numeric_columns", [])
    
    return decisions
