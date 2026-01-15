import streamlit as st
import pandas as pd
import sys
import os
import io

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ingestion.loader import load_file
from schema.analyzer import analyze_schema
from decision_engine.rules import decide_analysis
from ml_models.forecasting import perform_forecast
from ml_models.anomaly import detect_anomalies
from ml_models.clustering import perform_clustering
from ml_models.analytics import calculate_trend_metrics, detect_change_points
from visualization.plots import (
    plot_trend_over_time, 
    plot_category_comparison, 
    plot_forecast_overlay, 
    plot_growth_strength,
    plot_clusters_2d,
    plot_cluster_distribution,
    plot_elbow_curve,
    plot_cluster_pie
)
from llm.ollama_client import generate_insights, get_client
from utils.data_validator import validate_data_before_import, get_columns_to_import

# --- UI Config ---
st.set_page_config(page_title="DataVizhi", page_icon="📊", layout="wide")

st.title("📊 DataVizhi – Local AI Data Analysis")
st.markdown("**Secure, Offline, CPU-Optimized Data Intelligence**")

# --- 1. Data Ingestion & Validation ---
st.sidebar.header("1. Upload Data")
# Enable multiple files
uploaded_files = st.sidebar.file_uploader("Upload Excel or CSV (Multiple allowed)", type=['csv', 'xlsx'], accept_multiple_files=True)

