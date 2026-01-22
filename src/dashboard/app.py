"""
Simple Flask Dashboard for PAIMANA Intelligence Platform
Provides web interface for viewing project analytics and data
"""

from flask import Flask, render_template, jsonify, request, send_file
import pandas as pd
import json
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))

from src.scrapers.paimana_scraper import PAIMANAScraper
from src.analytics.delay_detector import DelayAnalyzer
from src.audit.quality_checker import DataQualityAuditor

app = Flask(__name__)

# Global data cache
data_cache = {
    'projects': None,
    'analytics': None,
    'quality_report': None
}


def load_or_generate_data():
    """Load existing data or generate sample data"""
    if data_cache['projects'] is None:
        # For MVP, generate sample data
        scraper = PAIMANAScraper(state='maharashtra')
        df = scraper.extract_projects()
        
        # Run analytics
        analyzer = DelayAnalyzer()
        df = analyzer.calculate_delay_days(df)
        df = analyzer.calculate_cost_overrun(df)
        analytics_report = analyzer.generate_analytics_report(df)
        
        # Run quality audit
        auditor = DataQualityAuditor()
        quality_report = auditor.audit(df)
        quality_summary = auditor.generate_audit_summary(quality_report)
        
        data_cache['projects'] = df
        data_cache['analytics'] = analytics_report
        data_cache['quality_report'] = quality_summary
    
    return data_cache


@app.route('/')
def index():
    """Home page"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>PAIMANA Intelligence Platform</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                max-width: 1200px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f5f5f5;
            }
            h1 {
                color: #2c3e50;
                border-bottom: 3px solid #3498db;
                padding-bottom: 10px;
            }
            .card {
                background: white;
                padding: 20px;
                margin: 20px 0;
                border-radius: 8px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            .stat {
                display: inline-block;
                margin: 10px 20px;
                padding: 15px;
                background: #ecf0f1;
                border-radius: 5px;
                min-width: 150px;
            }
            .stat-value {
                font-size: 24px;
                font-weight: bold;
                color: #3498db;
            }
            .stat-label {
                font-size: 12px;
                color: #7f8c8d;
                text-transform: uppercase;
            }
            .warning {
                background: #fff3cd;
                border-left: 4px solid #ffc107;
                padding: 15px;
                margin: 10px 0;
            }
            .success {
                background: #d4edda;
                border-left: 4px solid #28a745;
                padding: 15px;
                margin: 10px 0;
            }
            a {
                color: #3498db;
                text-decoration: none;
            }
            a:hover {
                text-decoration: underline;
            }
            table {
                width: 100%;
                border-collapse: collapse;
                margin: 20px 0;
            }
            th, td {
                padding: 12px;
                text-align: left;
                border-bottom: 1px solid #ddd;
            }
            th {
                background-color: #3498db;
                color: white;
            }
            tr:hover {
                background-color: #f5f5f5;
            }
            .nav {
                background: #2c3e50;
                padding: 15px;
                margin: -20px -20px 20px -20px;
                border-radius: 8px 8px 0 0;
            }
            .nav a {
                color: white;
                margin-right: 20px;
                font-weight: bold;
            }
        </style>
    </head>
    <body>
        <div class="card">
            <div class="nav">
                <a href="/">Home</a>
                <a href="/api/projects">API: Projects</a>
                <a href="/api/analytics">API: Analytics</a>
                <a href="/api/quality">API: Quality Report</a>
            </div>
            
            <h1>🏗️ PAIMANA Intelligence Platform</h1>
            <p><strong>Infrastructure Transparency Through AI</strong></p>
            
            <div class="success">
                <strong>✅ MVP Prototype Active</strong><br>
                This is a proof-of-concept dashboard demonstrating the PAIMANA Intelligence Platform capabilities.
            </div>
            
            <h2>📊 Quick Stats</h2>
            <div id="stats">Loading...</div>
            
            <h2>⚠️ Top Delayed Projects</h2>
            <div id="delayed">Loading...</div>
            
            <h2>💰 Cost Overruns</h2>
            <div id="overruns">Loading...</div>
            
            <h2>📋 Data Quality Report</h2>
            <div id="quality">Loading...</div>
            
            <h2>🔌 API Endpoints</h2>
            <ul>
                <li><a href="/api/projects">/api/projects</a> - All project data (CSV format)</li>
                <li><a href="/api/analytics">/api/analytics</a> - Analytics report (JSON)</li>
                <li><a href="/api/quality">/api/quality</a> - Data quality report (JSON)</li>
                <li><a href="/api/delayed">/api/delayed</a> - Delayed projects only (JSON)</li>
            </ul>
        </div>
        
        <script>
            // Fetch and display data
            fetch('/api/analytics')
                .then(r => r.json())
                .then(data => {
                    const stats = data.summary_statistics;
                    document.getElementById('stats').innerHTML = `
                        <div class="stat">
                            <div class="stat-value">${stats.total_projects}</div>
                            <div class="stat-label">Total Projects</div>
                        </div>
                        <div class="stat">
                            <div class="stat-value">${stats.delayed_projects}</div>
                            <div class="stat-label">Delayed</div>
                        </div>
                        <div class="stat">
                            <div class="stat-value">${stats.on_time_projects}</div>
                            <div class="stat-label">On Time</div>
                        </div>
                        <div class="stat">
                            <div class="stat-value">${stats.average_delay_days.toFixed(0)}</div>
                            <div class="stat-label">Avg Delay (days)</div>
                        </div>
                        <div class="stat">
                            <div class="stat-value">${stats.average_progress_percent.toFixed(1)}%</div>
                            <div class="stat-label">Avg Progress</div>
                        </div>
                    `;
                    
                    // Delayed projects table
                    if (data.top_delayed_projects.length > 0) {
                        let table = '<table><tr><th>Project ID</th><th>Name</th><th>District</th><th>Delay (days)</th><th>Progress</th></tr>';
                        data.top_delayed_projects.slice(0, 10).forEach(p => {
                            table += `<tr>
                                <td>${p.project_id}</td>
                                <td>${p.project_name}</td>
                                <td>${p.district}</td>
                                <td>${p.delay_days}</td>
                                <td>${p.physical_progress_percent.toFixed(1)}%</td>
                            </tr>`;
                        });
                        table += '</table>';
                        document.getElementById('delayed').innerHTML = table;
                    } else {
                        document.getElementById('delayed').innerHTML = '<p>No significantly delayed projects found.</p>';
                    }
                    
                    // Cost overruns
                    if (data.top_cost_overruns.length > 0) {
                        let table = '<table><tr><th>Project ID</th><th>Name</th><th>Overrun %</th><th>Sanctioned</th><th>Spent</th></tr>';
                        data.top_cost_overruns.slice(0, 10).forEach(p => {
                            table += `<tr>
                                <td>${p.project_id}</td>
                                <td>${p.project_name}</td>
                                <td>${p.cost_overrun_percent.toFixed(1)}%</td>
                                <td>₹${(p.sanctioned_cost/10000000).toFixed(2)} Cr</td>
                                <td>₹${(p.expenditure_to_date/10000000).toFixed(2)} Cr</td>
                            </tr>`;
                        });
                        table += '</table>';
                        document.getElementById('overruns').innerHTML = table;
                    } else {
                        document.getElementById('overruns').innerHTML = '<p>No significant cost overruns found.</p>';
                    }
                });
            
            fetch('/api/quality')
                .then(r => r.json())
                .then(data => {
                    document.getElementById('quality').innerHTML = `
                        <div class="stat">
                            <div class="stat-value">${data.overall_grade}</div>
                            <div class="stat-label">Quality Grade</div>
                        </div>
                        <div class="stat">
                            <div class="stat-value">${data.reliability_score}</div>
                            <div class="stat-label">Reliability Score</div>
                        </div>
                        <div class="stat">
                            <div class="stat-value">${data.valid_records}/${data.total_records}</div>
                            <div class="stat-label">Valid Records</div>
                        </div>
                        <div class="warning">
                            <strong>Anomalies:</strong> ${data.anomalies.total} total 
                            (${data.anomalies.high_severity} high severity, ${data.anomalies.medium_severity} medium severity)
                        </div>
                        <p><strong>Recommendation:</strong> ${data.recommendation}</p>
                    `;
                });
        </script>
    </body>
    </html>
    """


