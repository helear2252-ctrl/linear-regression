# CRISP-DM Linear Regression & Outlier Detector

An interactive, premium data analytics dashboard showcasing linear relationships estimation, estimator validation (OLS vs. Robust Huber Regression), and statistical outlier isolation. 

Built using a **frontend-backend separation architecture** suitable for portfolio demonstrations.

---

## 🌐 Architecture & Deployment

The application splits computational workloads and visualization rendering between two components:

```
┌─────────────────────────────────┐
│     Frontend UI (Static)        │
│   (HTML5 / CSS3 / Plotly.js)    │
│    Deployed on: GitHub Pages    │
└────────────────┬────────────────┘
                 │
                 │ HTTP REST API (GET /api/analyze)
                 ▼
┌─────────────────────────────────┐
│     Backend Engine (Python)     │
│   (Streamlit / Scikit-Learn)    │
│   Deployed on: Streamlit Cloud  │
└─────────────────────────────────┘
```

- **Frontend (`/frontend`)**: A lightweight, responsive dashboard page designed with vanilla HTML5, CSS3, and JavaScript, leveraging **Plotly.js** for browser-side charting. Deployed on **GitHub Pages**.
- **Backend (`/backend`)**: A Python engine serving a native Streamlit dashboard (ideal for direct testing and raw data uploads) and a background Tornado JSON API endpoint (`/api/analyze`) for frontend communication. Deployed on **Streamlit Cloud**.

---

## 🛠️ Technology Stack

### Frontend:
- **HTML5 & Vanilla CSS3**: Structured layouts, customized slider controllers, and grid tables following a modern, professional, minimalist aesthetic (white background, dark grey containers, red highlight colors).
- **Vanilla JavaScript (ES6)**: State management, query parameter compilation, input debouncing (150ms to prevent rate limiting), client-side CSV parsing, and export triggering.
- **Plotly.js**: Renders interactive, high-performance scatter plots and regression curves in the client browser.

### Backend:
- **Python 3**: Mathematical engine core.
- **Streamlit**: Renders a standalone dashboard and manages the Tornado web server context.
- **Scikit-Learn**: Runs Ordinary Least Squares (`LinearRegression`) and robust fitting (`HuberRegressor`) algorithms.
- **Pandas & NumPy**: For matrix operations, mock generation, and CSV imports.
- **Plotly**: Generates responsive graphs in the native Streamlit UI.

---

## 📖 CRISP-DM Process Walkthrough

The development and logic structure follows the standard **CRISP-DM** (Cross-Industry Standard Process for Data Mining) phases:

1. **Business Understanding**: Define objectives. Understand how estimating relationships and isolating anomalies supports business decision integrity (e.g., fraud prevention, target forecasting, sensor analysis).
2. **Data Understanding**: Analyze visual scatterings, query distributions, examine scales, and identify noise boundaries to ensure linear model compatibility.
3. **Data Preparation**: Formulate mock datasets with controlled slopes, intercepts, random Gaussian noise, and injected outliers, or parse client-provided CSV datasets.
4. **Modeling**: Train standard **OLS Regression** alongside **Robust Regression (Huber Regressor)** which replaces quadratic loss penalties with linear penalties for residuals beyond a set threshold.
5. **Evaluation**: Validate performance parameters using $R^2$ (Coefficient of Determination), MSE (Mean Squared Error), and MAE (Mean Absolute Error) to measure Huber's performance over OLS when data contamination occurs.
6. **Deployment**: Publish the frontend onto GitHub Pages and host the backend calculations via Streamlit Cloud's public interface, exposing an API endpoint for direct dashboard integration.

---

## 🚀 Local Installation & Execution

### 1. Backend Service
1. Navigate to the `backend/` directory:
   ```bash
   cd backend
   ```
2. Install the necessary dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the Streamlit application:
   ```bash
   streamlit run app.py
   ```
   *The server will run on `http://localhost:8501`. The background API is exposed automatically at `http://localhost:8501/api/analyze`.*

### 2. Frontend Showcase
1. Open `frontend/index.html` directly in any web browser.
2. In the top-right header, select **API Settings**.
3. Ensure the Endpoint URL points to `http://localhost:8501` (for local development) or your hosted Streamlit Cloud URL (for production).
4. Save and interact!

---

## ☁️ Production Deployment

### 1. Hosting the Backend on Streamlit Cloud
1. Push this code repository to your GitHub profile.
2. Log into [Streamlit Community Cloud](https://share.streamlit.io/).
3. Click **New App**, choose your repository and branch, and set the file path to `backend/app.py`.
4. Click **Deploy**. Note down your deployed URL (e.g., `https://my-app.streamlit.app/`).

### 2. Hosting the Frontend on GitHub Pages
1. In your GitHub repository settings, navigate to the **Pages** tab.
2. Under "Build and deployment", set the source to deploy from the master/main branch and select the `/frontend` folder (or configure root redirect files).
3. Once published, visit the URL. Open the **API Settings** in the top-right header, insert your deployed Streamlit URL (e.g., `https://my-app.streamlit.app`), and click **Save & Reconnect**.

---

## 🌟 Future Extensions
- **Multi-variable Regressions**: Enhance parameter inputs and tables to handle multiple linear features.
- **RANSAC / Theil-Sen Estimators**: Add options to switch between robust models in the controls panel.
- **Custom Outlier Thresholds**: Let users adjust the Huber tuning parameter ($\epsilon$) and visual outlier isolation standard deviations dynamically.
