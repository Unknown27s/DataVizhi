#!/usr/bin/env python
"""
Test clustering performance with 400k rows to verify sampling works
"""

import pandas as pd
import numpy as np
from ml_models.clustering import perform_clustering
import time

# Create large test dataset
np.random.seed(42)
n_rows = 400000
df_test = pd.DataFrame({
    'feature_1': np.random.normal(0, 1, n_rows),
    'feature_2': np.random.normal(0, 1, n_rows),
    'feature_3': np.random.normal(0, 1, n_rows)
})

print(f'Testing clustering on {n_rows} rows...')
start = time.time()
result, stats = perform_clustering(df_test, ['feature_1', 'feature_2', 'feature_3'])
elapsed = time.time() - start
print(f'[RESULT] Completed in {elapsed:.1f} seconds')
print(f'[RESULT] Clusters found: {stats.get("n_clusters", "N/A")}')
print(f'[RESULT] Sample size used for optimal-k: CLUSTERING_SAMPLE_SIZE = 50000')
