"""Visualization Module - Charts for time series, categories, forecasts, and clusters."""

import matplotlib.pyplot as plt
import matplotlib as mpl
import pandas as pd
import numpy as np
from typing import Optional, List, Dict

from config import (
    PLOT_STYLE, PLOT_FIGSIZE_WIDE, PLOT_FIGSIZE_SQUARE, PLOT_COLOR_PALETTE,
    PLOT_COLORS, PLOT_ALPHA_DEFAULT, PLOT_LINE_WIDTH_DEFAULT, PLOT_SHOW_GRID,
)
from utils.logger import get_logger

logger = get_logger(__name__)
plt.style.use(PLOT_STYLE)


def plot_trend_over_time(
    df: pd.DataFrame, time_col: str, value_col: str, change_points: Optional[List] = None
):
    """Time series trend with rolling average and change points."""
    try:
        if df is None or df.empty:
            logger.warning("Empty dataframe for trend")
            return None
        
        fig, ax = plt.subplots(figsize=PLOT_FIGSIZE_WIDE)
        
        # Parse dates and sort
        df_copy = df.copy()
        df_copy[time_col] = pd.to_datetime(df_copy[time_col], dayfirst=True, errors='coerce')
        df_copy = df_copy.dropna(subset=[time_col])
        
        if df_copy.empty:
            ax.text(0.5, 0.5, 'No valid dates', ha='center', va='center')
            return fig
        
        # Aggregate by date (handles duplicates)
        agg_df = df_copy.groupby(time_col)[value_col].sum().reset_index().sort_values(by=time_col)
        
        # Plot actual values
        ax.plot(agg_df[time_col], agg_df[value_col], label='Actual', 
                color=PLOT_COLORS['primary'], alpha=PLOT_ALPHA_DEFAULT, 
                linewidth=PLOT_LINE_WIDTH_DEFAULT)
        
        # Add rolling average
        window = max(3, int(len(agg_df) * 0.1))
        rolling = agg_df[value_col].rolling(window=window).mean()
        ax.plot(agg_df[time_col], rolling, label=f'{window}-Period Average', 
                color=PLOT_COLORS['secondary'], linestyle='--', 
                linewidth=PLOT_LINE_WIDTH_DEFAULT)
        
        # Mark change points
        if change_points:
            for i, cp in enumerate(change_points):
                ax.axvline(x=cp, color=PLOT_COLORS['highlight'], linestyle=':', 
                          linewidth=1.5, label='Change Point' if i == 0 else '')
        
        ax.set_title(f"Trend: {value_col}", fontsize=14, fontweight='bold')
        ax.set_xlabel(time_col, fontsize=11)
        ax.set_ylabel(value_col, fontsize=11)
        ax.legend(loc='best')
        if PLOT_SHOW_GRID:
            ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        logger.info(f"[OK] Trend plot: {value_col}")
        return fig
        
    except Exception as e:
        logger.error(f"Trend plot error: {e}")
        return None


def plot_category_comparison(
    df: pd.DataFrame, cat_col: str, value_col: str
):
    """Bar chart comparing values across categories (top 15)."""
    try:
        if df is None or df.empty:
            logger.warning("Empty dataframe for category comparison")
            return None
        
        fig, ax = plt.subplots(figsize=PLOT_FIGSIZE_WIDE)
        
        # Aggregate by category (mean) and get top 15
        data = df.groupby(cat_col)[value_col].mean().sort_values(ascending=False).head(15)
        
        if data.empty:
            ax.text(0.5, 0.5, 'No data', ha='center', va='center')
            return fig
        
        # Color palette
        colors = plt.cm.get_cmap(PLOT_COLOR_PALETTE)(np.linspace(0, 0.8, len(data)))
        
        data.plot(kind='bar', ax=ax, color=colors, legend=False)
        
        ax.set_title(f"Comparison: {value_col} by {cat_col}", fontsize=14, fontweight='bold')
        ax.set_xlabel(cat_col, fontsize=11)
        ax.set_ylabel(f"Average {value_col}", fontsize=11)
        ax.tick_params(axis='x', rotation=45)
        
        if PLOT_SHOW_GRID:
            ax.grid(True, alpha=0.3, axis='y')
        
        plt.tight_layout()
        logger.info(f"[OK] Category comparison: {len(data)} categories")
        return fig
        
    except Exception as e:
        logger.error(f"Category plot error: {e}")
        return None


