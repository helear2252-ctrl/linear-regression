// ==========================================================================
// Frontend JavaScript Controller
// ==========================================================================

document.addEventListener('DOMContentLoaded', () => {
    // ----------------------------------------------------------------------
    // UI Elements Selection
    // ----------------------------------------------------------------------
    // Sliders & Values
    const samplesSlider = document.getElementById('samples-slider');
    const samplesVal = document.getElementById('samples-val');
    const slopeSlider = document.getElementById('slope-slider');
    const slopeVal = document.getElementById('slope-val');
    const interceptSlider = document.getElementById('intercept-slider');
    const interceptVal = document.getElementById('intercept-val');
    const noiseSlider = document.getElementById('noise-slider');
    const noiseVal = document.getElementById('noise-val');
    const outliersSlider = document.getElementById('outliers-slider');
    const outliersVal = document.getElementById('outliers-val');
    const resetBtn = document.getElementById('reset-btn');

    // API Setup Panel
    const settingsToggleBtn = document.getElementById('settings-toggle-btn');
    const apiConfigDropdown = document.getElementById('api-config-dropdown');
    const apiUrlInput = document.getElementById('api-url-input');
    const saveApiUrlBtn = document.getElementById('save-api-url-btn');
    const connectionDot = document.getElementById('connection-dot');
    const connectionText = document.getElementById('connection-text');

    // Metrics
    const metricTotalSamples = document.getElementById('metric-total-samples');
    const metricOutliers = document.getElementById('metric-outliers');
    const metricOlsR2 = document.getElementById('metric-ols-r2');
    const metricRobustR2 = document.getElementById('metric-robust-r2');

    // Tables
    const outliersTableBody = document.getElementById('outliers-table-body');
    const rawDataTableBody = document.getElementById('raw-data-table-body');
    const downloadCsvBtn = document.getElementById('download-csv-btn');

    // ----------------------------------------------------------------------
    // State Management
    // ----------------------------------------------------------------------
    // Default API URL (first attempts localStorage, otherwise current host if local or standard port)
    const DEFAULT_API_URL = 'http://localhost:8501';
    let apiBaseUrl = localStorage.getItem('crisp_dm_api_url') || DEFAULT_API_URL;
    apiUrlInput.value = apiBaseUrl;

    // Cache current analysis response
    let currentData = null;
    let debounceTimer = null;

    // ----------------------------------------------------------------------
    // Event Listeners Setup
    // ----------------------------------------------------------------------
    // Toggle API Config Dropdown
    settingsToggleBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        apiConfigDropdown.classList.toggle('active');
    });

    document.addEventListener('click', (e) => {
        if (!apiConfigDropdown.contains(e.target) && e.target !== settingsToggleBtn) {
            apiConfigDropdown.classList.remove('active');
        }
    });

    // Save API Config URL
    saveApiUrlBtn.addEventListener('click', () => {
        let url = apiUrlInput.value.trim();
        // Remove trailing slash if present
        if (url.endsWith('/')) {
            url = url.slice(0, -1);
        }
        apiBaseUrl = url;
        localStorage.setItem('crisp_dm_api_url', url);
        apiConfigDropdown.classList.remove('active');
        fetchAnalysisData();
    });

    // Parameter updates (visual and API triggers)
    const handleSliderInput = (slider, valueEl) => {
        valueEl.textContent = slider.value;
        // Limit outliers count slider to not exceed half of samples count
        if (slider === samplesSlider) {
            const maxOutliers = Math.floor(parseInt(samplesSlider.value) / 2);
            outliersSlider.max = maxOutliers;
            if (parseInt(outliersSlider.value) > maxOutliers) {
                outliersSlider.value = maxOutliers;
                outliersVal.textContent = maxOutliers;
            }
        }
        debouncedFetch();
    };

    samplesSlider.addEventListener('input', () => handleSliderInput(samplesSlider, samplesVal));
    slopeSlider.addEventListener('input', () => handleSliderInput(slopeSlider, slopeVal));
    interceptSlider.addEventListener('input', () => handleSliderInput(interceptSlider, interceptVal));
    noiseSlider.addEventListener('input', () => handleSliderInput(noiseSlider, noiseVal));
    outliersSlider.addEventListener('input', () => handleSliderInput(outliersSlider, outliersVal));

    // Reset parameters button
    resetBtn.addEventListener('click', () => {
        samplesSlider.value = 100;
        samplesVal.textContent = '100';
        slopeSlider.value = 2.0;
        slopeVal.textContent = '2.0';
        interceptSlider.value = 5.0;
        interceptVal.textContent = '5.0';
        noiseSlider.value = 1.5;
        noiseVal.textContent = '1.5';
        outliersSlider.max = 50;
        outliersSlider.value = 10;
        outliersVal.textContent = '10';
        fetchAnalysisData();
    });

    // Export CSV dataset
    downloadCsvBtn.addEventListener('click', () => {
        if (!currentData || !currentData.samples) return;
        downloadCSVDataset(currentData.samples);
    });

    // ----------------------------------------------------------------------
    // API Query Logic with Debouncing
    // ----------------------------------------------------------------------
    function debouncedFetch() {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => {
            fetchAnalysisData();
        }, 150); // 150ms debounce window
    }

    async function fetchAnalysisData() {
        const samples = samplesSlider.value;
        const slope = slopeSlider.value;
        const intercept = interceptSlider.value;
        const noise = noiseSlider.value;
        const outliers = outliersSlider.value;

        // Construct API query
        const queryUrl = `${apiBaseUrl}/api/analyze?samples=${samples}&slope=${slope}&intercept=${intercept}&noise=${noise}&outliers=${outliers}`;
        
        // Update connection status visual to "loading"
        connectionDot.className = 'status-dot disconnected';
        connectionText.textContent = 'Querying engine...';

        try {
            const response = await fetch(queryUrl);
            if (!response.ok) {
                throw new Error(`HTTP Error: ${response.status}`);
            }
            
            const data = await response.json();
            currentData = data;
            
            // Connection visual success
            connectionDot.className = 'status-dot connected';
            connectionText.textContent = 'Connected to Backend';
            
            // Populate frontend panels
            updateMetrics(data);
            renderAnalysisChart(data);
            populateOutliersTable(data.top_outliers);
            populateRawDataTable(data.samples);
            
        } catch (error) {
            console.error('API Fetch failed:', error);
            connectionDot.className = 'status-dot disconnected';
            connectionText.textContent = 'Offline (Check API Settings)';
            
            // Render error states in the interface
            renderChartError(error.message);
            showTableError(outliersTableBody, 'Connection Failed.');
            showTableError(rawDataTableBody, 'Connection Failed.');
        }
    }

    // ----------------------------------------------------------------------
    // UI Panel Populate Functions
    // ----------------------------------------------------------------------
    function updateMetrics(data) {
        metricTotalSamples.textContent = data.samples.length;
        metricOutliers.textContent = data.outliers;
        metricOlsR2.textContent = data.metrics.ols.r2.toFixed(3);
        metricRobustR2.textContent = data.metrics.robust.r2.toFixed(3);
    }

    function populateOutliersTable(outliers) {
        outliersTableBody.innerHTML = '';
        if (!outliers || outliers.length === 0) {
            outliersTableBody.innerHTML = '<tr><td colspan="5" style="text-align: center;">No outliers identified in this dataset.</td></tr>';
            return;
        }

        outliers.forEach(row => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><strong>${row.rank}</strong></td>
                <td>${row.x.toFixed(3)}</td>
                <td>${row.y.toFixed(3)}</td>
                <td>${row.predicted.toFixed(3)}</td>
                <td style="color: var(--accent-red); font-weight: 500;">${row.residual.toFixed(3)}</td>
            `;
            outliersTableBody.appendChild(tr);
        });
    }

    function populateRawDataTable(samples) {
        rawDataTableBody.innerHTML = '';
        if (!samples || samples.length === 0) {
            rawDataTableBody.innerHTML = '<tr><td colspan="5" style="text-align: center;">Empty dataset.</td></tr>';
            return;
        }

        // Only display first 20 samples to avoid DOM clutter
        const displaySamples = samples.slice(0, 20);
        displaySamples.forEach(row => {
            const tr = document.createElement('tr');
            const statusBadge = row.is_outlier 
                ? '<span class="outlier-badge">Outlier</span>' 
                : '<span class="normal-badge">Normal</span>';
                
            tr.innerHTML = `
                <td>${row.x.toFixed(3)}</td>
                <td>${row.y.toFixed(3)}</td>
                <td>${row.predicted_ols.toFixed(3)}</td>
                <td>${row.predicted_robust.toFixed(3)}</td>
                <td>${statusBadge}</td>
            `;
            rawDataTableBody.appendChild(tr);
        });

        if (samples.length > 20) {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td colspan="5" style="text-align: center; font-style: italic; color: var(--text-secondary); font-size: 0.8rem;">
                    ... showing top 20 of ${samples.length} records. Export CSV to see full dataset.
                </td>
            `;
            rawDataTableBody.appendChild(tr);
        }
    }

    function showTableError(tableBody, msg) {
        tableBody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--accent-red); font-weight: 500;">${msg}</td></tr>`;
    }

    // ----------------------------------------------------------------------
    // Plotly Chart Render Functions
    // ----------------------------------------------------------------------
    function renderAnalysisChart(data) {
        const samples = data.samples;
        
        // Filter normal vs outlier points
        const normalPoints = samples.filter(s => !s.is_outlier);
        const outlierPoints = samples.filter(s => s.is_outlier);

        // Trace 1: Normal scatter points
        const traceNormal = {
            x: normalPoints.map(s => s.x),
            y: normalPoints.map(s => s.y),
            mode: 'markers',
            name: 'Normal Points',
            type: 'scatter',
            marker: {
                color: '#212529',
                size: 7,
                opacity: 0.7
            }
        };

        // Trace 2: Outliers scatter points
        const traceOutliers = {
            x: outlierPoints.map(s => s.x),
            y: outlierPoints.map(s => s.y),
            mode: 'markers',
            name: 'Outliers',
            type: 'scatter',
            marker: {
                color: '#e63946',
                size: 9,
                symbol: 'x',
                line: { width: 1 }
            }
        };

        // Trace 3: OLS Line
        const traceOls = {
            x: data.chart_data.x_line,
            y: data.chart_data.y_line_ols,
            mode: 'lines',
            name: 'OLS Regression',
            type: 'scatter',
            line: {
                color: '#111111',
                width: 2.5
            }
        };

        // Trace 4: Robust Line
        const traceRobust = {
            x: data.chart_data.x_line,
            y: data.chart_data.y_line_robust,
            mode: 'lines',
            name: 'Robust Regression',
            type: 'scatter',
            line: {
                color: '#e63946',
                width: 2.5,
                dash: 'dash'
            }
        };

        const chartLayout = {
            font: {
                family: "'Inter', sans-serif"
            },
            plot_bgcolor: '#ffffff',
            paper_bgcolor: '#ffffff',
            hovermode: 'closest',
            margin: { l: 45, r: 25, t: 15, b: 45 },
            legend: {
                orientation: 'h',
                yanchor: 'bottom',
                y: 1.02,
                xanchor: 'right',
                x: 1
            },
            xaxis: {
                title: 'X Variable',
                gridcolor: '#e9ecef',
                linecolor: '#212529',
                mirror: true
            },
            yaxis: {
                title: 'Y Variable',
                gridcolor: '#e9ecef',
                linecolor: '#212529',
                mirror: true
            }
        };

        const config = {
            responsive: true,
            displayModeBar: false
        };

        Plotly.newPlot('chart-container', [traceNormal, traceOutliers, traceOls, traceRobust], chartLayout, config);
    }

    function renderChartError(errMsg) {
        const chartContainer = document.getElementById('chart-container');
        chartContainer.innerHTML = `
            <div class="loader-container" style="color: var(--accent-red);">
                <i class="fa-solid fa-triangle-exclamation" style="font-size: 2.5rem; margin-bottom: 1rem;"></i>
                <h4>Unable to connect to Streamlit service</h4>
                <p style="font-size: 0.85rem; max-width: 500px; text-align: center; margin-top: 0.5rem;">
                    Please ensure that the Streamlit backend application is deployed and running, and configure the matching API Endpoint URL in the settings panel above.
                </p>
                <p style="font-family: monospace; font-size: 0.8rem; margin-top: 1rem; background-color: var(--bg-secondary); padding: 0.5rem; border-radius: 4px; border: 1px solid var(--border-color);">
                    Details: ${errMsg}
                </p>
            </div>
        `;
    }

    // ----------------------------------------------------------------------
    // Export CSV Helper
    // ----------------------------------------------------------------------
    function downloadCSVDataset(samples) {
        // Construct header columns
        let csvContent = 'data:text/csv;charset=utf-8,';
        csvContent += 'X,Y,OLS_Predicted,Robust_Predicted,OLS_Residual,Robust_Residual,Is_Outlier\n';

        // Add records
        samples.forEach(row => {
            const line = [
                row.x,
                row.y,
                row.predicted_ols,
                row.predicted_robust,
                row.residual_ols,
                row.residual_robust,
                row.is_outlier ? 'TRUE' : 'FALSE'
            ].join(',');
            csvContent += line + '\n';
        });

        // Trigger file download in user client
        const encodedUri = encodeURI(csvContent);
        const link = document.createElement('a');
        link.setAttribute('href', encodedUri);
        link.setAttribute('download', 'regression_outlier_dataset.csv');
        document.body.appendChild(link); // Required for FF
        link.click();
        document.body.removeChild(link);
    }

    // Initialize Page Trigger on Load
    fetchAnalysisData();
});
