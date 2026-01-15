"""
Test script to demonstrate the pie chart visualization for cluster distribution
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from visualization.plots import plot_cluster_pie
import matplotlib.pyplot as plt

# Sample cluster statistics
cluster_stats = [
    {
        'cluster': 0,
        'size': 5374,
        'size_pct': '2.8%',
        'centroid': {'feature_1': 0.45, 'feature_2': 0.67, 'feature_3': 0.23}
    },
    {
        'cluster': 1,
        'size': 20043,
        'size_pct': '10.5%',
        'centroid': {'feature_1': 0.23, 'feature_2': 0.45, 'feature_3': 0.89}
    },
    {
        'cluster': 2,
        'size': 166358,
        'size_pct': '86.7%',
        'centroid': {'feature_1': 0.78, 'feature_2': 0.12, 'feature_3': 0.56}
    }
]

print("📊 Testing Cluster Pie Chart Visualization")
print("=" * 60)
print(f"Total clusters: {len(cluster_stats)}")
print(f"Total data points: {sum(s['size'] for s in cluster_stats):,}")
print()

# Generate pie chart
fig = plot_cluster_pie(cluster_stats, title="Sample Cluster Distribution (%)")

if fig:
    print("✅ Pie chart created successfully!")
    print()
    print("Cluster Details:")
    for stat in cluster_stats:
        print(f"  • Cluster {stat['cluster']}: {stat['size']:,} records ({stat['size_pct']})")
    
    # Save as example
    fig.savefig('cluster_pie_example.png', dpi=150, bbox_inches='tight')
    print()
    print("💾 Saved as: cluster_pie_example.png")
else:
    print("❌ Failed to create pie chart")

print()
print("=" * 60)
print("✅ Pie chart test completed successfully!")
