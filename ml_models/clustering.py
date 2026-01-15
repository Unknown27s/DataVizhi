"""K-Means Clustering with automatic optimal cluster detection (elbow & silhouette)."""

import pandas as pd
import numpy as np
from typing import Tuple, Dict, List, Optional
from sklearn.cluster import KMeans, MiniBatchKMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score, silhouette_samples

try:
    import streamlit as st
    STREAMLIT_AVAILABLE = True
except ImportError:
    STREAMLIT_AVAILABLE = False

from config import (
    CLUSTERING_MAX_CLUSTERS, CLUSTERING_RANDOM_STATE, CLUSTERING_ELBOW_METHOD,
    CLUSTERING_SAMPLE_SIZE, CLUSTERING_N_INIT, CLUSTERING_USE_MINIBATCH_THRESHOLD,
    CLUSTERING_N_JOBS
)
from utils.logger import get_logger

logger = get_logger(__name__)


def find_optimal_clusters(
    scaled_data: np.ndarray, max_clusters: Optional[int] = None, method: str = "elbow"
) -> Tuple[int, Dict]:
    """Find optimal clusters using elbow method and/or silhouette analysis."""
    max_clusters = max_clusters or CLUSTERING_MAX_CLUSTERS
    max_clusters = min(max_clusters, len(scaled_data) - 1)
    
    if max_clusters < 2:
        logger.warning(f"Not enough data for clustering optimization (need >2 samples)")
        return 2, {}
    
    logger.info(f"Finding optimal clusters (testing 2-{max_clusters})...")
    
    inertias = []
    silhouette_scores = []
    cluster_range = range(2, max_clusters + 1)
    labels_cache = {}  # Cache labels for silhouette computation
    
    # Phase 1: Compute inertias for all k values (fast)
    for n_clusters in cluster_range:
        try:
            kmeans = KMeans(
                n_clusters=n_clusters,
                random_state=CLUSTERING_RANDOM_STATE,
                n_init=CLUSTERING_N_INIT,
                max_iter=300
            )
            kmeans.fit(scaled_data)
            
            inertias.append(kmeans.inertia_)
            labels_cache[n_clusters] = kmeans.labels_
            
            logger.debug(f"  n_clusters={n_clusters}: inertia={kmeans.inertia_:.2f}")
            
        except Exception as e:
            logger.warning(f"Error evaluating n_clusters={n_clusters}: {e}")
            inertias.append(float('inf'))
            continue
    
    # Phase 2: Compute silhouette only for top candidates (optimization)
    # Find elbow point first to narrow down candidates
    elbow_k = find_elbow_point(inertias, cluster_range)
    
    # Only compute expensive silhouette scores for elbow ± 1 and best/worst inertia
    candidates = set([elbow_k, max(2, elbow_k - 1), min(max_clusters, elbow_k + 1)])
    candidates.add(cluster_range[np.argmin(inertias)])  # Best inertia
    
    logger.info(f"Computing silhouette scores for candidates: {sorted(candidates)}")
    
    # Initialize with None, compute only for candidates
    silhouette_scores: List = [None] * len(cluster_range)
    for n_clusters in candidates:
        if n_clusters in labels_cache:
            idx = n_clusters - 2
            score = silhouette_score(scaled_data, labels_cache[n_clusters])
            silhouette_scores[idx] = float(score)
            logger.debug(f"  n_clusters={n_clusters}: silhouette={score:.3f}")
    
    # Fill remaining with interpolated values for visualization
    for i in range(len(silhouette_scores)):
        if silhouette_scores[i] is None:
            silhouette_scores[i] = 0.5
    
    # Determine optimal clusters based on method
    if method == "silhouette":
        # Only consider candidates with computed scores
        valid_scores = [(i+2, s) for i, s in enumerate(silhouette_scores) if s is not None and s > 0.5]
        if valid_scores:
            optimal_n = max(valid_scores, key=lambda x: x[1])[0]
        else:
            optimal_n = elbow_k
        logger.info(f"Silhouette method selected {optimal_n} clusters")
    elif method == "elbow":
        # Elbow: find "knee" in inertia curve using inflection point
        optimal_n = elbow_k
        logger.info(f"Elbow method selected {optimal_n} clusters")
    else:  # hybrid
        # Use elbow as primary, validate with silhouette if available
        optimal_n = elbow_k
        
                # Check if silhouette scores suggest a better alternative
        sil_at_elbow = silhouette_scores[elbow_k - 2]
        if isinstance(sil_at_elbow, float):
            valid_scores = [(i+2, s) for i, s in enumerate(silhouette_scores) if isinstance(s, float)]
            if valid_scores:
                best_silhouette_k = max(valid_scores, key=lambda x: x[1])[0]
                silhouette_at_best = max(s for _, s in valid_scores)
                
                # Only override if significantly better
                if silhouette_at_best > sil_at_elbow * 1.15:
                    optimal_n = best_silhouette_k
        
        logger.info(f"Hybrid method selected {optimal_n} clusters (elbow={elbow_k})")
    
    metrics = {
        "cluster_range": list(cluster_range),
        "inertias": inertias,
        "silhouette_scores": silhouette_scores,
        "optimal_clusters": optimal_n
    }
    
    return optimal_n, metrics


