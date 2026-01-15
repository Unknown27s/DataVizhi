# Data Validation & Classification System

## Overview
A comprehensive pre-import data validation and column classification system that analyzes uploaded data before processing, helping users understand:
- ✅ Which columns to import (safe for analysis)
- ⚠️ Which columns to import with caution (quality issues)
- ❌ Which columns to skip (not suitable)
- 🔍 Which columns require manual review

## Features

### 1. **Comprehensive Data Quality Metrics**
- **Completeness**: Overall percentage of non-null values
- **Uniqueness**: Duplicate row detection
- **Data Type Detection**: Automatic identification of numeric, datetime, categorical, and text columns
- **Memory Usage**: File size analysis

### 2. **Column Classification System**
Each column is analyzed for:
- **Type Detection**: numeric, datetime, categorical, text, or unknown
- **Quality Score**: 0-100 based on completeness and suitability
- **Suitability Assessment**: Which analyses can use this column
- **Issue Detection**: Missing values, constant values, outliers, etc.
- **Statistics**: Mean, median, std dev, min, max for numeric columns

### 3. **Analysis Readiness Checks**
Validates if data is suitable for:
- 🎯 **Clustering**: Requires numeric data and sufficient rows
- 🚨 **Anomaly Detection**: Requires numeric columns
- 📈 **Trend Analysis**: Requires time column and numeric data
- 🔮 **Forecasting**: Requires time series data with minimum rows

### 4. **Smart Recommendations**
- Identifies missing or insufficient columns for analysis types
- Suggests data cleaning for high null ratios
- Flags ID-like or constant columns

## Usage in Streamlit App

### Step 1: Upload Data
User uploads CSV or Excel files

### Step 2: Automatic Validation
System immediately analyzes:
- File structure and integrity
- Column types and quality
- Potential issues

### Step 3: Review Classification
User sees 4 tabs with column recommendations:

#### ✅ Tab 1: Import All (High Quality)
Columns with quality score ≥ 80 and no issues
```
- customer_id (numeric, 100% complete, Quality: 100/100)
- transaction_amount (numeric, 100% complete, Quality: 100/100)
- purchase_date (datetime, 100% complete, Quality: 100/100)
```

#### ⚠️ Tab 2: Import with Caution (Quality Issues)
Columns with quality issues but usable
```
- income_level (numeric, Quality: 80/100)
  Issues: 20% missing values
```

#### ❌ Tab 3: Skip (Not Suitable)
Columns that should not be imported
```
- all_nulls_column: All values are null (0% complete)
- email: Nearly all unique values (ID-like)
```

#### 🔍 Tab 4: Review Required
Columns needing manual decision
```
- constant_value (numeric, Quality: 70/100)
  Issue: Constant values (no variance)
```

### Step 4: Analysis Readiness Summary
Quick view of which analyses are possible:
```
🎯 Clustering.................... ✅ Ready
   └─ Has 5 numeric columns, 1000 rows

📈 Trend Analysis................ ✅ Ready
   └─ Has 1 datetime and 5 numeric column(s)

🔮 Forecasting................... ✅ Ready
   └─ Needs time series data with 1000 rows
```

## Quality Scoring Algorithm

Each column gets a score (0-100) based on:
1. **Completeness**: Non-null ratio (0-100 points)
2. **Type Appropriateness**: Based on column type
3. **Variance**: For numeric columns (deduction for constants)
4. **Outliers**: For numeric columns (deduction if >10% outliers)
5. **Uniqueness**: For categorical columns (deduction if too many categories)

**Score Interpretation:**
- **80-100**: ✅ Import All (safe for analysis)
- **60-79**: ⚠️ Import with Caution (usable but has issues)
- **<60**: ❌ Skip or Review (not suitable or needs attention)

## Implementation Details

### New Module: `utils/data_validator.py`

