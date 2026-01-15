"""
Test script to demonstrate data validation and classification
"""
import pandas as pd
import numpy as np
from utils.data_validator import validate_data_before_import, get_columns_to_import

# Create sample data with various quality issues
np.random.seed(42)

sample_data = {
    'customer_id': range(1000),  # Good - unique identifier
    'transaction_amount': np.random.rand(1000) * 10000,  # Good - numeric, no nulls
    'purchase_date': pd.date_range('2024-01-01', periods=1000),  # Good - datetime
    'category': np.random.choice(['Electronics', 'Clothing', 'Food'], 1000),  # Good - categorical
    'region': np.random.choice(['North', 'South', 'East', 'West'], 1000),  # Good - categorical
    'income_level': np.where(np.random.rand(1000) > 0.2, np.random.rand(1000) * 100000, np.nan),  # 20% nulls
    'email': ['user_' + str(i) + '@example.com' for i in range(1000)],  # Nearly unique text
    'all_nulls_column': [np.nan] * 1000,  # All nulls - should be flagged
    'constant_value': [42] * 1000,  # Constant - no variance
    'quality_score': np.random.normal(75, 15, 1000),  # Good - numeric with variance
}

df = pd.DataFrame(sample_data)

# Run validation
print("\n" + "="*80)
print("DATA VALIDATION & CLASSIFICATION REPORT")
print("="*80 + "\n")

validation_report = validate_data_before_import(df, "sample_data.csv")

# Display results
print(f"📁 File: {validation_report['filename']}")
print(f"📊 Shape: {validation_report['basic_info']['shape'][0]} rows × {validation_report['basic_info']['shape'][1]} columns")
print(f"💾 Memory: {validation_report['basic_info']['memory_usage_mb']:.2f} MB")
print(f"📈 Completeness: {validation_report['data_quality']['completeness']*100:.1f}%")
print(f"🔀 Unique Rows: {validation_report['data_quality']['unique_rows_ratio']*100:.1f}%")

# Import decision
decision = validation_report["import_decision"]
print(f"\n🔐 IMPORT DECISION: {decision['severity'].upper()}")
print(f"   Should Import: {'YES ✅' if decision['should_import'] else 'NO ❌'}")
for reason in decision['reason']:
    print(f"   • {reason}")

# Column classifications
print(f"\n📋 COLUMN CLASSIFICATION:")
print("-" * 80)

for col_name, col_info in validation_report["column_classifications"].items():
    quality = col_info['quality_score']
    color_bar = "█" * (quality // 10) + "░" * (10 - quality // 10)
    print(f"\n{col_name.upper()}")
    print(f"  Type: {col_info['type']:<12} | Quality: [{color_bar}] {quality}/100")
    print(f"  Non-Null: {col_info['non_null_ratio']*100:.1f}% | Unique: {col_info['unique_values']}")
    print(f"  Suitable for: {', '.join(col_info['suitable_for']) if col_info['suitable_for'] else 'None'}")
    if col_info['issues']:
        print(f"  ⚠️  Issues: {', '.join(col_info['issues'])}")

# Column recommendations
print(f"\n\n✅ IMPORT RECOMMENDATIONS:")
print("-" * 80)

recommendations = get_columns_to_import(validation_report)

print(f"\n✅ IMPORT ALL ({len(recommendations['import_all'])} columns):")
for col in recommendations['import_all']:
    print(f"  • {col}")

if recommendations['import_with_caution']:
    print(f"\n⚠️  IMPORT WITH CAUTION ({len(recommendations['import_with_caution'])} columns):")
    for item in recommendations['import_with_caution']:
        print(f"  • {item['column']} (Score: {item['score']}/100)")
        for issue in item['issues']:
            print(f"      - {issue}")

if recommendations['skip']:
    print(f"\n❌ SKIP ({len(recommendations['skip'])} columns):")
    for col in recommendations['skip']:
        print(f"  • {col}")

if recommendations['review_required']:
    print(f"\n🔍 REVIEW REQUIRED ({len(recommendations['review_required'])} columns):")
    for col in recommendations['review_required']:
        print(f"  • {col}")

# Analysis readiness
print(f"\n\n📊 ANALYSIS READINESS:")
print("-" * 80)

readiness = validation_report["analysis_readiness"]
for analysis_name, analysis_info in readiness.items():
    status = "✅ READY" if analysis_info["ready"] else "❌ NOT READY"
    print(f"{analysis_name.upper().replace('_', ' '):.<30} {status}")
    print(f"   └─ {analysis_info['reason']}\n")

# Recommendations
if validation_report["recommendations"]:
    print(f"💡 RECOMMENDATIONS:")
    print("-" * 80)
    for rec in validation_report["recommendations"]:
        print(f"{rec}\n")

print("="*80)
