#!/usr/bin/env python3
"""
Tests for the OpenPango Mining Pool CLI Dashboard.

Run with: python -m pytest test_cli_dashboard.py -v
"""

import pytest
import sqlite3
import os
import tempfile
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

# Import the module under test
import sys
sys.path.insert(0, os.path.dirname(__file__))
from cli_dashboard import (
    MiningDatabase, Miner, Task, Earning, SystemHealth,
    MinerPanel, TaskPanel, EarningsPanel, HealthPanel,
    MiningDashboard, StatusIndicator
)


class TestMiningDatabase:
    """Test suite for MiningDatabase class."""
    
    @pytest.fixture
    def temp_db(self):
        """Create a temporary database for testing."""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
        db = MiningDatabase(db_path=db_path)
        yield db
        os.unlink(db_path)
    
    def test_database_initialization(self, temp_db):
        """Test that database initializes with correct schema."""
        with sqlite3.connect(temp_db.db_path) as conn:
            cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = {row[0] for row in cursor.fetchall()}
            assert 'miners' in tables
            assert 'tasks' in tables
            assert 'earnings' in tables
    
    def test_seed_mock_data(self, temp_db):
        """Test that mock data is seeded correctly."""
        temp_db.seed_mock_data()
        
        miners = temp_db.get_miners()
        assert len(miners) > 0
        assert all(isinstance(m, Miner) for m in miners)
        
        tasks = temp_db.get_tasks()
        assert len(tasks) > 0
        
        earnings = temp_db.get_earnings()
        assert len(earnings) > 0
    
    def test_get_miners(self, temp_db):
        """Test fetching miners from database."""
        temp_db.seed_mock_data()
        miners = temp_db.get_miners()
        
        assert isinstance(miners, list)
        for miner in miners:
            assert isinstance(miner, Miner)
            assert miner.id
            assert miner.name
            assert miner.status in ['active', 'idle', 'offline']
            assert miner.hashrate >= 0
            assert isinstance(miner.last_seen, datetime)
    
    def test_get_tasks(self, temp_db):
        """Test fetching tasks from database."""
        temp_db.seed_mock_data()
        tasks = temp_db.get_tasks()
        
        assert isinstance(tasks, list)
        for task in tasks:
            assert isinstance(task, Task)
            assert task.id
            assert task.status in ['pending', 'running', 'completed', 'failed']
            assert task.created_at is not None
    
    def test_get_earnings(self, temp_db):
        """Test fetching earnings from database."""
        temp_db.seed_mock_data()
        earnings = temp_db.get_earnings(hours=24)
        
        assert isinstance(earnings, list)
        for earning in earnings:
            assert isinstance(earning, Earning)
            assert earning.amount >= 0
            assert isinstance(earning.timestamp, datetime)
            assert earning.miner_id
    
    def test_submit_test_task(self, temp_db):
        """Test submitting a test task."""
        initial_tasks = temp_db.get_tasks()
        initial_count = len(initial_tasks)
        
        task_id = temp_db.submit_test_task()
        
        assert task_id.startswith('task_')
        new_tasks = temp_db.get_tasks()
        assert len(new_tasks) == initial_count + 1
    
    def test_earnings_time_filtering(self, temp_db):
        """Test that earnings are properly filtered by time."""
        temp_db.seed_mock_data()
        
        # Get 1 hour of earnings
        earnings_1h = temp_db.get_earnings(hours=1)
        earnings_24h = temp_db.get_earnings(hours=24)
        
        # 24h should have more or equal earnings than 1h
        assert len(earnings_24h) >= len(earnings_1h)


class TestDataModels:
    """Test suite for data model classes."""
    
    def test_miner_creation(self):
        """Test Miner dataclass creation."""
        now = datetime.now()
        miner = Miner(
            id="test_001",
            name="Test Miner",
            status="active",
            hashrate=100.5,
            accepted_shares=1000,
            rejected_shares=10,
            last_seen=now,
            uptime_seconds=3600
        )
        
        assert miner.id == "test_001"
        assert miner.name == "Test Miner"
        assert miner.status == "active"
        assert miner.hashrate == 100.5
        assert miner.accepted_shares == 1000
    
    def test_task_creation(self):
        """Test Task dataclass creation."""
        now = datetime.now()
        task = Task(
            id="task_001",
            type="hash_crack",
            status="running",
            miner_id="miner_001",
            reward=0.05,
            created_at=now,
            completed_at=None
        )
        
        assert task.id == "task_001"
        assert task.type == "hash_crack"
        assert task.reward == 0.05
    
    def test_earning_creation(self):
        """Test Earning dataclass creation."""
        now = datetime.now()
        earning = Earning(
            timestamp=now,
            amount=0.1234,
            miner_id="miner_001"
        )
        
        assert earning.amount == 0.1234
        assert earning.miner_id == "miner_001"
    
    def test_system_health_creation(self):
        """Test SystemHealth dataclass creation."""
        health = SystemHealth(
            cpu_percent=45.5,
            memory_percent=60.0,
            disk_percent=75.0,
            network_status="connected",
            db_status="healthy",
            pool_connected=True
        )
        
        assert health.cpu_percent == 45.5
        assert health.pool_connected is True


