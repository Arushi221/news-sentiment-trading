from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
import json
import os
from pathlib import Path
from datetime import datetime

app = Flask(__name__)
CORS(app)

BACKTESTS_DIR = Path(__file__).parent / "backtests"

def parse_backtest_run(backtest_dir):
    """Parse a single backtest run directory and extract key metrics."""
    summary_files = list(backtest_dir.glob("*-summary.json"))
    if not summary_files:
        return None

    summary_path = summary_files[0]

    try:
        with open(summary_path) as f:
            data = json.load(f)
    except:
        return None

    # Extract parameters
    params = data.get("algorithmConfiguration", {}).get("parameters", {})

    # Extract key statistics
    stats = data.get("statistics", {})
    portfolio_stats = data.get("totalPerformance", {}).get("portfolioStatistics", {})
    runtime_stats = data.get("runtimeStatistics", {})
    state = data.get("state", {})

    return {
        "id": backtest_dir.name,
        "timestamp": backtest_dir.name,
        "parameters": {
            "lookback_days": params.get("lookback_days", "N/A"),
            "smooth_days": params.get("smooth_days", "N/A"),
            "entry_z": params.get("entry_z", "N/A"),
            "exit_z": params.get("exit_z", "N/A"),
            "vol_threshold": params.get("vol_threshold", "N/A"),
        },
        "metrics": {
            "sharpe_ratio": float(stats.get("Sharpe Ratio", 0) or 0),
            "return": float(stats.get("Compounding Annual Return", "0%").rstrip("%") or 0),
            "drawdown": float(stats.get("Drawdown", "0%").rstrip("%") or 0),
            "win_rate": float(stats.get("Win Rate", "0%").rstrip("%") or 0),
            "profit_loss_ratio": float(stats.get("Profit-Loss Ratio", 0) or 0),
            "total_orders": int(stats.get("Total Orders", 0) or 0),
            "net_profit": float(stats.get("Net Profit", "0%").rstrip("%") or 0),
        },
        "risk_metrics": {
            "max_drawdown": float(portfolio_stats.get("drawdown", 0) or 0),
            "sortino_ratio": float(stats.get("Sortino Ratio", 0) or 0),
            "alpha": float(stats.get("Alpha", 0) or 0),
            "beta": float(stats.get("Beta", 0) or 0),
            "annual_std_dev": float(stats.get("Annual Standard Deviation", 0) or 0),
        },
        "trade_stats": {
            "total_trades": data.get("totalPerformance", {}).get("tradeStatistics", {}).get("totalNumberOfTrades", 0),
            "winning_trades": data.get("totalPerformance", {}).get("tradeStatistics", {}).get("numberOfWinningTrades", 0),
            "losing_trades": data.get("totalPerformance", {}).get("tradeStatistics", {}).get("numberOfLosingTrades", 0),
            "avg_win": float(data.get("totalPerformance", {}).get("tradeStatistics", {}).get("averageProfit", 0) or 0),
            "avg_loss": float(data.get("totalPerformance", {}).get("tradeStatistics", {}).get("averageLoss", 0) or 0),
        },
        "portfolio": {
            "start_equity": float(portfolio_stats.get("startEquity", 0) or 0),
            "end_equity": float(portfolio_stats.get("endEquity", 0) or 0),
            "total_net_profit": float(portfolio_stats.get("totalNetProfit", 0) or 0),
        },
        "status": state.get("Status", "Unknown"),
        "runtime_seconds": float(state.get("LogCount", 0)),
    }

@app.route("/api/backtests", methods=["GET"])
def get_backtests():
    """Return all backtest results."""
    backtests = []

    if not BACKTESTS_DIR.exists():
        return jsonify({"error": "Backtests directory not found"}), 404

    for backtest_dir in sorted(BACKTESTS_DIR.iterdir(), reverse=True):
        if backtest_dir.is_dir():
            result = parse_backtest_run(backtest_dir)
            if result:
                backtests.append(result)

    return jsonify({
        "backtests": backtests,
        "count": len(backtests)
    })

@app.route("/api/comparison", methods=["GET"])
def get_comparison():
    """Return comparison data for visualization."""
    backtests = []

    if not BACKTESTS_DIR.exists():
        return jsonify({"error": "Backtests directory not found"}), 404

    for backtest_dir in sorted(BACKTESTS_DIR.iterdir(), reverse=True):
        if backtest_dir.is_dir():
            result = parse_backtest_run(backtest_dir)
            if result:
                backtests.append(result)

    return jsonify(backtests)

@app.route("/api/parameters", methods=["GET"])
def get_parameters():
    """Return parameter ranges for analysis."""
    backtests = []

    if not BACKTESTS_DIR.exists():
        return jsonify({"error": "Backtests directory not found"}), 404

    for backtest_dir in sorted(BACKTESTS_DIR.iterdir()):
        if backtest_dir.is_dir():
            result = parse_backtest_run(backtest_dir)
            if result:
                backtests.append(result)

    # Build parameter analysis
    param_names = ["lookback_days", "smooth_days", "entry_z", "exit_z", "vol_threshold"]
    param_analysis = {}

    for param in param_names:
        values = [float(b["parameters"][param]) for b in backtests if b["parameters"][param] != "N/A"]
        if values:
            param_analysis[param] = {
                "values": sorted(set(values)),
                "count": len(backtests)
            }

    return jsonify({
        "parameters": param_analysis,
        "backtests": backtests
    })

@app.route("/", methods=["GET"])
def serve_frontend():
    """Serve the React frontend."""
    return send_from_directory("frontend", "index.html")

@app.route("/<path:filename>", methods=["GET"])
def serve_static(filename):
    """Serve static files."""
    return send_from_directory("frontend", filename)

if __name__ == "__main__":
    print("Starting Flask server on http://localhost:5000")
    print(f"Backtests directory: {BACKTESTS_DIR}")
    app.run(debug=True, port=5000)