def plot_forecast_overlay(
    history_series: pd.Series, forecast_series: pd.Series, conf_int: Optional[pd.DataFrame] = None
):
    """Overlay historical data with forecast and confidence interval with enhanced insights."""
    try:
        if history_series is None or history_series.empty:
            logger.warning("Empty history series for forecast")
            return None
        
        fig, ax = plt.subplots(figsize=PLOT_FIGSIZE_WIDE)
        
        # Historical data
        ax.plot(history_series.index, history_series.values, label='Historical', 
                color=PLOT_COLORS['dark'], linewidth=PLOT_LINE_WIDTH_DEFAULT, marker='o', markersize=3)
        
        # Forecast
        if forecast_series is not None and not forecast_series.empty:
            ax.plot(forecast_series.index, forecast_series.values, label='Forecast', 
                    color=PLOT_COLORS['accent'], linestyle='--', 
                    linewidth=PLOT_LINE_WIDTH_DEFAULT + 0.5, marker='s', markersize=4)
            
            # Confidence interval
            if conf_int is not None and len(conf_int) > 0:
                ax.fill_between(forecast_series.index, conf_int.iloc[:, 0], conf_int.iloc[:, 1],
                               color=PLOT_COLORS['accent'], alpha=0.2, label='95% CI')
            
            # Mark transition point between historical and forecast
            last_historical = history_series.iloc[-1]
            first_forecast = forecast_series.iloc[0]
            transition_date = history_series.index[-1]
            ax.axvline(x=transition_date, color='gray', linestyle=':', linewidth=1.5, alpha=0.7)
            ax.text(transition_date, ax.get_ylim()[1] * 0.95, ' Today', 
                   fontsize=9, color='gray', va='top')
            
            # Highlight peak and trough in forecast
            peak_idx = forecast_series.idxmax()
            trough_idx = forecast_series.idxmin()
            peak_val = forecast_series.max()
            trough_val = forecast_series.min()
            
            ax.plot(peak_idx, peak_val, 'g^', markersize=10, label=f'Peak: {peak_val:,.0f}')
            ax.plot(trough_idx, trough_val, 'rv', markersize=10, label=f'Trough: {trough_val:,.0f}')
            
            # Add annotations for forecast period
            forecast_start = forecast_series.index[0].strftime('%b %Y')
            forecast_end = forecast_series.index[-1].strftime('%b %Y')
            
            # Calculate trend direction
            if first_forecast < forecast_series.iloc[-1]:
                trend_arrow = '↗'
                trend_color = 'green'
            elif first_forecast > forecast_series.iloc[-1]:
                trend_arrow = '↘'
                trend_color = 'red'
            else:
                trend_arrow = '→'
                trend_color = 'gray'
            
            # Add forecast info box
            info_text = f'Forecast: {forecast_start} to {forecast_end}\n'
            info_text += f'Trend: {trend_arrow} '
            ax.text(0.02, 0.98, info_text, transform=ax.transAxes,
                   fontsize=9, verticalalignment='top',
                   bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.3))
        
        ax.set_title("Time Series Forecast", fontsize=14, fontweight='bold')
        ax.set_xlabel("Time", fontsize=11)
        ax.set_ylabel("Value", fontsize=11)
        ax.legend(loc='best', fontsize=9)
        if PLOT_SHOW_GRID:
            ax.grid(True, alpha=0.3)
        
        # Rotate x-axis labels for better readability
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        logger.info("[OK] Forecast plot created")
        return fig
        
    except Exception as e:
        logger.error(f"Forecast plot error: {e}")
        return None


def plot_growth_strength(
    metrics_dict: Dict[str, float], title: str = "Growth / Change %"
):
    """Bar chart showing growth percentages (green=positive, red=negative)."""
    try:
        if not metrics_dict:
            logger.warning("Empty metrics dict for growth")
            return None
        
        fig, ax = plt.subplots(figsize=PLOT_FIGSIZE_SQUARE)
        
        items = list(metrics_dict.keys())
        values = list(metrics_dict.values())
        colors = [PLOT_COLORS['positive'] if v >= 0 else PLOT_COLORS['negative'] for v in values]
        
        bars = ax.bar(items, values, color=colors, alpha=PLOT_ALPHA_DEFAULT)
        
        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{height:.1f}%', ha='center', 
                   va='bottom' if height >= 0 else 'top', fontsize=9)
        
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.set_ylabel("Growth %", fontsize=11)
        ax.axhline(0, color='black', linewidth=0.8)
        ax.tick_params(axis='x', rotation=45)
        
        if PLOT_SHOW_GRID:
            ax.grid(True, alpha=0.3, axis='y')
        
        plt.tight_layout()
        logger.info(f"[OK] Growth plot: {len(items)} metrics")
        return fig
        
    except Exception as e:
        logger.error(f"Growth plot error: {e}")
        return None