if uploaded_files:
    try:
        # Load and Concatenate Data
        all_dfs = []
        total_files = len(uploaded_files)
        
        progress_bar = st.sidebar.progress(0)
        
        for i, file in enumerate(uploaded_files):
            df_chunk = load_file(file)
            all_dfs.append(df_chunk)
            progress_bar.progress((i + 1) / total_files)
            
        progress_bar.empty()
        
        if not all_dfs:
            st.error("No valid data found in uploaded files.")
            st.stop()
            
        # Concatenate
        if len(all_dfs) == 1:
            df = all_dfs[0]
        else:
            df = pd.concat(all_dfs, ignore_index=True)
        
        # --- DATA VALIDATION & CLASSIFICATION ---
        st.subheader("📋 Data Validation & Column Classification")
        
        with st.spinner("Analyzing data structure and quality..."):
            validation_report = validate_data_before_import(df, uploaded_files[0].name if hasattr(uploaded_files[0], 'name') else "uploaded_data")
            column_recommendations = get_columns_to_import(validation_report)
        
        # Display import decision
        import_decision = validation_report["import_decision"]
        
        if import_decision["should_import"]:
            st.success("✅ Data is ready for analysis!")
        else:
            st.error(f"❌ Cannot import data: {', '.join(import_decision['reason'])}")
            st.stop()
        
        # Show warnings if any
        if validation_report["warnings"]:
            for warning in validation_report["warnings"]:
                st.warning(warning)
        
        # Display basic info
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Rows", f"{validation_report['basic_info']['total_rows']:,}")
        with col2:
            st.metric("Total Columns", validation_report['basic_info']['total_columns'])
        with col3:
            completeness = (validation_report['data_quality']['completeness'] * 100)
            st.metric("Data Completeness", f"{completeness:.1f}%")
        with col4:
            dup_ratio = validation_report['data_quality']['unique_rows_ratio'] * 100
            st.metric("Unique Rows", f"{dup_ratio:.1f}%")
        
        # Column Classification Tabs
        tab1, tab2, tab3, tab4 = st.tabs(["✅ Import All", "⚠️ Import with Caution", "❌ Skip", "🔍 Review Required"])
        
        with tab1:
            st.markdown("### Columns with High Quality (Safe to Import)")
            if column_recommendations["import_all"]:
                cols_to_show = column_recommendations["import_all"]
                st.info(f"**{len(cols_to_show)} columns** are ready for analysis:")
                for col in cols_to_show:
                    col_info = validation_report["column_classifications"][col]
                    st.write(f"- **{col}** ({col_info['type']}, {col_info['non_null_ratio']*100:.1f}% complete, "
                            f"Quality: {col_info['quality_score']}/100)")
            else:
                st.info("No columns in this category")
        
        with tab2:
            st.markdown("### Columns with Quality Issues (Use Cautiously)")
            if column_recommendations["import_with_caution"]:
                for item in column_recommendations["import_with_caution"]:
                    col = item["column"]
                    col_info = validation_report["column_classifications"][col]
                    with st.expander(f"🔧 {col} (Quality: {item['score']}/100)"):
                        st.write(f"**Type:** {col_info['type']}")
                        st.write(f"**Completeness:** {col_info['non_null_ratio']*100:.1f}%")
                        st.write(f"**Issues:**")
                        for issue in item["issues"]:
                            st.write(f"  • {issue}")
            else:
                st.info("No columns in this category")
        
        with tab3:
            st.markdown("### Columns to Skip (Not Suitable for Analysis)")
            if column_recommendations["skip"]:
                st.warning(f"**{len(column_recommendations['skip'])} columns** are recommended to skip:")
                for col in column_recommendations["skip"]:
                    col_info = validation_report["column_classifications"][col]
                    reason = col_info["issues"][0] if col_info["issues"] else "Not suitable for analysis"
                    st.write(f"- {col}: {reason}")
            else:
                st.info("No columns in this category")
        
        with tab4:
            st.markdown("### Columns Requiring Manual Review")
            if column_recommendations["review_required"]:
                for col in column_recommendations["review_required"]:
                    col_info = validation_report["column_classifications"][col]
                    with st.expander(f"🔍 {col} ({col_info['type']})"):
                        st.write(f"**Quality Score:** {col_info['quality_score']}/100")
                        st.write(f"**Non-Null Ratio:** {col_info['non_null_ratio']*100:.1f}%")
                        st.write(f"**Unique Values:** {col_info['unique_values']}")
                        if col_info["issues"]:
                            st.write("**Issues:**")
                            for issue in col_info["issues"]:
                                st.write(f"  • {issue}")
            else:
                st.info("No columns in this category")
        
        # Analysis Readiness
        st.markdown("### 📊 Analysis Readiness")
        readiness = validation_report["analysis_readiness"]
        
        col1, col2, col3, col4 = st.columns(4)
        analyses = [
            ("clustering", "🎯 Clustering", col1),
            ("anomaly_detection", "🚨 Anomaly Detection", col2),
            ("trend_analysis", "📈 Trend Analysis", col3),
            ("forecasting", "🔮 Forecasting", col4),
        ]
        
        for analysis_key, label, col in analyses:
            with col:
                analysis = readiness[analysis_key]
                status = "✅ Ready" if analysis["ready"] else "❌ Not Ready"
                st.write(f"**{label}**")
                st.write(status)
                st.caption(analysis["reason"])
        
        # Recommendations
        if validation_report["recommendations"]:
            st.markdown("### 💡 Recommendations")
            for rec in validation_report["recommendations"]:
                st.info(rec)
            
        st.success(f"Loaded {len(uploaded_files)} files: {df.shape[0]} rows, {df.shape[1]} columns")
        
        # --- 2. Schema Analysis ---
        st.subheader("2. Automatic Schema Understanding")
        with st.spinner("Analyzing data structure..."):
            schema = analyze_schema(df)
            
        col1, col2, col3 = st.columns(3)
        with col1:
            st.info(f"**Dt/Time Column:** {schema['time_column'] if schema['time_column'] else 'Not Detected'}")
        with col2:
            st.info(f"**Numeric Columns:** {len(schema['numeric_columns'])}")
        with col3:
            st.info(f"**Geo/Categorical:** {len(schema['geo_columns'])} / {len(schema['categorical_columns'])}")
            
        with st.expander("View Raw Data Snippet"):
            st.dataframe(df.head())
            
        # --- 3. Decision Engine ---
        decisions = decide_analysis(schema)
        # st.write("Decision Engine Logic:", decisions) # Debug
        
        # --- 4. ML & Statistics Pipeline ---
        st.subheader("3. AI Analysis & Visualization")
        
        analysis_summary = {
            "dataset_shape": df.shape,
            "trends": [],
            "anomalies": [],
            "clusters": []
        }
        
        # A. Forecasting & Trends
        if decisions['run_forecast'] and schema['time_column']:
            st.markdown("### 📈 Trend & Forecasting")
            
            # 1. Feature: Time Granularity Switch
            freq_option = st.radio("Time Granularity:", ["Daily", "Weekly", "Monthly"], index=1, horizontal=True)
            freq_map = {"Daily": "D", "Weekly": "W", "Monthly": "M"}
            
            # 2. Forecast horizon control
            default_steps = 12 if freq_option == "Monthly" else 8
            max_steps = 36 if freq_option == "Monthly" else 26
            forecast_steps = st.slider(
                "Forecast periods", min_value=3, max_value=max_steps, value=default_steps,
                help="Number of future periods to predict (aligned with selected granularity)."
            )
            
            target_col = st.selectbox("Select metric to forecast:", schema['numeric_columns'], index=0)
            
            with st.spinner(f"Analyzing {target_col}..."):
                # Pre-process for granularity
                df[schema['time_column']] = pd.to_datetime(df[schema['time_column']], dayfirst=True, errors='coerce')
                ts_df = df.groupby(schema['time_column'])[target_col].sum().reset_index().set_index(schema['time_column'])
                ts_resampled = ts_df.resample(freq_map[freq_option]).sum()
                
                # Metrics Calculation
                metrics = calculate_trend_metrics(ts_resampled[target_col])
                change_points = detect_change_points(ts_resampled[target_col])
                
                # Display Badges
                if metrics:
                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("Direction", metrics['direction'])
                    m2.metric("Growth %", f"{metrics['growth_rate_pct']}%")
                    m3.metric("Strength", metrics['strength'])
                    m4.metric("Confidence (R²)", metrics['r_squared'])
                
                if change_points:
                    st.caption(f"⚠️ Structural Change Points detected at: {[str(d.date()) for d in change_points]}")
                
                # Forecasting
                forecast_res = perform_forecast(
                    df,
                    schema['time_column'],
                    target_col,
                    steps=forecast_steps
                ) # Note: Forecasting internal logic currently handles aggregation too, might need sync.
                
                if forecast_res:
                    # Display additional forecast insights
                    st.markdown("#### 🔮 Forecast Insights")
                    
                    # Create metrics row for forecast details
                    fc1, fc2, fc3, fc4, fc5 = st.columns(5)
                    
                    with fc1:
                        st.metric("Trend Direction", forecast_res.get('trend_direction', 'N/A'))
                    
                    with fc2:
                        peak_date = forecast_res.get('forecast_peak_date')
                        if peak_date:
                            st.metric("Peak Expected", peak_date.strftime('%b %Y'))
                        else:
                            st.metric("Peak Expected", "N/A")
                    
                    with fc3:
                        peak_val = forecast_res.get('forecast_peak', 0)
                        st.metric("Peak Value", f"{peak_val:,.0f}")
                    
                    with fc4:
                        trough_date = forecast_res.get('forecast_trough_date')
                        if trough_date:
                            st.metric("Trough Expected", trough_date.strftime('%b %Y'))
                        else:
                            st.metric("Trough Expected", "N/A")
                    
                    with fc5:
                        volatility = forecast_res.get('forecast_volatility', 0)
                        st.metric("Volatility (σ)", f"{volatility:,.0f}")
                    
                    # Forecast period info
                    period_start = forecast_res.get('forecast_period_start')
                    period_end = forecast_res.get('forecast_period_end')
                    if period_start and period_end:
                        st.info(f"📅 **Forecast Period:** {period_start.strftime('%B %d, %Y')} to {period_end.strftime('%B %d, %Y')}")
                    
                    # Plots
                    c1, c2 = st.columns(2)
                    with c1:
                        # Pass change points to plot if possible (Need to update plot func)
                        st.pyplot(plot_trend_over_time(df, schema['time_column'], target_col))
                    with c2:
                        fig_forecast = plot_forecast_overlay(
                            forecast_res['history'], 
                            forecast_res['forecast'], 
                            forecast_res['conf_int']
                        )
                        st.pyplot(fig_forecast)
                    
                    # Actionable insights
                    st.markdown("#### 💡 Key Takeaways")
                    
                    trend_dir = forecast_res.get('trend_direction', 'Stable')
                    growth_rate = forecast_res.get('growth_rate', 0)
                    
                    if trend_dir == "Upward":
                        st.success(f"📈 **Positive Trend:** The metric is expected to grow by **{abs(growth_rate):.1f}%** over the forecast period. Consider scaling resources to meet increasing demand.")
                    elif trend_dir == "Downward":
                        st.warning(f"📉 **Declining Trend:** The metric may decrease by **{abs(growth_rate):.1f}%**. Investigate potential causes and implement corrective measures.")
                    else:
                        st.info(f"➡️ **Stable Trend:** The metric is expected to remain relatively stable with minimal change (**{abs(growth_rate):.1f}%**).")
                    
                    # Peak and Trough insights
                    if peak_date and trough_date:
                        peak_str = peak_date.strftime('%B %Y')
                        trough_str = trough_date.strftime('%B %Y')
                        
                        if peak_date > trough_date:
                            st.write(f"🔻 Lowest point expected in **{trough_str}**, followed by recovery peaking in **{peak_str}**.")
                        else:
                            st.write(f"🔺 Peak expected in **{peak_str}**, followed by decline reaching lowest point in **{trough_str}**.")

                    # Export options: forecast data and chart
                    forecast_df = pd.DataFrame({
                        schema['time_column']: forecast_res['forecast'].index,
                        'forecast': forecast_res['forecast'].values,
                        'conf_lower': forecast_res['conf_int'].iloc[:, 0].values,
                        'conf_upper': forecast_res['conf_int'].iloc[:, 1].values,
                        'type': 'forecast'
                    })

                    history_df = pd.DataFrame({
                        schema['time_column']: forecast_res['history'].index,
                        'value': forecast_res['history'].values,
                        'type': 'history'
                    })

                    export_df = pd.concat([history_df.rename(columns={'value': 'forecast'}), forecast_df], ignore_index=True)

                    col_dl1, col_dl2 = st.columns(2)
                    with col_dl1:
                        st.download_button(
                            label="💾 Download forecast CSV",
                            data=export_df.to_csv(index=False),
                            file_name=f"forecast_{target_col}.csv",
                            mime="text/csv"
                        )

                    with col_dl2:
                        if fig_forecast:
                            buf = io.BytesIO()
                            fig_forecast.savefig(buf, format='png', bbox_inches='tight')
                            buf.seek(0)
                            st.download_button(
                                label="🖼️ Download forecast chart (PNG)",
                                data=buf,
                                file_name=f"forecast_{target_col}.png",
                                mime="image/png"
                            )
                else:
                    st.warning("Forecasting failed (possibly insufficient data).")
                    
        # B. Category Comparison & Multi-Metric
        st.markdown("### 📊 Comparisons")
        
        # Multi-Metric Switch
        comp_type = st.radio("Comparison Type:", ["Category Bar Chart", "Multi-Metric Trend"], horizontal=True)
        
        if comp_type == "Category Bar Chart":
            if schema['categorical_columns'] and schema['numeric_columns']:
                cat_col = st.selectbox("Compare by Category:", schema['categorical_columns'])
                num_col = st.selectbox("Metric:", schema['numeric_columns'], key='cat_metric')
                st.pyplot(plot_category_comparison(df, cat_col, num_col))
        else:
            # Multi-Metric Line
            if len(schema['numeric_columns']) > 1:
                selected_cols = st.multiselect("Select Metrics to Compare (Max 3 recommended):", schema['numeric_columns'], default=schema['numeric_columns'][:2])
                if selected_cols:
                   from visualization.plots import plot_multi_metric_line
                   st.pyplot(plot_multi_metric_line(df, schema['time_column'], selected_cols))
            else:
                st.warning("Need at least 2 numeric columns for comparison.")
            
        # C. Anomaly Detection
        if decisions['run_anomaly']:
            st.markdown("### ⚠️ Anomaly Detection")
            df_an, an_metrics = detect_anomalies(df, schema['numeric_columns'])
            
            if an_metrics.get('anomaly_count', 0) > 0:
                count = an_metrics['anomaly_count']
                st.error(f"Detected {count} anomalies in the dataset.")
                
                # Show Anomalies with Context
                anomalies_view = df_an[df_an['is_anomaly'] == -1].copy()
                
                # If we have context, show it prominently
                if 'anomaly_context' in anomalies_view.columns:
                    st.write("Top Anomalies & Reasons:")
                    # Show relevant columns + context
                    cols_to_show = [schema['time_column']] + schema['numeric_columns'][:3] + ['anomaly_context']
                    # Handle missing cols key error
                    cols_to_show = [c for c in cols_to_show if c in anomalies_view.columns]
                    st.dataframe(anomalies_view[cols_to_show].head(10))
                    
                    analysis_summary['anomalies'].append(f"Found {count} anomalies. Max deviations seen: {anomalies_view['anomaly_context'].head(3).tolist()}")
                else:
                    st.dataframe(anomalies_view.head())
                    analysis_summary['anomalies'].append(f"Found {count} data points deviating significantly from the norm.")
            else:
                st.success("No significant anomalies detected.")
                
        # D. Clustering
        if decisions['run_clustering'] and len(schema['numeric_columns']) >= 2:
            st.markdown("### 🧩 Pattern Clustering")
            df_cl, result = perform_clustering(df, schema['numeric_columns'])
            
            if result and 'cluster_statistics' in result:
                n_clusters = result['n_clusters']
                cluster_stats = result['cluster_statistics']
                
                st.success(f"✅ Identified {n_clusters} distinct data patterns!")
                
                # Show key metrics
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Total Clusters", n_clusters)
                with col2:
                    st.metric("Silhouette Score", f"{result.get('silhouette_score', 0):.3f}")
                with col3:
                    largest_cluster = max(cluster_stats, key=lambda x: x['size'])
                    st.metric("Largest Cluster", largest_cluster['size_pct'])
                
                # Visualizations
                st.markdown("#### 📊 Cluster Visualizations")
                
                viz_col1, viz_col2 = st.columns(2)
                
                with viz_col1:
                    # Distribution chart
                    st.markdown("**Cluster Distribution**")
                    fig_dist = plot_cluster_distribution(cluster_stats, title="How Data is Grouped")
                    if fig_dist:
                        st.pyplot(fig_dist)
                
                with viz_col2:
                    # Elbow curve
                    st.markdown("**Optimization Curve**")
                    if 'optimization_metrics' in result and result['optimization_metrics']:
                        metrics = result['optimization_metrics']
                        fig_elbow = plot_elbow_curve(
                            metrics.get('cluster_range', []),
                            metrics.get('inertias', []),
                            optimal_k=n_clusters
                        )
                        if fig_elbow:
                            st.pyplot(fig_elbow)
                    else:
                        st.info("Optimization data not available")
                
                # Pie chart showing cluster distribution as percentages
                st.markdown("#### 📊 Cluster Distribution (%)")
                fig_pie = plot_cluster_pie(cluster_stats, title="Data Distribution by Cluster")
                if fig_pie:
                    st.pyplot(fig_pie)
                
                # Cluster details table
                st.markdown("#### 📋 Cluster Profiles")
                
                # Prepare cluster summary
                cluster_summary = []
                for stat in cluster_stats:
                    summary_row = {
                        "Cluster": f"Cluster {stat['cluster']}",
                        "Size": f"{stat['size']:,} ({stat['size_pct']})",
                        "Profile": ", ".join([f"{k}={v:.2f}" for k, v in list(stat['centroid'].items())[:3]])
                    }
                    cluster_summary.append(summary_row)
                
                st.table(pd.DataFrame(cluster_summary))
                
                # AI Naming (optional)
                if st.checkbox("🤖 Use AI to Name Clusters?", value=False, key="cluster_naming"):
                    with st.spinner("🎯 AI analyzing cluster patterns..."):
                        try:
                            client = get_client()
                            if client.verify_connection():
                                cluster_names = client.name_clusters(cluster_stats)
                                
                                st.success("✅ AI-Generated Cluster Names:")
                                name_col1, name_col2 = st.columns(2)
                                
                                for idx, (cid, name) in enumerate(cluster_names.items()):
                                    with (name_col1 if idx % 2 == 0 else name_col2):
                                        st.info(f"**Cluster {cid}**: {name}")
                                
                                # Create segment summary
                                segment_summary = []
                                for i, (cid, name) in enumerate(cluster_names.items()):
                                    pct = cluster_stats[i]['size_pct']
                                    segment_summary.append(f"{name} ({pct})")
                                analysis_summary['clusters'].append(f"Data segments: {', '.join(segment_summary)}")
                                st.session_state['cluster_names'] = cluster_names
                            else:
                                st.warning("⚠️ Ollama not available. Skipping AI naming.\n\nTo use AI features:\n1. Install Ollama from ollama.ai\n2. Run: `ollama pull llama2`\n3. Restart this app")
                        except Exception as e:
                            st.warning(f"Could not generate AI names: {str(e)}")
                else:
                    analysis_summary['clusters'].append(f"Data segmented into {n_clusters} clusters with sizes: {[s['size'] for s in cluster_stats]}")
                
                # Download clustered data
                csv_clustered = df_cl.to_csv(index=False).encode('utf-8')
                st.download_button(
                    "📥 Download Clustered Data",
                    csv_clustered,
                    "clustered_data.csv",
                    "text/csv",
                    key="download_clusters"
                )
            else:
                st.info("Clustering analysis not available for this dataset.")

        # --- 5. LLM Insights & Export ---
        
        st.markdown("---")
        st.subheader("🤖 Local AI Insights & Export")
        
        # Create tabs for different export options
        ai_tab, export_tab = st.tabs(["🧠 AI Analysis", "📥 Export"])
        
        with ai_tab:
            col1, col2 = st.columns([3, 1])
            
            with col1:
                st.markdown("### Generate Comprehensive AI Report")
                st.markdown("""
                Let AI analyze all your data insights and provide:
                - **Executive Summary**: Key takeaways from your data
                - **Key Findings**: What matters most for your business
                - **Risks & Opportunities**: What to watch out for
                - **Recommended Actions**: Specific next steps to take
                """)
            
            with col2:
                btn_generate = st.button(
                    "🚀 Generate Report",
                    use_container_width=True,
                    key="generate_insights"
                )
            
            if btn_generate or st.session_state.get('show_insights', False):
                with st.spinner("🔄 AI analyzing your data... (this may take 30-60 seconds)"):
                    try:
                        client = get_client()
                        
                        if client.verify_connection():
                            st.session_state['show_insights'] = True
                            
                            # Show loading stages
                            progress_placeholder = st.empty()
                            
                            with progress_placeholder.container():
                                st.info("📊 Analyzing trends and patterns...")
                            
                            # Generate AI insights
                            insight = client.analyze_data_summary(analysis_summary)
                            
                            progress_placeholder.empty()
                            
                            # Display with nice formatting
                            st.markdown("---")
                            st.markdown("## 📊 AI Analysis Report")
                            st.markdown(insight)
                            
                            # Save to session
                            st.session_state['last_insight'] = insight
                            
                            # Show success with timestamp
                            success_col1, success_col2 = st.columns([3, 1])
                            with success_col1:
                                st.success("✅ Report generated successfully!")
                            with success_col2:
                                st.caption(f"Generated: {pd.Timestamp.now().strftime('%H:%M:%S')}")
                            
                            st.markdown("---")
                            
                            # Quick actions
                            insight_col1, insight_col2, insight_col3 = st.columns(3)
                            
                            with insight_col1:
                                st.download_button(
                                    "📄 Download Report (TXT)",
                                    st.session_state['last_insight'],
                                    "ai_analysis_report.txt",
                                    "text/plain",
                                    key="download_insight"
                                )
                            
                            with insight_col2:
                                if st.button("🔄 Regenerate", key="regenerate_insight", use_container_width=True):
                                    st.rerun()
                            
                            with insight_col3:
                                st.info("💡 Tip: Download and share this report")
                        else:
                            st.error("""
                            ❌ **Ollama Not Available**
                            
                            To use AI features:
                            1. Download Ollama from https://ollama.ai
                            2. Install it on your system
                            3. Run: `ollama pull llama2` (or another model)
                            4. Start Ollama service
                            5. Restart this app
                            
                            Without Ollama: You can still see all analysis charts and download data!
                            """)
                    except Exception as e:
                        st.error(f"Error generating report: {str(e)}")
                        st.info("Try again or check your Ollama installation")
        
        with export_tab:
            st.markdown("### 📥 Download Your Analysis")
            
            export_col1, export_col2 = st.columns(2)
            
            with export_col1:
                st.markdown("#### Original Data")
                csv = df.to_csv(index=False).encode('utf-8')
                st.download_button(
                    "📊 Download Data (CSV)",
                    csv,
                    "data_analysis.csv",
                    "text/csv",
                    key="download_data"
                )
            
            with export_col2:
                st.markdown("#### Analysis Summary")
                summary_text = f"""
ANALYSIS SUMMARY
{'='*50}

Generated: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}

TRENDS & GROWTH:
{chr(10).join(['- ' + t for t in analysis_summary.get('trends', ['None'])])}

ANOMALIES:
{chr(10).join(['- ' + a for a in analysis_summary.get('anomalies', ['None'])])}

CLUSTERS & PATTERNS:
{chr(10).join(['- ' + c for c in analysis_summary.get('clusters', ['None'])])}

FORECASTS:
{chr(10).join(['- ' + f for f in analysis_summary.get('forecasts', ['None'])])}
"""
                
                st.download_button(
                    "📋 Download Summary (TXT)",
                    summary_text,
                    "analysis_summary.txt",
                    "text/plain",
                    key="download_summary"
                )
            
            if 'last_insight' in st.session_state:
                st.markdown("#### AI Report")
                st.download_button(
                    "🤖 Download AI Report (TXT)",
                    st.session_state['last_insight'],
                    "ai_insights_report.txt",
                    "text/plain",
                    key="download_ai_report"
                )
            
            # Display file info
            st.markdown("---")
            st.markdown("#### 📊 Dataset Information")
            info_col1, info_col2, info_col3, info_col4 = st.columns(4)
            
            with info_col1:
                st.metric("Total Records", f"{len(df):,}")
            with info_col2:
                st.metric("Columns", len(df.columns))
            with info_col3:
                st.metric("Date Range", f"{df[schema['time_column']].min().date()} to {df[schema['time_column']].max().date()}")
            with info_col4:
                st.metric("File Size", f"{df.memory_usage(deep=True).sum() / 1024**2:.1f} MB")

    except Exception as e:
        st.error(f"❌ Error during processing: {str(e)}")
        st.info("Please check your data and try again.")

else:
    st.info("👋 Awaiting file upload...")