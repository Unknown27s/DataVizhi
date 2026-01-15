"""
Configuration module for DataAADHAR
All constants and settings are centralized here for easy customization
"""

# ============================================================================
# OLLAMA LLM CONFIGURATION
# ============================================================================
OLLAMA_HOST = "http://localhost:11434"  # Base URL for Ollama server
OLLAMA_ENDPOINT = f"{OLLAMA_HOST}/api/generate"  # Full endpoint for text generation
OLLAMA_TAGS_ENDPOINT = f"{OLLAMA_HOST}/api/tags"  # Endpoint to list available models
OLLAMA_MODEL_DEFAULT = "qwen2.5:1.5b-instruct-q4_0"  # Default model to use if multiple available
OLLAMA_MODEL_FALLBACK_CHAIN = ["mistral", "neural-chat", "deepseek-r1:1.5b"]  # Models to try in order if primary unavailable
OLLAMA_TEMPERATURE = 0.3  # Lower = more factual, higher = more creative
OLLAMA_TIMEOUT = 60  # Seconds to wait for response
OLLAMA_RETRY_ATTEMPTS = 3  # Number of retry attempts for transient failures
OLLAMA_RETRY_DELAY = 2  # Seconds between retry attempts (exponential backoff)
OLLAMA_STREAM = True  # Use streaming for real-time insight generation
OLLAMA_HEALTH_CHECK_TIMEOUT = 5  # Seconds for health check validation

# ============================================================================
# DATA INGESTION CONFIGURATION
# ============================================================================
MAX_ROWS_FOR_ANALYSIS = 200000  # Maximum rows to load for analysis
DATA_SAMPLE_SIZE = 10000  # Size of sample for initial data exploration
DATE_DETECTION_SAMPLE_ROWS = 500  # Number of rows to sample for date detection (was hardcoded 100)
ALLOWED_FILE_TYPES = ['csv', 'xlsx', 'xls']  # Supported file types

# ============================================================================
# ML MODELS CONFIGURATION
# ============================================================================

# ARIMA Forecasting
ARIMA_SEASONAL = False  # Whether to use seasonal ARIMA
ARIMA_FORECAST_PERIODS = 12  # Number of periods to forecast ahead
ARIMA_MAX_P = 2  # Max p parameter for auto_arima
ARIMA_MAX_D = 2  # Max d parameter for auto_arima
ARIMA_MAX_Q = 2  # Max q parameter for auto_arima

# Anomaly Detection (Isolation Forest)
ANOMALY_CONTAMINATION = 0.1  # Fraction of outliers expected (10%)
ANOMALY_RANDOM_STATE = 42  # For reproducibility
ANOMALY_MIN_SAMPLES = 5  # Minimum samples in region for anomaly detection

# Clustering (K-Means)
CLUSTERING_MAX_CLUSTERS = 10  # Maximum n_clusters to evaluate
CLUSTERING_RANDOM_STATE = 42  # For reproducibility
CLUSTERING_ELBOW_METHOD = True  # Use elbow method to find optimal clusters
CLUSTERING_SAMPLE_SIZE = 50000  # Sample size for clustering (speeds up on large datasets)
CLUSTERING_N_INIT = 5  # Number of K-Means initializations (reduced from 10 for speed, using kmeans++ init)
CLUSTERING_USE_MINIBATCH_THRESHOLD = 100000  # Use MiniBatch K-Means for datasets larger than this
CLUSTERING_N_JOBS = -1  # Number of parallel jobs for K-Means (-1 = use all CPU cores)

# Change Point Detection
CHANGE_POINT_METHOD = "cusum"  # "cusum" or "threshold" (cusum recommended)
CHANGE_POINT_THRESHOLD = 0.30  # For threshold method (30% change = significant)
CHANGE_POINT_DRIFT = 5.0  # Drift parameter for CUSUM
CHANGE_POINT_THRESHOLD_PARAM = 3.0  # Threshold parameter for CUSUM

# Analytics & Trend Detection
TREND_SLOPE_MIN = 0.01  # Minimum slope to be considered a trend
ROLLING_WINDOW_PERCENT = 0.10  # Rolling average window as % of data length (10%)
ROLLING_WINDOW_MIN = 3  # Minimum rolling window size

# ============================================================================
# VISUALIZATION CONFIGURATION
# ============================================================================
PLOT_STYLE = 'ggplot'  # Matplotlib style
PLOT_FIGSIZE_WIDE = (10, 5)  # Figure size for standard plots
PLOT_FIGSIZE_SQUARE = (8, 4)  # Figure size for bar charts
PLOT_COLOR_PALETTE = 'cividis'  # Accessible color palette (alternatives: 'viridis', 'inferno')
PLOT_COLORS = {
    'primary': '#2980b9',      # Blue
    'secondary': '#e74c3c',    # Red
    'accent': '#e67e22',       # Orange
    'positive': '#2ecc71',     # Green
    'negative': '#e74c3c',     # Red
    'neutral': '#95a5a6',      # Gray
    'highlight': '#9b59b6',    # Purple
    'dark': '#2c3e50'          # Dark blue-gray
}
PLOT_ALPHA_DEFAULT = 0.7  # Default transparency
PLOT_LINE_WIDTH_DEFAULT = 2  # Default line width
PLOT_SHOW_GRID = True  # Show grid in plots

# ============================================================================
# STREAMLIT UI CONFIGURATION
# ============================================================================
APP_TITLE = "📊 Local AI Data Analysis System"
APP_SUBTITLE = "Secure, Offline, CPU-Optimized Data Intelligence"
PAGE_ICON = "📊"
LAYOUT = "wide"  # "wide" or "centered"

# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================
LOG_LEVEL = "INFO"  # "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"
LOG_FILE = "logs/dataadhar.log"  # Path to log file
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_MAX_BYTES = 10485760  # 10MB
LOG_BACKUP_COUNT = 5  # Keep 5 backup log files

# ============================================================================
# VALIDATION CONFIGURATION
# ============================================================================
MIN_ROWS_FOR_ANALYSIS = 10  # Minimum rows required for meaningful analysis
MIN_NUMERIC_COLS = 1  # Minimum numeric columns required
MIN_ROWS_FOR_FORECAST = 20  # Minimum rows needed for time series forecasting
MIN_ROWS_FOR_CLUSTERING = 10  # Minimum rows needed for clustering

# ============================================================================
# CACHING CONFIGURATION
# ============================================================================
CACHE_ENABLED = True  # Enable Streamlit caching
CACHE_TTL = 3600  # Cache time-to-live in seconds (1 hour)

# ============================================================================
# FEATURE FLAGS (Enable/Disable Features)
# ============================================================================
ENABLE_FORECASTING = True
ENABLE_ANOMALY_DETECTION = True
ENABLE_CLUSTERING = True
ENABLE_TREND_ANALYSIS = True
ENABLE_LLM_INSIGHTS = True  # Disable if Ollama not available
ENABLE_VISUALIZATION = True
ENABLE_CHANGE_POINT_DETECTION = True