def plot_multi_metric_line(
    df: pd.DataFrame, time_col: str, value_cols: List[str]
):
    """Multi-line chart comparing multiple metrics over time."""
    try:
        if df is None or df.empty or not value_cols:
            logger.warning("Invalid input to multi-metric plot")
            return None
        
        fig, ax = plt.subplots(figsize=PLOT_FIGSIZE_WIDE)
        
        # Parse dates
        df_copy = df.copy()
        df_copy[time_col] = pd.to_datetime(df_copy[time_col], dayfirst=True, errors='coerce')
        df_copy = df_copy.dropna(subset=[time_col])
        
        if df_copy.empty:
            ax.text(0.5, 0.5, 'No valid dates', ha='center', va='center')
            return fig
        
        # Color cycle
        color_keys = ['primary', 'secondary', 'accent', 'positive', 'highlight']
        colors = [PLOT_COLORS[color_keys[i % len(color_keys)]] for i in range(len(value_cols))]
        
        for i, col in enumerate(value_cols):
            try:
                agg_df = df_copy.groupby(time_col)[col].sum().reset_index().sort_values(by=time_col)
                ax.plot(agg_df[time_col], agg_df[col], label=col, 
                       color=colors[i], linewidth=PLOT_LINE_WIDTH_DEFAULT)
            except Exception as e:
                logger.warning(f"Could not plot {col}: {e}")
                continue
        
        ax.set_title(f"Comparison: {', '.join(value_cols)}", fontsize=14, fontweight='bold')
        ax.set_xlabel(time_col, fontsize=11)
        ax.set_ylabel("Value", fontsize=11)
        ax.legend(loc='best')
        
        if PLOT_SHOW_GRID:
            ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        logger.info(f"[OK] Multi-metric plot: {len(value_cols)} metrics")
        return fig
        
    except Exception as e:
        logger.error(f"Multi-metric plot error: {e}")
        return None


def plot_clusters_2d(
    data: np.ndarray, clusters: np.ndarray, centers: np.ndarray,
    feature_names: Optional[List[str]] = None, title: str = "Data Clusters"
):
    """
    2D scatter plot of clustered data with centroids marked.
    
    Automatically uses first 2 features. Each cluster gets unique color.
    """
    try:
        if len(data) < 2 or len(clusters) == 0:
            logger.warning("Insufficient data for cluster plot")
            return None
        
        fig, ax = plt.subplots(figsize=PLOT_FIGSIZE_SQUARE)
        
        n_clusters = len(np.unique(clusters))
        colors = plt.cm.get_cmap(PLOT_COLOR_PALETTE)(np.linspace(0, 0.9, n_clusters))
        
        # Plot each cluster
        for i in range(n_clusters):
            mask = clusters == i
            ax.scatter(data[mask, 0], data[mask, 1], c=[colors[i]], 
                      label=f'Cluster {i}', alpha=PLOT_ALPHA_DEFAULT, s=50)
        
        # Plot centroids
        ax.scatter(centers[:, 0], centers[:, 1], c='red', marker='X', s=300,
                  edgecolor='black', linewidth=2, label='Centroids', zorder=5)
        
        # Labels
        x_label = feature_names[0] if feature_names else "Feature 1"
        y_label = feature_names[1] if feature_names else "Feature 2"
        
        ax.set_xlabel(x_label, fontsize=11)
        ax.set_ylabel(y_label, fontsize=11)
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.legend(loc='best', fontsize=9)
        
        if PLOT_SHOW_GRID:
            ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        logger.info(f"[OK] Cluster plot: {n_clusters} clusters, {len(data)} points")
        return fig
        
    except Exception as e:
        logger.error(f"Cluster plot error: {e}")
        return None


