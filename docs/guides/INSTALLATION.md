# DataAADHAR Installation & Deployment Checklist

Use this checklist to ensure everything is properly set up before running the application.

## Pre-Installation

- [ ] **Python 3.8+** installed (`python --version`)
- [ ] **Pip** package manager working (`pip --version`)
- [ ] **Git** for version control (if cloning repo)
- [ ] **Ollama** application installed and accessible
- [ ] Sufficient disk space (~500MB for dependencies)
- [ ] Internet connection for downloading packages

## Installation Steps

### 1. Set Up Python Environment

```bash
# Navigate to project directory
cd "f:\Git floder(Project)\Antigravity projects\DataAADHAR"

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip
```

- [ ] Virtual environment created
- [ ] Virtual environment activated (prompt shows "venv")

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

**Expected packages**:
- pandas==2.1.4
- numpy==1.24.3
- statsmodels==0.14.0
- pmdarima==2.0.4
- scikit-learn==1.3.2
- matplotlib==3.8.2
- plotly==5.18.0
- streamlit==1.31.1
- requests==2.31.0
- python-dotenv==1.0.0
- openpyxl==3.10.10

Verify installation:
```bash
pip list | grep pandas
pip list | grep streamlit
python -c "import pmdarima; print(pmdarima.__version__)"
```

- [ ] All dependencies installed successfully
- [ ] No version conflicts or errors

### 3. Configure Ollama

**Option A: Local Installation**

```bash
# Download from ollama.ai and install

# Verify installation
ollama --version

# Download a model
ollama pull phi

# Start Ollama server
ollama serve  # Or use Ollama.app on macOS

# In another terminal, list models
ollama list
```

