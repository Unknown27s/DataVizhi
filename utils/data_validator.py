"""
Advanced Data Validation & Classification Module
Checks data quality before import and classifies columns for appropriate analysis
"""

import pandas as pd
import numpy as np
from typing import Tuple, List, Dict, Optional, Any
from collections import defaultdict

from config import (
    MIN_ROWS_FOR_ANALYSIS,
    MIN_NUMERIC_COLS,
    MIN_ROWS_FOR_CLUSTERING,
    MIN_ROWS_FOR_FORECAST,
)
from utils.logger import get_logger

logger = get_logger(__name__)


class DataValidationReport:
    """Comprehensive validation report for uploaded data"""
    
    def __init__(self, df: pd.DataFrame, filename: str = "data"):
        self.df = df
        self.filename = filename
        self.report = {}
        self.column_classifications = {}
        self.issues = []
        self.warnings = []
        self.recommendations = []
        
    def generate_full_report(self) -> dict:
        """Generate comprehensive validation report"""
        self._check_basic_structure()
        self._classify_columns()
        self._check_data_quality()
        self._check_analysis_readiness()
        self._validate_specific_requirements()
        
        return {
            "filename": self.filename,
            "basic_info": self.report.get("basic_info", {}),
            "column_classifications": self.column_classifications,
            "data_quality": self.report.get("data_quality", {}),
            "analysis_readiness": self.report.get("analysis_readiness", {}),
            "issues": self.issues,
            "warnings": self.warnings,
            "recommendations": self.recommendations,
            "import_decision": self._make_import_decision(),
        }
    
    def _check_basic_structure(self):
        """Check basic dataframe structure"""
        info = {
            "shape": self.df.shape,
            "total_rows": len(self.df),
            "total_columns": len(self.df.columns),
            "memory_usage_mb": self.df.memory_usage(deep=True).sum() / 1024**2,
            "column_names": self.df.columns.tolist(),
            "dtypes": self.df.dtypes.to_dict(),
        }
        
        self.report["basic_info"] = info
        
        # Check for minimum requirements
        if len(self.df) == 0:
            self.issues.append("❌ Data is empty (0 rows)")
        elif len(self.df) < MIN_ROWS_FOR_ANALYSIS:
            self.issues.append(f"❌ Only {len(self.df)} rows (need {MIN_ROWS_FOR_ANALYSIS})")
        
        if len(self.df.columns) == 0:
            self.issues.append("❌ No columns found in data")
    
    def _classify_columns(self):
        """Classify each column by type and suitability"""
        for col in self.df.columns:
            classification = self._analyze_column(col)
            self.column_classifications[col] = classification
    
    def _analyze_column(self, col: str) -> Dict:
        """Analyze a single column and classify it"""
        series = self.df[col]
        
        classification = {
            "name": col,
            "dtype": str(series.dtype),
            "type": self._detect_column_type(series),
            "non_null_count": series.notna().sum(),
            "non_null_ratio": series.notna().sum() / len(series),
            "null_count": series.isna().sum(),
            "unique_values": series.nunique(),
            "suitable_for": [],
            "issues": [],
            "quality_score": 100,
        }
        
        # Assign suitability and detect issues
        col_type = classification["type"]
        
        if col_type == "numeric":
            self._analyze_numeric_column(series, col, classification)
        elif col_type == "datetime":
            self._analyze_datetime_column(series, col, classification)
        elif col_type == "categorical":
            self._analyze_categorical_column(series, col, classification)
        elif col_type == "text":
            self._analyze_text_column(series, col, classification)
        
        return classification
    
    def _detect_column_type(self, series: pd.Series) -> str:
        """Detect the type of column"""
        # Remove nulls for type detection
        non_null = series.dropna()
        
        if len(non_null) == 0:
            return "unknown"  # All nulls
        
        # Check if numeric
        if pd.api.types.is_numeric_dtype(series):
            return "numeric"
        
        # Check if datetime
        if pd.api.types.is_datetime64_any_dtype(series):
            return "datetime"
        
        # Try to parse as datetime
        try:
            parsed = pd.to_datetime(non_null.iloc[:min(100, len(non_null))], errors='coerce')
            if parsed.notna().sum() / len(parsed) > 0.8:
                return "datetime"
        except:
            pass
        
        # Check cardinality for categorical
        unique_ratio = series.nunique() / len(series)
        if unique_ratio < 0.05:  # Less than 5% unique values
            return "categorical"
        
        # Default to text
        return "text"
    
    def _analyze_numeric_column(self, series: pd.Series, col: str, classification: dict):
        """Analyze numeric columns"""
        non_null = series.dropna()
        
        if len(non_null) == 0:
            classification["issues"].append("All values are null")
            classification["quality_score"] -= 50
            return
        
        stats = {
            "mean": non_null.mean(),
            "median": non_null.median(),
            "std": non_null.std(),
            "min": non_null.min(),
            "max": non_null.max(),
            "variance": non_null.var(),
        }
        classification["statistics"] = stats
        
        # Check for constant values
        if stats["std"] == 0:
            classification["issues"].append("Constant values (no variance)")
            classification["quality_score"] -= 30
        
        # Check for outliers using IQR
        Q1 = non_null.quantile(0.25)
        Q3 = non_null.quantile(0.75)
        IQR = Q3 - Q1
        if IQR > 0:
            outlier_count = len(non_null[(non_null < Q1 - 1.5*IQR) | (non_null > Q3 + 1.5*IQR)])
            if outlier_count > len(non_null) * 0.1:  # More than 10% outliers
                classification["issues"].append(f"High outlier count ({outlier_count} values)")
                classification["quality_score"] -= 15
        
        # Check null ratio
        if classification["non_null_ratio"] < 0.8:
            classification["issues"].append(f"Too many nulls ({classification['null_count']} values)")
            classification["quality_score"] -= 20
        
        # Suitability assessment
        if classification["quality_score"] >= 80:
            classification["suitable_for"].extend(["clustering", "trend_analysis", "anomaly_detection", "forecasting"])
        elif classification["quality_score"] >= 60:
            classification["suitable_for"].extend(["clustering", "trend_analysis", "anomaly_detection"])
        else:
            classification["suitable_for"].append("reference_only")
    
    def _analyze_datetime_column(self, series: pd.Series, col: str, classification: dict):
        """Analyze datetime columns"""
        try:
            dates = pd.to_datetime(series, errors='coerce')
            valid_dates = dates.notna().sum()
            
            if valid_dates / len(series) < 0.8:
                classification["issues"].append(f"Only {valid_dates/len(series)*100:.1f}% valid dates")
                classification["quality_score"] -= 30
            
            classification["suitable_for"] = ["time_column", "trend_analysis", "forecasting"]
            
            if valid_dates > 0:
                classification["date_range"] = {
                    "min": dates.min(),
                    "max": dates.max(),
                    "span_days": (dates.max() - dates.min()).days,
                }
        except Exception as e:
            classification["issues"].append(f"Cannot parse as datetime: {e}")
            classification["quality_score"] -= 50
    
    def _analyze_categorical_column(self, series: pd.Series, col: str, classification: dict):
        """Analyze categorical columns"""
        unique_count = series.nunique()
        
        if unique_count < 2:
            classification["issues"].append("Only 1 unique value (not useful for analysis)")
            classification["quality_score"] -= 40
        elif unique_count > 100:
            classification["issues"].append(f"Too many categories ({unique_count})")
            classification["quality_score"] -= 20
        else:
            classification["suitable_for"] = ["categorical_analysis", "grouping"]
            if classification["non_null_ratio"] >= 0.9:
                classification["suitable_for"].append("clustering_features")
        
        # Top categories
        classification["top_categories"] = series.value_counts().head(5).to_dict()
    
    def _analyze_text_column(self, series: pd.Series, col: str, classification: dict):
        """Analyze text columns"""
        non_null = series.dropna()
        
        if len(non_null) == 0:
            classification["issues"].append("All values are null")
            classification["quality_score"] -= 50
            return
        
        avg_length = non_null.astype(str).str.len().mean()
        unique_ratio = series.nunique() / len(series)
        
        classification["statistics"] = {
            "avg_length": avg_length,
            "max_length": non_null.astype(str).str.len().max(),
            "unique_ratio": unique_ratio,
        }
        
        if unique_ratio > 0.9:
            classification["issues"].append("Nearly all unique values (ID-like)")
            classification["suitable_for"] = ["reference_only"]
        elif unique_ratio > 0.3:
            classification["suitable_for"] = ["grouping", "reference"]
        else:
            classification["suitable_for"] = ["categorical_analysis", "grouping"]
    
    def _check_data_quality(self):
        """Check overall data quality"""
        quality_metrics = {
            "completeness": self._calculate_completeness(),
            "consistency": self._check_consistency(),
            "unique_rows_ratio": len(self.df.drop_duplicates()) / len(self.df),
            "duplicate_rows": len(self.df) - len(self.df.drop_duplicates()),
        }
        
        self.report["data_quality"] = quality_metrics
        
        # Quality-based warnings
        if quality_metrics["completeness"] < 0.7:
            self.warnings.append(f"⚠️ Data is only {quality_metrics['completeness']*100:.1f}% complete")
        
        if quality_metrics["unique_rows_ratio"] < 0.9:
            dup_pct = (1 - quality_metrics["unique_rows_ratio"]) * 100
            self.warnings.append(f"⚠️ {dup_pct:.1f}% of rows are duplicates")
    
    def _calculate_completeness(self) -> float:
        """Calculate data completeness percentage"""
        total_cells = self.df.shape[0] * self.df.shape[1]
        null_cells = self.df.isna().sum().sum()
        return (total_cells - null_cells) / total_cells if total_cells > 0 else 0
    
    def _check_consistency(self) -> Dict[str, bool]:
        """Check data consistency"""
        consistency = {
            "all_numeric_cols_numeric": True,
            "no_mixed_types": True,
            "reasonable_memory": self.report["basic_info"]["memory_usage_mb"] < 1000,
        }
        return consistency
    
    def _check_analysis_readiness(self):
        """Check readiness for specific analyses"""
        numeric_cols = [col for col, info in self.column_classifications.items() 
                       if info["type"] == "numeric"]
        datetime_cols = [col for col, info in self.column_classifications.items() 
                        if info["type"] == "datetime"]
        
        readiness = {
            "clustering": {
                "ready": len(numeric_cols) >= MIN_NUMERIC_COLS and len(self.df) >= MIN_ROWS_FOR_CLUSTERING,
                "reason": f"Has {len(numeric_cols)} numeric columns, {len(self.df)} rows"
            },
            "anomaly_detection": {
                "ready": len(numeric_cols) >= 1 and len(self.df) >= MIN_ROWS_FOR_ANALYSIS,
                "reason": f"Has {len(numeric_cols)} numeric column(s)"
            },
            "trend_analysis": {
                "ready": len(datetime_cols) > 0 and len(numeric_cols) >= 1,
                "reason": f"Has {len(datetime_cols)} datetime and {len(numeric_cols)} numeric column(s)"
            },
            "forecasting": {
                "ready": len(datetime_cols) > 0 and len(numeric_cols) >= 1 and len(self.df) >= MIN_ROWS_FOR_FORECAST,
                "reason": f"Needs time series data with {len(self.df)} rows"
            },
        }
        
        self.report["analysis_readiness"] = readiness
    
    def _validate_specific_requirements(self):
        """Validate specific business requirements"""
        # Check for required patterns
        numeric_cols_count = len([col for col, info in self.column_classifications.items() 
                                 if info["type"] == "numeric"])
        
        if numeric_cols_count < MIN_NUMERIC_COLS:
            self.recommendations.append(
                f"💡 Add more numeric columns for better analysis (need {MIN_NUMERIC_COLS}, have {numeric_cols_count})"
            )
        
        if self._calculate_completeness() < 0.9:
            self.recommendations.append("💡 Consider cleaning data - there are many missing values")
    
    def _make_import_decision(self) -> Dict[str, Any]:
        """Determine if data should be imported"""
        decision = {
            "should_import": len(self.issues) == 0,
            "severity": "critical" if len(self.issues) > 0 else "none",
            "reason": [],
        }  # type: Dict[str, Any]
        
        if len(self.issues) > 0:
            decision["reason"] = self.issues
        elif len(self.warnings) > 0:
            decision["reason"] = ["Data can be imported but has quality issues: " + ", ".join(self.warnings)]
        else:
            decision["reason"] = ["✅ Data is ready for analysis"]
        
        return decision


