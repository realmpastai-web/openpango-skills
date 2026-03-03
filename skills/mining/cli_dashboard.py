#!/usr/bin/env python3
"""
OpenPango Mining Pool CLI Dashboard
A rich terminal UI for monitoring mining operations via Textual.

Usage:
    python cli_dashboard.py           # Start dashboard
    python cli_dashboard.py --mock    # Start with mock data
"""

import sqlite3
import json
import os
import sys
import time
import random
import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from collections import deque

from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import (
    Header, Footer, Static, DataTable, ProgressBar, 
    Label, Rule, Log, Button
)
from textual.reactive import reactive
from textual.binding import Binding
from textual.timer import Timer


# ============================================================================
# Data Models
# ============================================================================

@dataclass
class Miner:
    id: str
    name: str
    status: str  # 'active', 'idle', 'offline'
    hashrate: float  # MH/s
    accepted_shares: int
    rejected_shares: int
    last_seen: datetime
    uptime_seconds: int

@dataclass
class Task:
    id: str
    type: str
    status: str  # 'pending', 'running', 'completed', 'failed'
    miner_id: Optional[str]
    reward: float
    created_at: datetime
    completed_at: Optional[datetime]

@dataclass
class Earning:
    timestamp: datetime
    amount: float
    miner_id: str

@dataclass
class SystemHealth:
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    network_status: str  # 'connected', 'degraded', 'offline'
    db_status: str  # 'healthy', 'slow', 'error'
    pool_connected: bool


# ============================================================================
# Database Interface
# ============================================================================

