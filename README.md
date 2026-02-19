# OpenClaw LogViewer Dashboard

A minimalist, modern dashboard for visualizing OpenClaw logs in real-time. Features a sleek dark mode design with glassmorphism effects, live log streaming (Tail -f), and powerful filtering.

## Features

- **Real-time Monitoring**: Automatically tails log files and updates the UI instantly using Server-Sent Events (SSE).
- **Dual Log Support**: Specialized views for both Audit Logs (`config-audit.jsonl`) and System Logs (`openclaw-*.log`).
- **Modern UI**: Full Dark Mode with Apple-inspired aesthetics and responsive design.
- **Smart Filtering**: Global search and quick filters for Errors, Warnings, and specific events.
- **Detail Inspector**: Click any log entry to view the full JSON payload with syntax highlighting.
- **Zero Config**: Automatically detects log files in standard OpenClaw directories or falls back gracefully.

## Prerequisites

- **Python 3.8+**
- **Internet Access** (for loading Tailwind CSS via CDN)

## Quick Start

1. **Run the setup script**:
   ```bash
   chmod +x start.sh
   ./start.sh
   ```
   This will create a virtual environment, install dependencies, and start the server.

2. **Open your browser**:
   Navigate to [http://localhost:8000](http://localhost:8000)

## Configuration

The dashboard looks for logs in the following default locations:
- **Audit Logs**: `~/.openclaw/logs/config-audit.jsonl`
- **System Logs**: `/tmp/openclaw/openclaw-YYYY-MM-DD.log` (Latest file)

You can override these paths by setting environment variables before running:

```bash
export AUDIT_LOG_PATH="/path/to/audit.jsonl"
export SYSTEM_LOG_DIR="/path/to/system/logs"
./start.sh
```

## Testing with Mock Data

If you don't have real OpenClaw logs yet, you can generate dummy data:

```bash
python3 scripts/mock_logs.py
```
Leave this script running in a separate terminal to see live updates in the dashboard.
