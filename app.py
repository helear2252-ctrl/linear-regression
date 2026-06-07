import streamlit as st

# Must be called as the very first Streamlit command
st.set_page_config(
    page_title="CRISP-DM Linear Regression & Outlier Detector",
    layout="wide",
    initial_sidebar_state="expanded"
)

import json
import numpy as np
import pandas as pd
import gc
import tornado.web
import plotly.graph_objects as go
from utils import generate_data, run_regression_analysis

# ---------------------------------------------------------
# 1. Tornado API Handler and Integration
# ---------------------------------------------------------
class ApiHandler(tornado.web.RequestHandler):
    def set_default_headers(self):
        # Allow cross-origin requests from frontend (GitHub Pages or localhost)
        self.set_header("Access-Control-Allow-Origin", "*")
        self.set_header("Access-Control-Allow-Headers", "x-requested-with, content-type")
        self.set_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")

    def options(self):
        self.set_status(204)
        self.finish()

    def get(self):
        try:
            # Parse query parameters with default fallbacks
            samples_cnt = int(self.get_argument("samples", 100))
            slope_val = float(self.get_argument("slope", 2.0))
            intercept_val = float(self.get_argument("intercept", 5.0))
            noise_val = float(self.get_argument("noise", 1.5))
            outliers_cnt = int(self.get_argument("outliers", 10))
            
            # Generate and analyze
            x, y, is_outlier = generate_data(samples_cnt, slope_val, intercept_val, noise_val, outliers_cnt)
            _, samples_list, top_outliers_list, chart_data, metrics = run_regression_analysis(
                x, y, is_outlier, outliers_cnt
            )
            
            # Construct standard JSON response payload
            response = {
                "samples": samples_list,
                "top_outliers": top_outliers_list,
                "slope": slope_val,
                "intercept": intercept_val,
                "noise": noise_val,
                "outliers": outliers_cnt,
                "chart_data": chart_data,
                "metrics": metrics
            }
            
            self.set_header("Content-Type", "application/json")
            self.write(json.dumps(response))
        except Exception as e:
            self.set_status(400)
            self.write(json.dumps({"error": str(e)}))

@st.cache_resource
def register_tornado_api():
    """
    Locates the active Tornado web Application instance and registers the /api/analyze route.
    """
    try:
        tornado_app = None
        for obj in gc.get_referrers(tornado.web.Application):
            if isinstance(obj, tornado.web.Application):
                tornado_app = obj
                break
        
        if tornado_app:
            # Check if API endpoint is already registered
            route_exists = False
            for rule in tornado_app.wildcard_router.rules:
                if hasattr(rule.target, '__name__') and rule.target.__name__ == 'ApiHandler':
                    route_exists = True
                    break
                if hasattr(rule.matcher, '_path') and rule.matcher._path == '/api/analyze':
                    route_exists = True
                    break
            
            if not route_exists:
                from tornado.routing import Rule, PathMatches
                # Insert at index 0 to intercept before Streamlit's catch-all rules
                tornado_app.wildcard_router.rules.insert(0, Rule(PathMatches(r"/api/analyze"), ApiHandler))
                return "Tornado API endpoint successfully registered on /api/analyze!"
            return "Tornado API endpoint already registered."
        return "Tornado Web Server application could not be found."
    except Exception as e:
        return f"Failed to register API handler: {str(e)}"

# Register the API endpoint instantly on load
api_status = register_tornado_api()

# ---------------------------------------------------------
# 2. Native Streamlit UI Configuration
# ---------------------------------------------------------

# Apply customized stylesheet adjustments (Premium Clean Styling)
st.markdown("""
<style>
    .reportview-container {
        background-color: #ffffff;
        color: #111111;
    }
    .metric-card {
        background-color: #f8f9fa;
        border: 1px solid #e9ecef;
        padding: 15px;
        border-radius: 8px;
        text-align: center;
        margin-bottom: 10px;
    }
    .metric-value {
        font-size: 24px;
        font-weight: 700;
        color: #111111;
    }
    .metric-label {
        font-size: 12px;
        color: #555555;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
</style>
""", unsafe_allow_html=True)

# Title & Hero
st.markdown("# CRISP-DM Linear Regression & Outlier Detector")
st.markdown("##### *Estimate linear relationships, validate estimators, and isolate top outliers interactively.*")
st.markdown("---")

# Sidebar Configuration
st.sidebar.markdown("### ⚙️ Model Parameters")

# Source Selection: Synthetic Data Generation vs. CSV Upload
data_source = st.sidebar.radio("Data Source", ["Generate Mock Data", "Upload CSV File"])

