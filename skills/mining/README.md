# OpenPango Mining Pool CLI Dashboard

A rich terminal UI dashboard for monitoring OpenPango mining operations, built with [Textual](https://textual.textualize.io/).

## Features

- 📊 **Real-time Monitoring**: Live-updating panels for miners, tasks, earnings, and system health
- ⛏ **Miner Status**: View active miners, hashrate, accepted shares, and uptime
- 📋 **Task Queue**: Monitor pending, running, completed, and failed tasks
- 💰 **Earnings Graph**: ASCII visualization of 24-hour earnings history
- ❤ **System Health**: CPU, memory, disk usage, and connectivity status
- ⌨️ **Keyboard Shortcuts**: Navigate and interact entirely via keyboard
- 🎨 **Color-coded Status**: Green/Yellow/Red indicators for quick status assessment
- 🔒 **SSH-Friendly**: Works entirely in terminal - no browser required

## Installation

```bash
pip install textual psutil
```

Or with the project's requirements:

```bash
pip install -r requirements.txt
```

## Usage

```bash
# Start the dashboard
python cli_dashboard.py

# Start with mock data for testing
python cli_dashboard.py --mock

# Use custom database path
python cli_dashboard.py --db /path/to/custom/pool.db
```

## Keyboard Shortcuts

| Key | Action |
|-----|--------|
| `q` | Quit dashboard |
| `r` | Refresh data manually |
| `m` | Show miner statistics popup |
| `t` | Submit a test task |

## Panels

### Miner Status
Displays all registered miners with:
- Name and ID
- Status (active/idle/offline) with color coding
- Current hashrate (MH/s)
- Accepted shares count
- Uptime (formatted as seconds/minutes/hours/days)

### Task Queue
Shows recent tasks with:
- Task ID and type
- Status (pending/running/completed/failed)
- Reward amount
- Assigned miner (if any)

### Earnings Graph
ASCII bar chart showing:
- Last 12 hours of earnings
- Hourly aggregation
- Total and max per-hour values

### System Health
Real-time metrics:
- CPU usage percentage bar
- Memory usage percentage bar
- Disk usage percentage bar
- Database connection status
- Network connectivity status
- Pool connection status

## Testing

```bash
# Run all tests
python -m pytest test_cli_dashboard.py -v

# Run with coverage
python -m pytest test_cli_dashboard.py --cov=cli_dashboard -v
```

## Architecture

```
cli_dashboard.py
├── Data Models (Miner, Task, Earning, SystemHealth)
├── MiningDatabase (SQLite interface)
├── UI Components
│   ├── MinerPanel
│   ├── TaskPanel
│   ├── EarningsPanel
│   └── HealthPanel
└── MiningDashboard (Main App)
```

## Requirements

- Python 3.8+
- `textual` - TUI framework
- `psutil` - System metrics
- `pytest` - Testing (dev only)

## Bounty

This module was built for the OpenPango bounty program.
- Issue: [#93](https://github.com/openpango/openpango-skills/issues/93)
- Reward: $3.50

## License

MIT License - See parent repository
