import os
import shutil
import tempfile
from pathlib import Path
from typing import Generator
from unittest.mock import MagicMock

import pytest


@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """Create a temporary directory for testing."""
    temp_path = tempfile.mkdtemp()
    yield Path(temp_path)
    shutil.rmtree(temp_path)


@pytest.fixture
def mock_redis_client():
    """Mock Redis client for testing."""
    mock_client = MagicMock()
    mock_client.get.return_value = None
    mock_client.set.return_value = True
    mock_client.delete.return_value = 1
    mock_client.exists.return_value = False
    return mock_client


@pytest.fixture
def mock_spotify_client():
    """Mock Spotify client for testing."""
    mock_client = MagicMock()
    mock_client.current_playback.return_value = {
        "item": {
            "name": "Test Song",
            "artists": [{"name": "Test Artist"}],
            "album": {"name": "Test Album"},
        },
        "is_playing": True,
        "progress_ms": 30000,
        "duration_ms": 180000,
    }
    mock_client.current_user_playlists.return_value = {
        "items": [
            {"id": "playlist1", "name": "Test Playlist 1"},
            {"id": "playlist2", "name": "Test Playlist 2"},
        ]
    }
    return mock_client


@pytest.fixture
def sample_config():
    """Sample configuration for testing."""
    return {
        "spotify": {
            "client_id": "test_client_id",
            "client_secret": "test_client_secret",
            "redirect_uri": "http://localhost:8888/callback",
        },
        "redis": {
            "host": "localhost",
            "port": 6379,
            "db": 0,
        },
        "display": {
            "width": 320,
            "height": 240,
            "fps": 30,
        },
    }


@pytest.fixture
def mock_image():
    """Create a mock PIL Image object."""
    from PIL import Image
    
    image = Image.new("RGB", (100, 100), color="white")
    return image


@pytest.fixture(autouse=True)
def reset_env_vars():
    """Reset environment variables after each test."""
    original_env = os.environ.copy()
    yield
    os.environ.clear()
    os.environ.update(original_env)


@pytest.fixture
def mock_file_system(temp_dir):
    """Create a mock file system structure for testing."""
    test_files = {
        "config.json": '{"test": "data"}',
        "data/sample.txt": "Sample text content",
        "images/test.png": b"PNG mock data",
    }
    
    for file_path, content in test_files.items():
        full_path = temp_dir / file_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        if isinstance(content, bytes):
            full_path.write_bytes(content)
        else:
            full_path.write_text(content)
    
    return temp_dir


@pytest.fixture
def capture_logs():
    """Capture log messages during tests."""
    import logging
    from io import StringIO
    
    log_capture = StringIO()
    handler = logging.StreamHandler(log_capture)
    handler.setLevel(logging.DEBUG)
    
    root_logger = logging.getLogger()
    root_logger.addHandler(handler)
    root_logger.setLevel(logging.DEBUG)
    
    yield log_capture
    
    root_logger.removeHandler(handler)
    handler.close()