uploaded_df = None
if data_source == "Generate Mock Data":
    samples_param = st.sidebar.slider("Number of Samples", min_value=10, max_value=500, value=100, step=10)
    slope_param = st.sidebar.slider("True Slope", min_value=-10.0, max_value=10.0, value=2.0, step=0.1)
    intercept_param = st.sidebar.slider("True Intercept", min_value=-20.0, max_value=20.0, value=5.0, step=0.5)
    noise_param = st.sidebar.slider("Noise Level", min_value=0.0, max_value=10.0, value=1.5, step=0.1)
    outliers_param = st.sidebar.slider("Outlier Count", min_value=0, max_value=max(0, samples_param // 2), value=10, step=1)
    
    # Generate Synthetic Data
    x, y, is_outlier = generate_data(samples_param, slope_param, intercept_param, noise_param, outliers_param)
    outlier_count_for_analysis = outliers_param
else:
    # CSV Upload Layout
    csv_file = st.sidebar.file_uploader("Upload CSV File", type=["csv"])
    outliers_param = st.sidebar.slider("Outliers to Identify", min_value=0, max_value=100, value=10, step=1)
    
    if csv_file is not None:
        try:
            uploaded_df = pd.read_csv(csv_file)
            numeric_cols = uploaded_df.select_dtypes(include=[np.number]).columns.tolist()
            if len(numeric_cols) < 2:
                st.sidebar.error("CSV must contain at least 2 numeric columns.")
                x, y, is_outlier = generate_data(100, 2.0, 5.0, 1.5, 10)
                outlier_count_for_analysis = 10
            else:
                x_col = st.sidebar.selectbox("Select X column", numeric_cols, index=0)
                y_col = st.sidebar.selectbox("Select Y column", numeric_cols, index=min(1, len(numeric_cols)-1))
                
                # Drop rows with NaN in target columns
                clean_df = uploaded_df[[x_col, y_col]].dropna()
                x = clean_df[x_col].values
                y = clean_df[y_col].values
                is_outlier = None  # Will be dynamically computed in analysis
                outlier_count_for_analysis = min(outliers_param, len(x) // 2)
        except Exception as e:
            st.sidebar.error(f"Error parsing file: {str(e)}")
            x, y, is_outlier = generate_data(100, 2.0, 5.0, 1.5, 10)
            outlier_count_for_analysis = 10
    else:
        st.sidebar.info("Upload a CSV file to begin analysis. Showing synthetic fallback data.")
        x, y, is_outlier = generate_data(100, 2.0, 5.0, 1.5, 10)
        outlier_count_for_analysis = 10

# Run Analysis
df_analysis, samples_list, top_outliers, chart_data, metrics = run_regression_analysis(
    x, y, is_outlier, outlier_count_for_analysis
)

# ---------------------------------------------------------
# 3. Main Dashboard Layout (Right Side equivalent)
# ---------------------------------------------------------
st.subheader("📊 Interactive Analysis Dashboard")

# Create Metrics Cards Row
col1, col2, col3, col4, col5 = st.columns(5)
with col1:
    st.markdown(f'<div class="metric-card"><div class="metric-value">{len(x)}</div><div class="metric-label">Total Samples</div></div>', unsafe_allow_html=True)
with col2:
    actual_outlier_count = sum(df_analysis["Is_Outlier"])
    st.markdown(f'<div class="metric-card"><div class="metric-value">{actual_outlier_count}</div><div class="metric-label">Outliers Flagged</div></div>', unsafe_allow_html=True)
with col3:
    st.markdown(f'<div class="metric-card"><div class="metric-value">{metrics["ols"]["r2"]:.3f}</div><div class="metric-label">OLS R² Score</div></div>', unsafe_allow_html=True)
with col4:
    st.markdown(f'<div class="metric-card"><div class="metric-value">{metrics["robust"]["r2"]:.3f}</div><div class="metric-label">Robust R² Score</div></div>', unsafe_allow_html=True)
with col5:
    st.markdown(f'<div class="metric-card"><div class="metric-value">{api_status[:12]}...</div><div class="metric-label">API Status</div></div>', unsafe_allow_html=True)

# Secondary metrics detail
col_m1, col_m2 = st.columns(2)
with col_m1:
    st.write(f"**OLS Model**: Slope = `{metrics['ols']['slope']:.4f}` | Intercept = `{metrics['ols']['intercept']:.4f}` | MSE = `{metrics['ols']['mse']:.3f}` | MAE = `{metrics['ols']['mae']:.3f}`")
with col_m2:
    st.write(f"**Robust Model**: Slope = `{metrics['robust']['slope']:.4f}` | Intercept = `{metrics['robust']['intercept']:.4f}` | MSE = `{metrics['robust']['mse']:.3f}` | MAE = `{metrics['robust']['mae']:.3f}`")

# 4. Create Plotly Interactive Scatter & Lines Chart
fig = go.Figure()

# Plot Normal Data points
normal_mask = ~df_analysis["Is_Outlier"]
fig.add_trace(go.Scatter(
    x=df_analysis.loc[normal_mask, "X"],
    y=df_analysis.loc[normal_mask, "Y"],
    mode='markers',
    name='Normal Points',
    marker=dict(color='#212529', size=7, opacity=0.7)
))

# Plot Outlier Data points
outlier_mask = df_analysis["Is_Outlier"]
if outlier_mask.any():
    fig.add_trace(go.Scatter(
        x=df_analysis.loc[outlier_mask, "X"],
        y=df_analysis.loc[outlier_mask, "Y"],
        mode='markers',
        name='Outliers',
        marker=dict(color='#e63946', size=9, symbol='x', line=dict(width=1))
    ))

# Plot OLS Regression Line
fig.add_trace(go.Scatter(
    x=chart_data["x_line"],
    y=chart_data["y_line_ols"],
    mode='lines',
    name='OLS Regression',
    line=dict(color='#111111', width=2.5)
))

# Plot Robust Regression Line
fig.add_trace(go.Scatter(
    x=chart_data["x_line"],
    y=chart_data["y_line_robust"],
    mode='lines',
    name='Robust Regression',
    line=dict(color='#e63946', width=2.5, dash='dash')
))

# Style the figure to look premium and clean
fig.update_layout(
    plot_bgcolor='#ffffff',
    paper_bgcolor='#ffffff',
    hovermode='closest',
    margin=dict(l=40, r=40, t=10, b=40),
    legend=dict(
        orientation="h",
        yanchor="bottom",
        y=1.02,
        xanchor="right",
        x=1
    ),
    xaxis=dict(
        title="X Variable",
        gridcolor='#e9ecef',
        linecolor='#212529',
        mirror=True
    ),
    yaxis=dict(
        title="Y Variable",
        gridcolor='#e9ecef',
        linecolor='#212529',
        mirror=True
    )
)

st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------
# 5. Outliers and Raw Data Layout
# ---------------------------------------------------------
c_outliers, c_raw = st.columns([1, 1])

with c_outliers:
    st.subheader("🔍 Top 10 Outlier Observations")
    top_outliers_df = pd.DataFrame(top_outliers)
    if not top_outliers_df.empty:
        # Re-format headers for clean showcase
        top_outliers_df.columns = ["Rank", "X", "Y", "Predicted (OLS)", "Residual"]
        st.dataframe(top_outliers_df.set_index("Rank"), use_container_width=True)
    else:
        st.info("No outliers identified.")

with c_raw:
    st.subheader("🗄️ Raw Data & CSV Export")
    st.dataframe(df_analysis[["X", "Y", "OLS_Predicted", "Robust_Predicted", "OLS_Residual", "Is_Outlier"]], height=240, use_container_width=True)
    
    # Download as CSV button
    csv_data = df_analysis.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Download Dataset (CSV)",
        data=csv_data,
        file_name="regression_analysis_dataset.csv",
        mime="text/csv"
    )

st.markdown("---")

# ---------------------------------------------------------
# 6. CRISP-DM Walkthrough Block
# ---------------------------------------------------------
st.subheader("📖 CRISP-DM Process Walkthrough")

crisp_cols = st.columns(6)

phases = [
    {
        "title": "1. Business Understanding",
        "content": "Define project objectives. Determine how estimating relationships and flagging outliers supports decision making (e.g., fraud detection, pricing estimation)."
    },
    {
        "title": "2. Data Understanding",
        "content": "Collect and explore the input dataset. Check the distribution, look for leverage points, and understand potential noise levels and source anomalies."
    },
    {
        "title": "3. Data Preparation",
        "content": "Clean the dataset, handle missing variables, perform feature scaling if required, and label anomalies to feed regression pipelines appropriately."
    },
    {
        "title": "4. Modeling",
        "content": "Apply OLS Regression (sensitive to outliers) and Robust Regression (e.g., Huber loss, RANSAC) which limits influence of leverage points."
    },
    {
        "title": "5. Evaluation",
        "content": "Compare estimators using R² Score, Mean Squared Error (MSE), and Mean Absolute Error (MAE) under clean and contaminated noise settings."
    },
    {
        "title": "6. Deployment",
        "content": "Deliver results via interactive frontend dashboard connected to Streamlit Cloud API endpoint, facilitating interactive data exploration."
    }
]

for idx, col in enumerate(crisp_cols):
    with col:
        st.markdown(f"""
        <div style="background-color: #f8f9fa; border: 1px solid #e9ecef; border-left: 4px solid #e63946; padding: 12px; border-radius: 4px; height: 260px; overflow: auto;">
            <strong style="color: #111111; font-size: 14px;">{phases[idx]['title']}</strong>
            <p style="font-size: 12px; color: #555555; margin-top: 8px; line-height: 1.4;">
                {phases[idx]['content']}
            </p>
        </div>
        """, unsafe_allow_html=True)
