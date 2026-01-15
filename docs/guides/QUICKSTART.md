# DataAADHAR Quick Start Guide

After the implementation improvements, here's how to get started:

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

This installs all required packages with compatible versions:
- pandas, numpy, scipy, scikit-learn
- pmdarima (for improved ARIMA forecasting)
- streamlit (for the web UI)
- matplotlib, plotly (for visualization)
- python-dotenv (for environment configuration)

## Step 2: Set Up Ollama

Ollama is required for LLM-powered insights.

### Install Ollama
1. Download from [ollama.ai](https://ollama.ai)
2. Install and run the application
3. By default, Ollama server runs on `http://localhost:11434`

### Download a Model

```bash
# Download the recommended model (Phi-2, fast and lightweight)
ollama pull phi

# Or other options:
ollama pull mistral      # Larger, more capable
ollama pull neural-chat  # Optimized for conversation
```

Verify it's running:
```bash
ollama list  # Shows downloaded models
```

## Step 3: Configure Environment

### Quick Setup (Use Defaults)
If you're running Ollama locally on default port (11434) with model "phi":
- Just leave `.env` as-is (or don't create it, defaults apply)

### Custom Setup
If your Ollama is elsewhere or using different model:

1. Copy the template:
```bash
copy .env.example .env
```

2. Edit `.env` with your settings:
```env
OLLAMA_HOST=http://your-ollama-server:11434
OLLAMA_MODEL=mistral  # Your downloaded model
OLLAMA_TIMEOUT=120    # Longer for larger models
OLLAMA_STREAM=true    # For real-time insight generation
```

## Step 4: Verify Setup

```bash
python -c "from llm.ollama_client import get_client; client = get_client(); print('✓ Ollama connected' if client.verify_connection() else '✗ Ollama not reachable')"
```

Expected output:
```
✓ Ollama server is running at http://localhost:11434
✓ Ollama connected
```

If this fails:
1. Make sure Ollama application is running
2. Check `OLLAMA_HOST` in your `.env` matches actual server location
3. Try accessing http://localhost:11434 in browser to debug

## Step 5: Run the Application

```bash
streamlit run app.py
```

This opens the DataAADHAR interface at `http://localhost:8501`

## Step 6: Upload Data & Analyze

1. **Upload Files**: Use sidebar to upload CSV or Excel files
2. **View Analysis**: App automatically detects:
   - Time columns (for forecasting)
   - Numeric columns (for ML analysis)
   - Categorical columns (for grouping)
3. **Select Analyses**: Choose which analyses to run
4. **View Results**: Charts, statistics, and LLM insights

## Configuration

All behavior is controlled by two files:

### `config.py` (Default Settings)
Contains defaults for all modules. Edit here to change:
- ARIMA parameters
- Clustering settings
- Anomaly detection thresholds
- Visualization style
- Logging level
- Feature flags

Example:
```python
OLLAMA_MODEL_DEFAULT = "phi"
ARIMA_MAX_P = 2
CLUSTERING_MAX_CLUSTERS = 10
PLOT_COLOR_PALETTE = 'cividis'
```

### `.env` (Environment Overrides)
Overrides config.py settings via environment variables.

Use this for deployment-specific settings without changing code.

## Troubleshooting

### "Could not connect to Ollama"
```
1. Is Ollama running? (Check system tray/Applications)
2. Is OLLAMA_HOST correct in .env? (default: http://localhost:11434)
3. Try: curl http://localhost:11434/api/tags
4. Check firewall if Ollama is on different machine
```

### "Model 'phi' not found"
```
1. Download the model: ollama pull phi
2. List models: ollama list
3. Update OLLAMA_MODEL in .env if using different model
```

### "File too large, sampled to 200000 rows"
```
This is normal for files >200k rows.
Edit MAX_ROWS_FOR_ANALYSIS in config.py to adjust limit.
```

### "Only X% of column could be parsed as dates"
```
The date column has formatting issues.
The loader expects: DD-MM-YYYY, MM/DD/YYYY, or YYYY-MM-DD
Clean your date column and re-upload.
```

### "Need at least X numeric columns"
```
Check your data has numeric columns for analysis.
ID columns (pincode, mobile, etc.) are excluded.
```

## Viewing Logs

Application logs go to `logs/dataadhar.log`:

```bash
# View recent logs
tail -f logs/dataadhar.log

# Search for errors
grep ERROR logs/dataadhar.log

# Search for Ollama issues
grep ollama -i logs/dataadhar.log
```

## Feature Flags

Disable features if not needed. In `config.py`:

```python
ENABLE_FORECASTING = True          # ARIMA forecasting
ENABLE_ANOMALY_DETECTION = True    # Isolation Forest
ENABLE_CLUSTERING = True           # K-Means
ENABLE_TREND_ANALYSIS = True       # Linear regression trends
ENABLE_LLM_INSIGHTS = True         # Ollama summaries
ENABLE_VISUALIZATION = True        # Charts
ENABLE_CHANGE_POINT_DETECTION = True  # CUSUM analysis
```

Set to `False` to disable in UI and improve performance.

## Performance Tips

1. **Large Files**: 
   - App auto-samples to 200k rows
   - Increase `MAX_ROWS_FOR_ANALYSIS` if you have RAM
   - Use `.sample()` in Excel/pandas before uploading

2. **Slow ARIMA**:
   - Reduce `ARIMA_MAX_P` and `ARIMA_MAX_D` in config
   - Increase `OLLAMA_TIMEOUT` if model runs slow

3. **Slow Clustering**:
   - Reduce `CLUSTERING_MAX_CLUSTERS` to test fewer values
   - Use fixed clusters: `auto_clusters=False` in code

## Next Steps

- Read `IMPLEMENTATION_SUMMARY.md` for detailed technical info
- Check module docstrings for function-level documentation
- Review `config.py` for all available parameters
- Explore `verify_backend.py` for backend testing

## Support

If issues persist:

1. Check **logs/dataadhar.log** for error details
2. Enable DEBUG logging: Set `LOG_LEVEL = "DEBUG"` in config.py
3. Test individual modules:
   ```bash
   python -c "from schema.analyzer import analyze_schema; import pandas as pd; df = pd.read_csv('your_file.csv'); print(analyze_schema(df))"
   ```
4. Verify Ollama: `ollama serve` in another terminal window

Enjoy analyzing your data locally and securely! 📊
