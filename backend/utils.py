import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, HuberRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

def generate_data(num_samples, slope, intercept, noise, outlier_count):
    """
    Generates synthetic linear data with controlled noise and injected outliers.
    """
    # Fix seed for reproducible simulations
    np.random.seed(42)
    
    # Calculate normal samples count
    num_normal = max(1, num_samples - outlier_count)
    
    # Generate X coordinates uniformly
    x_normal = np.random.uniform(1.0, 9.0, num_normal)
    # Generate normal noise
    noise_normal = np.random.normal(0, noise, num_normal) if noise > 0 else np.zeros(num_normal)
    # Calculate Y coordinates
    y_normal = slope * x_normal + intercept + noise_normal
    
    # Generate outliers
    if outlier_count > 0:
        x_outliers = np.random.uniform(1.0, 9.0, outlier_count)
        # Outliers have a large offset (5x noise or a constant minimum of 10)
        offset = max(noise * 5.0, 10.0)
        # Randomly choose positive or negative direction
        direction = np.random.choice([-1, 1], size=outlier_count)
        y_outliers = slope * x_outliers + intercept + direction * offset
        
        # Combine normal and outlier points
        x = np.concatenate([x_normal, x_outliers])
        y = np.concatenate([y_normal, y_outliers])
        is_outlier = np.array([False] * num_normal + [True] * outlier_count)
    else:
        x = x_normal
        y = y_normal
        is_outlier = np.array([False] * num_normal)
        
    return x, y, is_outlier

def run_regression_analysis(x, y, is_outlier=None, outlier_count=0):
    """
    Runs OLS and Robust (Huber) regression and calculates metrics.
    """
    X_fit = x.reshape(-1, 1)
    
    # 1. OLS Linear Regression
    ols = LinearRegression()
    ols.fit(X_fit, y)
    y_pred_ols = ols.predict(X_fit)
    ols_slope = float(ols.coef_[0])
    ols_intercept = float(ols.intercept_)
    
    # 2. Robust Regression (Huber Regressor)
    robust = HuberRegressor(max_iter=1000)
    try:
        robust.fit(X_fit, y)
        y_pred_robust = robust.predict(X_fit)
        robust_slope = float(robust.coef_[0])
        robust_intercept = float(robust.intercept_)
    except Exception:
        # Fallback to OLS if fitting fails
        y_pred_robust = y_pred_ols.copy()
        robust_slope = ols_slope
        robust_intercept = ols_intercept
        
    # Calculate residuals
    residuals_ols = y - y_pred_ols
    residuals_robust = y - y_pred_robust
    abs_residuals_ols = np.abs(residuals_ols)
    
    # If is_outlier is not provided (e.g., uploaded data),
    # identify outliers based on the largest absolute OLS residuals
    if is_outlier is None:
        if outlier_count > 0:
            # Sort residuals and flag the top N largest
            threshold_idx = np.argsort(abs_residuals_ols)[-outlier_count:]
            is_outlier = np.zeros(len(x), dtype=bool)
            is_outlier[threshold_idx] = True
        else:
            is_outlier = np.zeros(len(x), dtype=bool)
            
    # Compile results dataframe
    df = pd.DataFrame({
        "X": x,
        "Y": y,
        "OLS_Predicted": y_pred_ols,
        "Robust_Predicted": y_pred_robust,
        "OLS_Residual": residuals_ols,
        "Robust_Residual": residuals_robust,
        "Is_Outlier": is_outlier
    })
    
    # Top 10 outlier observations by OLS absolute residual
    df_sorted = df.copy()
    df_sorted["Abs_Residual"] = abs_residuals_ols
    top_outliers_df = df_sorted.sort_values(by="Abs_Residual", ascending=False).head(10)
    
    top_outliers = []
    for rank, (idx, row) in enumerate(top_outliers_df.iterrows(), 1):
        top_outliers.append({
            "rank": rank,
            "x": float(row["X"]),
            "y": float(row["Y"]),
            "predicted": float(row["OLS_Predicted"]),
            "residual": float(row["OLS_Residual"])
        })
        
    # Calculate evaluation metrics
    metrics = {
        "ols": {
            "slope": ols_slope,
            "intercept": ols_intercept,
            "r2": float(r2_score(y, y_pred_ols)),
            "mse": float(mean_squared_error(y, y_pred_ols)),
            "mae": float(mean_absolute_error(y, y_pred_ols))
        },
        "robust": {
            "slope": robust_slope,
            "intercept": robust_intercept,
            "r2": float(r2_score(y, y_pred_robust)),
            "mse": float(mean_squared_error(y, y_pred_robust)),
            "mae": float(mean_absolute_error(y, y_pred_robust))
        }
    }
    
    # Generate continuous points for plotting regression lines
    x_min, x_max = float(x.min()) if len(x) > 0 else 0.0, float(x.max()) if len(x) > 0 else 10.0
    # Add a small padding to line limits
    span = x_max - x_min if x_max > x_min else 1.0
    x_line = np.linspace(x_min - 0.1 * span, x_max + 0.1 * span, 100)
    y_line_ols = ols_slope * x_line + ols_intercept
    y_line_robust = robust_slope * x_line + robust_intercept
    
    chart_data = {
        "x_line": x_line.tolist(),
        "y_line_ols": y_line_ols.tolist(),
        "y_line_robust": y_line_robust.tolist()
    }
    
    # Compile full list of samples
    samples = []
    for idx, row in df.iterrows():
        samples.append({
            "x": float(row["X"]),
            "y": float(row["Y"]),
            "predicted_ols": float(row["OLS_Predicted"]),
            "predicted_robust": float(row["Robust_Predicted"]),
            "residual_ols": float(row["OLS_Residual"]),
            "residual_robust": float(row["Robust_Residual"]),
            "is_outlier": bool(row["Is_Outlier"])
        })
        
    return df, samples, top_outliers, chart_data, metrics