class MiningDatabase:
    """Interface to the mining pool SQLite database."""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            workspace = os.path.expanduser("~/.openpango/mining")
            os.makedirs(workspace, exist_ok=True)
            db_path = os.path.join(workspace, "pool.db")
        self.db_path = db_path
        self._ensure_tables()
    
    def _ensure_tables(self):
        """Create tables if they don't exist."""
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript('''
                CREATE TABLE IF NOT EXISTS miners (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    status TEXT DEFAULT 'idle',
                    hashrate REAL DEFAULT 0,
                    accepted_shares INTEGER DEFAULT 0,
                    rejected_shares INTEGER DEFAULT 0,
                    last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    uptime_seconds INTEGER DEFAULT 0
                );
                
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    type TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    miner_id TEXT,
                    reward REAL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP,
                    FOREIGN KEY (miner_id) REFERENCES miners(id)
                );
                
                CREATE TABLE IF NOT EXISTS earnings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    amount REAL NOT NULL,
                    miner_id TEXT,
                    FOREIGN KEY (miner_id) REFERENCES miners(id)
                );
                
                CREATE INDEX IF NOT EXISTS idx_miners_status ON miners(status);
                CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
                CREATE INDEX IF NOT EXISTS idx_earnings_time ON earnings(timestamp);
            ''')
            conn.commit()
    
    def seed_mock_data(self):
        """Populate with mock data for testing/demo."""
        miners = [
            ("miner_001", "Alpha-Rig", "active", 125.5, 15420, 12, 3600),
            ("miner_002", "Beta-Node", "active", 98.3, 12300, 8, 7200),
            ("miner_003", "Gamma-Pi", "idle", 0.0, 5400, 45, 1800),
            ("miner_004", "Delta-VM", "active", 45.7, 8900, 23, 5400),
            ("miner_005", "Echo-Server", "offline", 0.0, 3200, 156, 900),
        ]
        
        task_types = ["hash_crack", "model_inference", "data_process", "validation"]
        task_statuses = ["pending", "running", "completed", "completed", "failed"]
        
        with sqlite3.connect(self.db_path) as conn:
            # Clear existing
            conn.execute("DELETE FROM earnings")
            conn.execute("DELETE FROM tasks")
            conn.execute("DELETE FROM miners")
            
            # Insert miners
            for m in miners:
                last_seen = datetime.now() - timedelta(minutes=m[5])
                uptime = m[6]  # Use provided uptime
                conn.execute('''
                    INSERT INTO miners (id, name, status, hashrate, accepted_shares, rejected_shares, last_seen, uptime_seconds)
                    VALUES (?, ?, ?, ?, ?, 0, ?, ?)
                ''', (m[0], m[1], m[2], m[3], m[4], last_seen, uptime))
            
            # Insert recent tasks
            for i in range(20):
                task_id = f"task_{i:04d}"
                task_type = random.choice(task_types)
                status = random.choice(task_statuses)
                miner_id = random.choice([m[0] for m in miners]) if status != "pending" else None
                reward = round(random.uniform(0.001, 0.5), 4)
                created = datetime.now() - timedelta(minutes=random.randint(1, 120))
                completed = created + timedelta(minutes=random.randint(1, 30)) if status in ["completed", "failed"] else None
                
                conn.execute('''
                    INSERT INTO tasks (id, type, status, miner_id, reward, created_at, completed_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (task_id, task_type, status, miner_id, reward, created, completed))
            
            # Insert earnings history (last 24 hours)
            for hour in range(24):
                for _ in range(random.randint(1, 5)):
                    timestamp = datetime.now() - timedelta(hours=hour, minutes=random.randint(0, 59))
                    amount = round(random.uniform(0.01, 0.2), 4)
                    miner_id = random.choice([m[0] for m in miners])
                    conn.execute('''
                        INSERT INTO earnings (timestamp, amount, miner_id)
                        VALUES (?, ?, ?)
                    ''', (timestamp, amount, miner_id))
            
            conn.commit()
    
    def get_miners(self) -> List[Miner]:
        """Fetch all miners."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute('''
                SELECT id, name, status, hashrate, accepted_shares, rejected_shares, 
                       last_seen, uptime_seconds 
                FROM miners 
                ORDER BY status DESC, hashrate DESC
            ''')
            return [Miner(
                id=row['id'],
                name=row['name'],
                status=row['status'],
                hashrate=row['hashrate'],
                accepted_shares=row['accepted_shares'],
                rejected_shares=row['rejected_shares'],
                last_seen=datetime.fromisoformat(row['last_seen']),
                uptime_seconds=row['uptime_seconds']
            ) for row in cursor.fetchall()]
    
    def get_tasks(self, limit: int = 10) -> List[Task]:
        """Fetch recent tasks."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute('''
                SELECT id, type, status, miner_id, reward, created_at, completed_at
                FROM tasks 
                ORDER BY created_at DESC
                LIMIT ?
            ''', (limit,))
            rows = cursor.fetchall()
            return [Task(
                id=row['id'],
                type=row['type'],
                status=row['status'],
                miner_id=row['miner_id'],
                reward=row['reward'],
                created_at=datetime.fromisoformat(row['created_at']),
                completed_at=datetime.fromisoformat(row['completed_at']) if row['completed_at'] else None
            ) for row in rows]
    
    def get_earnings(self, hours: int = 24) -> List[Earning]:
        """Fetch earnings for time period."""
        since = datetime.now() - timedelta(hours=hours)
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute('''
                SELECT timestamp, amount, miner_id
                FROM earnings 
                WHERE timestamp > ?
                ORDER BY timestamp
            ''', (since,))
            return [Earning(
                timestamp=datetime.fromisoformat(row['timestamp']),
                amount=row['amount'],
                miner_id=row['miner_id']
            ) for row in cursor.fetchall()]
    
    def get_system_health(self) -> SystemHealth:
        """Get current system health metrics."""
        import psutil
        
        cpu = psutil.cpu_percent(interval=0.1)
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Check DB health
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("SELECT 1")
                db_status = "healthy"
        except Exception:
            db_status = "error"
        
        return SystemHealth(
            cpu_percent=cpu,
            memory_percent=mem.percent,
            disk_percent=(disk.used / disk.total) * 100,
            network_status="connected",  # Simplified
            db_status=db_status,
            pool_connected=True
        )
    
    def submit_test_task(self) -> str:
        """Submit a test task to the queue."""
        task_id = f"task_{datetime.now().strftime('%Y%m%d%H%M%S')}_{random.randint(1000, 9999)}"
        task_types = ["hash_crack", "model_inference", "data_process", "validation"]
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT INTO tasks (id, type, status, reward, created_at)
                VALUES (?, ?, 'pending', ?, ?)
            ''', (task_id, random.choice(task_types), round(random.uniform(0.01, 0.1), 4), datetime.now()))
            conn.commit()
        
        return task_id


# ============================================================================
# Dashboard Components
# ============================================================================

class StatusIndicator(Static):
    """A colored status indicator widget."""
    
    STATUS_COLORS = {
        'active': 'green',
        'running': 'green',
        'completed': 'blue',
        'healthy': 'green',
        'connected': 'green',
        'idle': 'yellow',
        'pending': 'yellow',
        'degraded': 'yellow',
        'slow': 'yellow',
        'offline': 'red',
        'failed': 'red',
        'error': 'red',
    }
    
    def __init__(self, status: str, label: str = "", **kwargs):
        self.status = status.lower()
        self.label = label or status
        super().__init__(**kwargs)
    
    def compose(self) -> ComposeResult:
        color = self.STATUS_COLORS.get(self.status, 'white')
        yield Label(f"[{color}]●[/{color}] {self.label}")