- [ ] Ollama installed
- [ ] At least one model downloaded (phi, mistral, etc.)
- [ ] Ollama server running (accessible at http://localhost:11434)

**Option B: Remote Installation**

```bash
# If Ollama is on a different machine
# Edit .env: OLLAMA_HOST=http://your-server-ip:11434
```

- [ ] Ollama running on remote server
- [ ] Network accessible from this machine
- [ ] Port 11434 (or custom) accessible

### 4. Create Configuration Files

```bash
# Create .env from template
copy .env.example .env

# Edit .env with your settings
# nano .env  # or use your editor
```

**Required settings in `.env`**:
```env
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=phi
```

**Optional settings**:
```env
OLLAMA_TEMPERATURE=0.3
OLLAMA_TIMEOUT=60
OLLAMA_STREAM=true
LOG_LEVEL=INFO
```

- [ ] `.env` file created from `.env.example`
- [ ] `OLLAMA_HOST` set correctly
- [ ] `OLLAMA_MODEL` set to a downloaded model

### 5. Create Required Directories

```bash
# Create logs directory
mkdir logs

# Verify logs directory exists
ls -la logs/  # or dir logs on Windows
```

- [ ] `logs/` directory exists and is writable

## Verification Steps

### Test Python Imports

```bash
python -c "import pandas; print('✓ pandas')"
python -c "import numpy; print('✓ numpy')"
python -c "import streamlit; print('✓ streamlit')"
python -c "import pmdarima; print('✓ pmdarima')"
python -c "import sklearn; print('✓ scikit-learn')"
```

- [ ] All imports successful

### Test Ollama Connection

```bash
python -c "
from llm.ollama_client import get_client
client = get_client()
if client.verify_connection():
    print('✓ Ollama connected')
else:
    print('✗ Ollama not reachable - check OLLAMA_HOST and ensure Ollama is running')
"
```

- [ ] Ollama connection verified
- [ ] Error message if connection fails (helps with troubleshooting)

### Test Model Availability

```bash
python -c "
from llm.ollama_client import get_client
client = get_client()
models = client.get_available_models()
print(f'Available models: {models}')
if not models:
    print('✗ No models found - run: ollama pull phi')
else:
    print('✓ Models available')
"
```

- [ ] Models are available on Ollama server
- [ ] At least one model from fallback chain (phi, mistral, neural-chat)

### Test Data Loading

```bash
python -c "
from ingestion.loader import load_file
import pandas as pd

# Create test CSV
test_df = pd.DataFrame({'date': ['2025-01-01', '2025-01-02'], 'value': [10, 20]})
test_df.to_csv('test_file.csv', index=False)

# Load it
loaded = load_file('test_file.csv')
print(f'✓ File loaded: {loaded.shape}')
"
```

- [ ] Data loading works
- [ ] Test CSV created and loaded successfully

### Test Schema Analysis

```bash
python -c "
import pandas as pd
from schema.analyzer import analyze_schema

test_df = pd.DataFrame({
    'date': pd.date_range('2025-01-01', periods=10),
    'value': range(10, 20),
    'category': ['A', 'B'] * 5
})

schema = analyze_schema(test_df)
print(f'Time column: {schema[\"time_column\"]}')
print(f'Numeric columns: {schema[\"numeric_columns\"]}')
print(f'Categorical columns: {schema[\"categorical_columns\"]}')
"
```

- [ ] Schema analysis works correctly
- [ ] Columns classified appropriately

## Final Checks

### File Structure Verification

```bash
# Verify key files exist
ls -la config.py
ls -la llm/ollama_client.py
ls -la ml_models/forecasting.py
ls -la requirements.txt
ls -la .env
```

- [ ] `config.py` exists (central configuration)
- [ ] Enhanced `llm/ollama_client.py` exists
- [ ] Updated `ml_models/*.py` files exist
- [ ] `requirements.txt` with pinned versions
- [ ] `.env` file configured

### Logs Directory

```bash
# Verify writable
touch logs/test.txt && rm logs/test.txt
echo "✓ logs directory is writable"
```

- [ ] Logs directory is writable
- [ ] Initial log entries will be created on first run

### Performance Baseline

```bash
# Time a simple import
python -c "
import time
start = time.time()
import streamlit
import pandas as pd
import sklearn
elapsed = time.time() - start
print(f'Imports took {elapsed:.2f}s (should be <5s)')
"
```

- [ ] Imports complete in reasonable time (<5 seconds)

## Runtime Verification

### Start the Application

```bash
streamlit run app.py
```

Expected output:
```
  You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8501
  Network URL: http://your.ip.address:8501
```

- [ ] Streamlit server starts
- [ ] Browser opens to localhost:8501
- [ ] No errors in terminal

### Test UI Features

1. **File Upload**
   - [ ] Can select file upload button
   - [ ] Can upload sample CSV
   - [ ] File loads and shows preview

2. **Data Analysis**
   - [ ] Schema detected (time column, numeric columns)
   - [ ] Numeric columns identified
   - [ ] Categorical columns identified

3. **Visualizations**
   - [ ] Trend chart displays
   - [ ] Category comparison shows
   - [ ] Charts use accessible colors

4. **LLM Integration**
   - [ ] Insight generation button appears
   - [ ] Generates insights without crashing
   - [ ] Check `logs/dataadhar.log` for Ollama calls

## Deployment Checklist

For production deployment:

- [ ] `.env` configured for production Ollama server
- [ ] `LOG_LEVEL=INFO` or higher (not DEBUG)
- [ ] `OLLAMA_TIMEOUT` appropriate for your models
- [ ] Logs directory has sufficient disk space
- [ ] Backup of original code before changes
- [ ] All tests pass
- [ ] No sensitive data in logs
- [ ] Streamlit security configured (if exposed)
- [ ] Ollama server has resource limits set
- [ ] Database backups in place (if using)

## Troubleshooting Reference

| Issue | Solution |
|-------|----------|
| `ModuleNotFoundError: No module named 'X'` | Run `pip install -r requirements.txt` |
| `Could not connect to Ollama` | Ensure Ollama running: `ollama serve` |
| `Model 'phi' not found` | Download model: `ollama pull phi` |
| `File too large` | Edit `MAX_ROWS_FOR_ANALYSIS` in config.py |
| `Invalid date format` | Check date column format (DD-MM-YYYY expected) |
| `Permission denied logs/` | Run: `chmod 755 logs/` (Linux/Mac) |
| `Port 8501 already in use` | Change port: `streamlit run app.py --server.port 8502` |
| `Low memory errors` | Reduce `MAX_ROWS_FOR_ANALYSIS` or use smaller files |

## Support Resources

- **Logs**: `logs/dataadhar.log` - detailed error information
- **Config**: `config.py` - all configurable parameters
- **Docs**: `IMPLEMENTATION_SUMMARY.md` - technical details
- **Quick Start**: `QUICKSTART.md` - common tasks

## Sign-Off

- [ ] All installation steps completed
- [ ] All verification tests passed
- [ ] Application runs without errors
- [ ] Ready for use

**Installation completed**: _______________ (date)
**Installed by**: _________________________ (name)

---

For support or issues, refer to troubleshooting section or check logs/dataadhar.log for detailed error information.