#### Main Classes
```python
class DataValidationReport:
    """Comprehensive validation report for uploaded data"""
    - generate_full_report(): Returns complete validation analysis
    - _check_basic_structure(): Verifies dataframe structure
    - _classify_columns(): Analyzes each column
    - _check_data_quality(): Overall quality metrics
    - _check_analysis_readiness(): Validates for specific analyses
```

#### Main Functions
```python
validate_data_before_import(df, filename):
    """Quick validation that returns comprehensive report"""
    Returns: dict with classifications, issues, recommendations

get_columns_to_import(validation_report):
    """Recommends which columns to import based on validation"""
    Returns: dict categorizing columns by recommendation
```

### Integration in `app.py`

The data validation occurs right after file loading and before schema analysis:

```
Upload Files
    ↓
Load Files (existing)
    ↓
🆕 VALIDATE DATA ← New Step
    ├─ Check basic structure
    ├─ Classify columns
    ├─ Assess data quality
    ├─ Check analysis readiness
    └─ Generate recommendations
    ↓
Display Validation Report
    ├─ 4 tabs: Import All, Caution, Skip, Review
    ├─ Analysis readiness summary
    └─ Quality recommendations
    ↓
Proceed to Schema Analysis (existing)
```

## Test Results

Sample output from test with 1000 rows and 10 columns:

```
📊 Shape: 1000 rows × 10 columns
💾 Memory: 0.22 MB
📈 Completeness: 88.1%
🔀 Unique Rows: 100.0%

🔐 IMPORT DECISION: NONE (Ready for analysis)
   Should Import: YES ✅

📋 COLUMN CLASSIFICATION:
   ✅ 8 columns ready to import
   ⚠️ 2 columns import with caution
   ❌ 0 columns to skip

📊 ANALYSIS READINESS:
   ✅ Clustering - Ready (5 numeric columns, 1000 rows)
   ✅ Anomaly Detection - Ready (5 numeric columns)
   ✅ Trend Analysis - Ready (1 datetime + 5 numeric)
   ✅ Forecasting - Ready (1000 rows with time column)
```

## Benefits for Users

1. **Quality Assurance**: Know data quality before processing
2. **Column Selection**: Clear guidance on which columns to use/skip
3. **Analysis Planning**: Understand what analyses are possible
4. **Data Cleaning**: Identifies issues needing attention
5. **Confidence**: Make informed decisions about data import
6. **Time Saving**: Avoid analyzing unsuitable columns
7. **Documentation**: Clear record of data quality assessment

## Error Prevention

The system prevents common mistakes:
- ❌ Importing all-null columns
- ❌ Using ID-like columns for analysis
- ❌ Using constant-value columns
- ❌ Attempting incompatible analyses (e.g., forecasting without dates)
- ❌ Processing data with critical quality issues

## Configuration

Quality thresholds can be adjusted in `config.py`:
```python
MIN_ROWS_FOR_ANALYSIS = 10         # Minimum rows required
MIN_NUMERIC_COLS = 1               # Minimum numeric columns
MIN_ROWS_FOR_CLUSTERING = 50       # For clustering
MIN_ROWS_FOR_FORECAST = 30         # For time series
```

## Future Enhancements

1. **Column Selection UI**: Allow users to select/exclude columns before import
2. **Data Cleaning Suggestions**: Auto-fix recommendations
3. **Custom Quality Rules**: User-defined quality thresholds
4. **Column Mapping**: Suggest which columns for which analysis
5. **Data Profiling**: Detailed statistical profiles per column
6. **Batch Processing**: Validation for multiple file imports
7. **Quality Report Export**: Save validation results as PDF/JSON

## Files Modified

- ✅ `utils/data_validator.py` - NEW: Core validation module
- ✅ `app.py` - Updated: Added validation step in data ingestion
- ✅ `llm/ollama_client.py` - Updated: Enhanced prompts for policy/demographic focus

## Testing

Run the test script to see the validation system in action:
```bash
python test_data_validation.py
```

This generates a detailed report showing:
- Column classifications
- Quality scores
- Import recommendations
- Analysis readiness
- Data quality metrics