@app.route('/api/projects')
def api_projects():
    """Get all projects as CSV"""
    data = load_or_generate_data()
    csv = data['projects'].to_csv(index=False)
    return csv, 200, {'Content-Type': 'text/csv', 
                      'Content-Disposition': 'attachment; filename=projects.csv'}


@app.route('/api/analytics')
def api_analytics():
    """Get analytics report"""
    data = load_or_generate_data()
    # Convert to JSON string and back to handle numpy/pandas types
    import json
    analytics_json = json.dumps(data['analytics'], default=str)
    return analytics_json, 200, {'Content-Type': 'application/json'}


@app.route('/api/quality')
def api_quality():
    """Get quality report"""
    data = load_or_generate_data()
    return jsonify(data['quality_report'])


@app.route('/api/delayed')
def api_delayed():
    """Get delayed projects only"""
    data = load_or_generate_data()
    delayed = data['projects'][data['projects']['delay_days'] > 0]
    return delayed.to_json(orient='records')


if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 PAIMANA Intelligence Platform Dashboard")
    print("="*60)
    print("\nStarting server at http://localhost:5000")
    print("\nAvailable endpoints:")
    print("  - http://localhost:5000/          (Dashboard)")
    print("  - http://localhost:5000/api/projects    (CSV)")
    print("  - http://localhost:5000/api/analytics   (JSON)")
    print("  - http://localhost:5000/api/quality     (JSON)")
    print("\nPress Ctrl+C to stop the server\n")
    
    app.run(debug=True, port=5000)