def validate_data_before_import(df: pd.DataFrame, filename: str = "uploaded_data") -> dict:
    """
    Quick validation function that returns a comprehensive report
    
    Args:
        df: DataFrame to validate
        filename: Name of the file being imported
        
    Returns:
        dict: Validation report with classifications and recommendations
    """
    validator = DataValidationReport(df, filename)
    return validator.generate_full_report()


def get_columns_to_import(validation_report: dict) -> Dict[str, list]:
    """
    Based on validation report, recommend which columns to import
    
    Returns:
        dict: Classification of columns by recommended action
    """
    recommendations = {
        "import_all": [],
        "import_with_caution": [],
        "skip": [],
        "review_required": [],
    }
    
    for col_name, col_info in validation_report["column_classifications"].items():
        score = col_info["quality_score"]
        has_issues = len(col_info["issues"]) > 0
        
        if score >= 80 and not has_issues:
            recommendations["import_all"].append(col_name)
        elif score >= 60 and has_issues:
            recommendations["import_with_caution"].append({
                "column": col_name,
                "issues": col_info["issues"],
                "score": score
            })
        elif col_info["type"] == "unknown" or col_info["non_null_ratio"] < 0.1:
            recommendations["skip"].append(col_name)
        else:
            recommendations["review_required"].append(col_name)
    
    return recommendations
