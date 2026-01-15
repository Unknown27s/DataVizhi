# DataAADHAR - Local AI Data Analysis Platform

## Quick Start

```bash
# Activate virtual environment
.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Run the application
streamlit run app.py
```

## Project Structure

```
DataAADHAR/
├── app.py                  # Main Streamlit application
├── config.py               # Configuration settings
├── requirements.txt        # Python dependencies
├── .env.example            # Example environment variables
│
├── docs/                   # Documentation (All guides & reports)
│   ├── guides/            # User guides and setup instructions
│   ├── reports/           # Analysis reports and summaries
│   ├── architecture/       # System architecture diagrams
│   └── FILE_MANIFEST.md   # File inventory
│
├── tests/                  # Test files
│   ├── test_clustering_speed.py
│   ├── test_data_validation.py
│   ├── test_pie_chart.py
│   └── verify_backend.py
│
├── data/                   # Data files
│   └── uploads/           # User uploaded files
│
├── logs/                   # Application logs
│
├── Core Modules/
│   ├── ingestion/         # Data loading (loader.py)
│   ├── schema/            # Schema analysis (analyzer.py)
│   ├── decision_engine/   # Routing logic (rules.py)
│   ├── ml_models/         # ML algorithms
│   │   ├── forecasting.py
│   │   ├── anomaly.py
│   │   ├── clustering.py
│   │   └── analytics.py
│   ├── llm/               # AI/LLM integration
│   │   ├── ollama_client.py
│   │   └── exceptions.py
│   ├── utils/             # Utilities
│   │   ├── data_validator.py
│   │   ├── validators.py
│   │   └── logger.py
│   └── visualization/     # Charts and plots (plots.py)
```

## Key Features

✅ **Automated Data Analysis** - Load CSV/Excel, automatic validation  
✅ **Multiple ML Models** - Forecasting, anomaly detection, clustering, analytics  
✅ **AI Insights** - Local LLM integration via Ollama  
✅ **Interactive Visualizations** - Trend charts, clusters, distributions  
✅ **Data Privacy** - All processing local, no cloud uploads  

## Setup Requirements

- Python 3.8+
- Ollama (for AI insights) - Optional but recommended
- 4GB+ RAM
- Windows/Mac/Linux

## Configuration

All settings in `config.py`. Key parameters:
- 130+ configurable parameters
- Environment variable support
- Feature flags for model selection

## Documentation

See `docs/` folder:
- **Guides**: Installation, quickstart, data validation
- **Reports**: Implementation reports, analysis summaries
- **Architecture**: System design and data flow

---

Last Updated: January 2026