class MinerPanel(Static):
    """Panel displaying miner status."""
    
    def compose(self) -> ComposeResult:
        yield Label("[bold]⛏ Miner Status[/bold]", classes="panel-title")
        yield Rule()
        self.table = DataTable(show_header=True, zebra_stripes=True)
        self.table.add_columns("Miner", "Status", "Hashrate", "Shares", "Uptime")
        yield self.table
    
    def update_miners(self, miners: List[Miner]):
        """Update the miner table."""
        self.table.clear()
        for m in miners:
            status_color = {
                'active': 'green',
                'idle': 'yellow', 
                'offline': 'red'
            }.get(m.status, 'white')
            
            uptime_str = self._format_uptime(m.uptime_seconds)
            hashrate_str = f"{m.hashrate:.1f} MH/s" if m.hashrate > 0 else "-"
            
            self.table.add_row(
                m.name,
                f"[{status_color}]{m.status}[/{status_color}]",
                hashrate_str,
                str(m.accepted_shares),
                uptime_str
            )
    
    def _format_uptime(self, seconds: int) -> str:
        """Format uptime in human readable form."""
        if seconds < 60:
            return f"{seconds}s"
        elif seconds < 3600:
            return f"{seconds//60}m"
        elif seconds < 86400:
            return f"{seconds//3600}h"
        else:
            return f"{seconds//86400}d"


class TaskPanel(Static):
    """Panel displaying task queue."""
    
    def compose(self) -> ComposeResult:
        yield Label("[bold]📋 Task Queue[/bold]", classes="panel-title")
        yield Rule()
        self.table = DataTable(show_header=True, zebra_stripes=True)
        self.table.add_columns("Task ID", "Type", "Status", "Reward", "Miner")
        yield self.table
    
    def update_tasks(self, tasks: List[Task]):
        """Update the task table."""
        self.table.clear()
        for t in tasks[:10]:  # Show last 10
            status_color = {
                'completed': 'blue',
                'running': 'green',
                'pending': 'yellow',
                'failed': 'red'
            }.get(t.status, 'white')
            
            self.table.add_row(
                t.id[:12] + "...",
                t.type,
                f"[{status_color}]{t.status}[/{status_color}]",
                f"{t.reward:.4f}",
                t.miner_id[:8] + "..." if t.miner_id else "-"
            )


class EarningsPanel(Static):
    """Panel displaying earnings graph."""
    
    def compose(self) -> ComposeResult:
        yield Label("[bold]💰 Earnings (24h)[/bold]", classes="panel-title")
        yield Rule()
        self.earnings_text = Static("Loading...", classes="earnings-graph")
        yield self.earnings_text
        self.total_label = Label("", classes="earnings-total")
        yield self.total_label
    
    def update_earnings(self, earnings: List[Earning]):
        """Update earnings display with ASCII chart."""
        if not earnings:
            self.earnings_text.update("No earnings data")
            return
        
        # Group by hour
        hourly = {}
        for e in earnings:
            hour = e.timestamp.replace(minute=0, second=0, microsecond=0)
            hourly[hour] = hourly.get(hour, 0) + e.amount
        
        # Get last 12 hours
        now = datetime.now().replace(minute=0, second=0, microsecond=0)
        hours = [(now - timedelta(hours=i)) for i in range(11, -1, -1)]
        
        values = [hourly.get(h, 0) for h in hours]
        max_val = max(values) if values else 1
        if max_val == 0:
            max_val = 1
        
        # Build ASCII chart
        lines = []
        for row in range(8, 0, -1):
            line = ""
            for v in values:
                bar_height = int((v / max_val) * 8)
                if bar_height >= row:
                    line += "█   "
                else:
                    line += "    "
            lines.append(line)
        
        chart = "\n".join(lines)
        self.earnings_text.update(chart)
        
        total = sum(values)
        self.total_label.update(f"Total: [green]{total:.4f}[/green] | Max/hr: {max_val:.4f}")


class HealthPanel(Static):
    """Panel displaying system health."""
    
    def compose(self) -> ComposeResult:
        yield Label("[bold]❤ System Health[/bold]", classes="panel-title")
        yield Rule()
        
        with Vertical():
            self.cpu_bar = ProgressBar(total=100, show_eta=False, show_percentage=True)
            yield Label("CPU:")
            yield self.cpu_bar
            
            self.mem_bar = ProgressBar(total=100, show_eta=False, show_percentage=True)
            yield Label("Memory:")
            yield self.mem_bar
            
            self.disk_bar = ProgressBar(total=100, show_eta=False, show_percentage=True)
            yield Label("Disk:")
            yield self.disk_bar
            
            yield Rule()
            
            with Horizontal():
                self.db_status = Static("DB: -")
                self.network_status = Static("Net: -")
                self.pool_status = Static("Pool: -")
            
            yield self.db_status
            yield self.network_status
            yield self.pool_status
    
    def update_health(self, health: SystemHealth):
        """Update health indicators."""
        self.cpu_bar.update(progress=health.cpu_percent)
        self.mem_bar.update(progress=health.memory_percent)
        self.disk_bar.update(progress=health.disk_percent)
        
        db_color = {'healthy': 'green', 'slow': 'yellow', 'error': 'red'}.get(health.db_status, 'white')
        net_color = {'connected': 'green', 'degraded': 'yellow', 'offline': 'red'}.get(health.network_status, 'white')
        pool_color = 'green' if health.pool_connected else 'red'
        
        self.db_status.update(f"DB: [{db_color}]{health.db_status}[/{db_color}]")
        self.network_status.update(f"Net: [{net_color}]{health.network_status}[/{net_color}]")
        self.pool_status.update(f"Pool: [{pool_color}]{'Connected' if health.pool_connected else 'Disconnected'}[/{pool_color}]")