def find_elbow_point(inertias: List[float], cluster_range: range) -> int:
    """Find elbow point using second derivative (where deceleration is max)."""
    if len(inertias) < 3:
        return min(cluster_range)
    
    # Calculate second differences (acceleration)
    inertias_arr = np.array(inertias)
    first_diff = np.diff(inertias_arr)
    second_diff = np.diff(first_diff)
    
    # Elbow is where second derivative is maximum (most change in deceleration)
    elbow_idx = np.argmax(second_diff) + 1  # +1 because we took differences
    
    # Ensure we pick at least cluster 2
    optimal_clusters = max(2, cluster_range[elbow_idx])
    
    return optimal_clusters


def _cache_wrapper(func):
    """Wrapper to conditionally apply Streamlit caching"""
    if STREAMLIT_AVAILABLE:
        return st.cache_data(ttl=3600, show_spinner=False)(func)
    return func

@_cache_wrapper
def perform_clustering(
    df: pd.DataFrame, numeric_cols: List[str], 
    n_clusters: Optional[int] = None, auto_clusters: bool = True
) -> Tuple[pd.DataFrame, Dict]:
    """Perform K-Means clustering with auto optimal k selection. Returns df with cluster assignments."""
    if not numeric_cols:
        logger.warning("No numeric columns provided for clustering")
        return df, {}
    
    logger.info(f"Starting clustering with {len(numeric_cols)} features...")
    
    try:
        # ====== Data Preprocessing ======
        # Extract numeric data and handle missing values in-place
        data = df[numeric_cols].fillna(df[numeric_cols].mean())
        
        if len(data) < 2:
            logger.warning("Insufficient data for clustering (need >1 samples)")
            return df, {}
        
        # ====== Intelligent Sampling for Speed ======
        # For large datasets, sample to speed up optimal-k selection
        original_size = len(data)
        if original_size > CLUSTERING_SAMPLE_SIZE:
            logger.info(f"Dataset has {original_size} rows, sampling to {CLUSTERING_SAMPLE_SIZE} for speed")
            sample_indices = np.random.RandomState(CLUSTERING_RANDOM_STATE).choice(
                original_size, 
                size=CLUSTERING_SAMPLE_SIZE, 
                replace=False
            )
            data_sample = data.iloc[sample_indices].values  # Convert to numpy array directly
        else:
            data_sample = data.values  # Convert to numpy array
            logger.info(f"Dataset has {original_size} rows, using full data")
        
        # Standardization (critical for K-Means)
        scaler = StandardScaler()
        # Fit and transform sample data
        scaled_sample = scaler.fit_transform(data_sample)
        # Transform full dataset with fitted scaler (reuse data array)
        scaled_data = scaler.transform(data.values)
        
        logger.info(f"Data scaled: sample shape={scaled_sample.shape}, full shape={scaled_data.shape}")
        
        # ====== Determine Cluster Count ======
        if auto_clusters and n_clusters is None:
            # Use sample for finding optimal k (faster, representative)
            n_clusters, metrics = find_optimal_clusters(
                scaled_sample,
                max_clusters=CLUSTERING_MAX_CLUSTERS,
                method="hybrid"
            )
        else:
            n_clusters = n_clusters or 3
            metrics = {}
            logger.info(f"Using fixed n_clusters={n_clusters}")
        
        # Ensure n_clusters is valid
        n_clusters = max(2, min(n_clusters, len(data) - 1))
        
        # ====== Fit K-Means or MiniBatch K-Means ======
        # Use MiniBatch K-Means for very large datasets (10x faster)
        use_minibatch = original_size > CLUSTERING_USE_MINIBATCH_THRESHOLD
        
        if use_minibatch:
            logger.info(f"Fitting MiniBatch K-Means with {n_clusters} clusters (dataset size: {original_size})...")
            kmeans = MiniBatchKMeans(
                n_clusters=n_clusters,
                random_state=CLUSTERING_RANDOM_STATE,
                batch_size=1024,
                max_iter=300,
                n_init=3
            )
        else:
            logger.info(f"Fitting K-Means with {n_clusters} clusters...")
            kmeans = KMeans(
                n_clusters=n_clusters,
                random_state=CLUSTERING_RANDOM_STATE,
                n_init=CLUSTERING_N_INIT,
                max_iter=300
            )
        
        # Fit on full data for representative clustering
        clusters = kmeans.fit_predict(scaled_data)
        
        # ====== Prepare Output ======
        df_out = df.copy()
        df_out['cluster'] = clusters
        
        # Get cluster centers (inverse transform to original scale)
        centers = scaler.inverse_transform(kmeans.cluster_centers_)
        center_df = pd.DataFrame(centers, columns=numeric_cols)
        center_df['cluster'] = range(n_clusters)
        
        # Calculate cluster statistics
        cluster_stats = []
        for cluster_id in range(n_clusters):
            mask = clusters == cluster_id
            cluster_data = data[mask]
            
            stats = {
                "cluster": cluster_id,
                "size": mask.sum(),
                "size_pct": f"{mask.sum() / len(data) * 100:.1f}%",
                "centroid": {col: center_df[center_df['cluster'] == cluster_id][col].values[0]
                            for col in numeric_cols}
            }
            cluster_stats.append(stats)
        
        logger.info(f"[OK] Clustering complete. Cluster sizes: {[s['size'] for s in cluster_stats]}")
        
        result = {
            "cluster_assignments": df_out,
            "cluster_centers": center_df.to_dict(orient='records'),
            "cluster_statistics": cluster_stats,
            "n_clusters": n_clusters,
            "inertia": kmeans.inertia_,
            "silhouette_score": silhouette_score(scaled_data, clusters),
            "optimization_metrics": metrics
        }
        
        return df_out, result
        
    except Exception as e:
        logger.error(f"Clustering failed: {type(e).__name__}: {e}")
        return df, {}