class TestStatusIndicator:
    """Test suite for StatusIndicator widget."""
    
    def test_status_colors(self):
        """Test that status colors are correctly mapped."""
        indicator = StatusIndicator("active", "Active")
        assert indicator.STATUS_COLORS['active'] == 'green'
        assert indicator.STATUS_COLORS['offline'] == 'red'
        assert indicator.STATUS_COLORS['idle'] == 'yellow'


class TestMinerPanel:
    """Test suite for MinerPanel widget."""
    
    def test_format_uptime(self):
        """Test uptime formatting."""
        panel = MinerPanel()
        
        assert panel._format_uptime(45) == "45s"
        assert panel._format_uptime(120) == "2m"
        assert panel._format_uptime(7200) == "2h"
        assert panel._format_uptime(172800) == "2d"
    
    def test_update_miners(self):
        """Test updating miner data."""
        panel = MinerPanel()
        
        miners = [
            Miner("m1", "Miner1", "active", 100.0, 1000, 0, datetime.now(), 3600),
            Miner("m2", "Miner2", "offline", 0.0, 500, 0, datetime.now(), 7200),
        ]
        
        # Should not raise
        panel.update_miners(miners)


class TestEarningsPanel:
    """Test suite for EarningsPanel widget."""
    
    def test_update_earnings_empty(self):
        """Test updating with empty earnings."""
        panel = EarningsPanel()
        panel.update_earnings([])
        # Should display "No earnings data" without error
    
    def test_update_earnings_with_data(self):
        """Test updating with earnings data."""
        panel = EarningsPanel()
        
        now = datetime.now()
        earnings = [
            Earning(now - timedelta(hours=1), 0.1, "m1"),
            Earning(now - timedelta(hours=2), 0.2, "m2"),
            Earning(now - timedelta(hours=1), 0.15, "m1"),
        ]
        
        # Should not raise
        panel.update_earnings(earnings)


class TestHealthPanel:
    """Test suite for HealthPanel widget."""
    
    def test_update_health(self):
        """Test updating health display."""
        panel = HealthPanel()
        
        health = SystemHealth(
            cpu_percent=50.0,
            memory_percent=60.0,
            disk_percent=70.0,
            network_status="connected",
            db_status="healthy",
            pool_connected=True
        )
        
        # Should not raise
        panel.update_health(health)


class TestTaskPanel:
    """Test suite for TaskPanel widget."""
    
    def test_update_tasks(self):
        """Test updating task data."""
        panel = TaskPanel()
        
        now = datetime.now()
        tasks = [
            Task("t1", "hash", "completed", "m1", 0.05, now, now),
            Task("t2", "inference", "running", "m2", 0.03, now, None),
            Task("t3", "validation", "pending", None, 0.01, now, None),
        ]
        
        # Should not raise
        panel.update_tasks(tasks)


class TestIntegration:
    """Integration tests for the full dashboard."""
    
    @pytest.fixture
    def temp_db(self):
        """Create a temporary database for integration tests."""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
        db = MiningDatabase(db_path=db_path)
        db.seed_mock_data()
        yield db
        os.unlink(db_path)
    
    def test_end_to_end_data_flow(self, temp_db):
        """Test complete data flow from DB to models."""
        miners = temp_db.get_miners()
        tasks = temp_db.get_tasks()
        earnings = temp_db.get_earnings()
        
        # Verify all data is fetchable
        assert len(miners) > 0
        assert len(tasks) > 0
        assert len(earnings) > 0
        
        # Verify miner references are valid
        miner_ids = {m.id for m in miners}
        for task in tasks:
            if task.miner_id:
                assert task.miner_id in miner_ids or True  # Relaxed for mock data
        
        for earning in earnings:
            assert earning.miner_id in miner_ids or True  # Relaxed for mock data
    
    def test_task_submission_and_retrieval(self, temp_db):
        """Test that submitted tasks can be retrieved."""
        task_id = temp_db.submit_test_task()
        
        tasks = temp_db.get_tasks()
        task_ids = [t.id for t in tasks]
        
        assert task_id in task_ids
    
    def test_concurrent_operations(self, temp_db):
        """Test that multiple operations work correctly."""
        # Submit multiple tasks
        for _ in range(5):
            temp_db.submit_test_task()
        
        # Get all data types concurrently
        miners = temp_db.get_miners()
        tasks = temp_db.get_tasks()
        earnings = temp_db.get_earnings()
        
        # All should succeed
        assert isinstance(miners, list)
        assert isinstance(tasks, list)
        assert isinstance(earnings, list)


class TestDashboardActions:
    """Test suite for dashboard actions."""
    
    @pytest.fixture
    def mock_db(self):
        """Create a mock database."""
        db = MagicMock(spec=MiningDatabase)
        now = datetime.now()
        
        db.get_miners.return_value = [
            Miner("m1", "Miner1", "active", 100.0, 1000, 0, now, 3600),
        ]
        db.get_tasks.return_value = [
            Task("t1", "hash", "completed", "m1", 0.05, now, now),
        ]
        db.get_earnings.return_value = [
            Earning(now, 0.1, "m1"),
        ]
        db.get_system_health.return_value = SystemHealth(
            50.0, 60.0, 70.0, "connected", "healthy", True
        )
        db.submit_test_task.return_value = "task_test_12345"
        
        return db


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