# ============================================================================
# Main Dashboard App
# ============================================================================

class MiningDashboard(App):
    """OpenPango Mining Pool CLI Dashboard."""
    
    TITLE = "⛏ OpenPango Mining Pool"
    SUB_TITLE = "Live Operator Dashboard"
    
    CSS = """
    Screen {
        layout: grid;
        grid-size: 2;
        grid-rows: 1fr 1fr;
        grid-columns: 1fr 1fr;
        padding: 1;
    }
    
    .panel-title {
        text-style: bold;
        color: $primary;
        padding: 1 0;
    }
    
    MinerPanel, TaskPanel, EarningsPanel, HealthPanel {
        border: solid $primary;
        padding: 1;
        margin: 0 1 1 0;
    }
    
    .earnings-graph {
        height: 10;
        content-align: center middle;
        color: $success;
    }
    
    .earnings-total {
        text-align: center;
        padding: 1 0 0 0;
    }
    
    DataTable {
        height: 1fr;
        border: none;
    }
    
    ProgressBar {
        height: 1;
        margin: 0 0 1 0;
    }
    """
    
    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("r", "refresh", "Refresh"),
        Binding("m", "miner_detail", "Miner Detail"),
        Binding("t", "test_task", "Test Task"),
    ]
    
    def __init__(self, db: MiningDatabase = None, **kwargs):
        self.db = db or MiningDatabase()
        self.refresh_timer: Optional[Timer] = None
        super().__init__(**kwargs)
    
    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield MinerPanel()
        yield TaskPanel()
        yield EarningsPanel()
        yield HealthPanel()
        yield Footer()
    
    def on_mount(self):
        """Initialize and start refresh timer."""
        self.refresh_data()
        self.refresh_timer = self.set_interval(5, self.refresh_data)
    
    def refresh_data(self):
        """Refresh all dashboard data."""
        try:
            miners = self.db.get_miners()
            tasks = self.db.get_tasks(limit=20)
            earnings = self.db.get_earnings(hours=24)
            health = self.db.get_system_health()
            
            self.query_one(MinerPanel).update_miners(miners)
            self.query_one(TaskPanel).update_tasks(tasks)
            self.query_one(EarningsPanel).update_earnings(earnings)
            self.query_one(HealthPanel).update_health(health)
        except Exception as e:
            self.notify(f"Refresh error: {e}", severity="error")
    
    def action_refresh(self):
        """Manual refresh action."""
        self.refresh_data()
        self.notify("Data refreshed", severity="information")
    
    def action_miner_detail(self):
        """Show detailed miner view."""
        miners = self.db.get_miners()
        if not miners:
            self.notify("No miners found", severity="warning")
            return
        
        active = [m for m in miners if m.status == 'active']
        total_hash = sum(m.hashrate for m in active)
        total_shares = sum(m.accepted_shares for m in miners)
        
        detail = f"""
[b]Active Miners:[/b] {len(active)}/{len(miners)}
[b]Total Hashrate:[/b] {total_hash:.2f} MH/s
[b]Total Shares:[/b] {total_shares:,}
[b]Top Performer:[/b] {max(miners, key=lambda m: m.hashrate).name if miners else 'N/A'}
        """.strip()
        
        self.notify(detail, title="Miner Statistics", timeout=5)
    
    def action_test_task(self):
        """Submit a test task."""
        try:
            task_id = self.db.submit_test_task()
            self.refresh_data()
            self.notify(f"Test task submitted: {task_id[:20]}...", severity="success")
        except Exception as e:
            self.notify(f"Failed to submit task: {e}", severity="error")


# ============================================================================
# Entry Point
# ============================================================================

def main():
    parser = argparse.ArgumentParser(description="OpenPango Mining Pool CLI Dashboard")
    parser.add_argument("--mock", action="store_true", help="Seed with mock data")
    parser.add_argument("--db", type=str, help="Path to SQLite database")
    args = parser.parse_args()
    
    db = MiningDatabase(db_path=args.db)
    
    if args.mock:
        db.seed_mock_data()
        print("✅ Mock data seeded successfully")
    
    app = MiningDashboard(db=db)
    app.run()


if __name__ == "__main__":
    main()