def plot_cluster_distribution(
    cluster_stats: List[Dict], title: str = "Cluster Sizes"
):
    """
    Bar chart showing how data is distributed across clusters.
    
    Displays both count and percentage for each cluster.
    """
    try:
        if not cluster_stats:
            logger.warning("No cluster stats for distribution plot")
            return None
        
        fig, ax = plt.subplots(figsize=PLOT_FIGSIZE_SQUARE)
        
        clusters = [f"C{s['cluster']}" for s in cluster_stats]
        sizes = [s['size'] for s in cluster_stats]
        
        colors = plt.cm.get_cmap(PLOT_COLOR_PALETTE)(np.linspace(0, 0.9, len(clusters)))
        
        bars = ax.bar(clusters, sizes, color=colors, alpha=PLOT_ALPHA_DEFAULT)
        
        # Add labels on bars
        for i, bar in enumerate(bars):
            height = bar.get_height()
            pct = cluster_stats[i].get('size_pct', '0%')
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{int(height)}\n({pct})', ha='center', va='bottom', fontsize=9)
        
        ax.set_xlabel("Cluster", fontsize=11)
        ax.set_ylabel("Data Points", fontsize=11)
        ax.set_title(title, fontsize=14, fontweight='bold')
        
        if PLOT_SHOW_GRID:
            ax.grid(True, alpha=0.3, axis='y')
        
        plt.tight_layout()
        logger.info(f"[OK] Cluster distribution: {len(clusters)} clusters")
        return fig
        
    except Exception as e:
        logger.error(f"Cluster distribution error: {e}")
        return None


def plot_elbow_curve(
    cluster_range: List[int], inertias: List[float],
    optimal_k: Optional[int] = None
):
    """
    Elbow curve for optimal cluster selection.
    
    Shows inertia decrease with more clusters. Marks optimal k.
    """
    try:
        if not cluster_range or not inertias:
            logger.warning("Invalid data for elbow plot")
            return None
        
        fig, ax = plt.subplots(figsize=PLOT_FIGSIZE_WIDE)
        
        # Remove inf values for plotting
        valid_idx = [i for i, v in enumerate(inertias) if v != float('inf')]
        valid_range = [cluster_range[i] for i in valid_idx]
        valid_inertias = [inertias[i] for i in valid_idx]
        
        # Plot curve
        ax.plot(valid_range, valid_inertias, marker='o', color=PLOT_COLORS['primary'],
               linewidth=PLOT_LINE_WIDTH_DEFAULT, markersize=6)
        
        # Mark optimal k
        if optimal_k and optimal_k in valid_range:
            idx = valid_range.index(optimal_k)
            ax.plot(optimal_k, valid_inertias[idx], 'r*', markersize=20,
                   label=f'Optimal k={optimal_k}')
        
        ax.set_xlabel("Number of Clusters", fontsize=11)
        ax.set_ylabel("Inertia", fontsize=11)
        ax.set_title("Elbow Curve - Cluster Optimization", fontsize=14, fontweight='bold')
        ax.legend(loc='best')
        
        if PLOT_SHOW_GRID:
            ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        logger.info("[OK] Elbow curve plot created")
        return fig
        
    except Exception as e:
        logger.error(f"Elbow plot error: {e}")
        return None


def plot_cluster_pie(
    cluster_stats: List[Dict], title: str = "Cluster Distribution (%)"
):
    """
    Pie chart showing cluster distribution as percentages.
    
    Displays each cluster's proportion of the total dataset with labels and percentages.
    """
    try:
        if not cluster_stats:
            logger.warning("No cluster stats for pie chart")
            return None
        
        fig, ax = plt.subplots(figsize=PLOT_FIGSIZE_SQUARE)
        
        clusters = [f"Cluster {s['cluster']}" for s in cluster_stats]
        sizes = [s['size'] for s in cluster_stats]
        percentages = [s.get('size_pct', '0%') for s in cluster_stats]
        
        colors = plt.cm.get_cmap(PLOT_COLOR_PALETTE)(np.linspace(0, 0.9, len(clusters)))
        
        # Create pie chart with labels and autopct
        wedges, texts, autotexts = ax.pie(
            sizes, 
            labels=clusters,
            colors=colors,
            autopct='%1.1f%%',
            startangle=90,
            textprops={'fontsize': 10}
        )
        
        # Style the percentage text (inside pie)
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontweight('bold')
            autotext.set_fontsize(11)
        
        # Style the labels
        for text in texts:
            text.set_fontsize(11)
            text.set_fontweight('bold')
        
        ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
        
        # Add a legend with cluster sizes for reference
        legend_labels = [f'{clusters[i]} ({sizes[i]:,} records)' 
                        for i in range(len(clusters))]
        ax.legend(legend_labels, loc='center left', bbox_to_anchor=(1, 0, 0.5, 1),
                 fontsize=9)
        
        plt.tight_layout()
        logger.info(f"[OK] Cluster pie chart: {len(clusters)} clusters")
        return fig
        
    except Exception as e:
        logger.error(f"Cluster pie chart error: {e}")
        return None
