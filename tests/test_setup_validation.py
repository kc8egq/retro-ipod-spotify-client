import sys
from pathlib import Path

import pytest


class TestSetupValidation:
    """Validate that the testing infrastructure is properly configured."""
    
    def test_pytest_is_available(self):
        """Ensure pytest is properly installed."""
        assert "pytest" in sys.modules
    
    def test_project_structure_exists(self):
        """Verify the expected project structure is in place."""
        workspace = Path(__file__).parent.parent
        
        # Check main directories
        assert (workspace / "frontend").exists()
        assert (workspace / "clickwheel").exists()
        assert (workspace / "tests").exists()
        
        # Check test subdirectories
        assert (workspace / "tests" / "unit").exists()
        assert (workspace / "tests" / "integration").exists()
        
        # Check configuration files
        assert (workspace / "pyproject.toml").exists()
    
    def test_fixtures_are_available(self, temp_dir, mock_redis_client, mock_spotify_client):
        """Verify that conftest fixtures are accessible."""
        # Test temp_dir fixture
        assert temp_dir.exists()
        assert temp_dir.is_dir()
        
        # Test mock_redis_client fixture
        assert hasattr(mock_redis_client, "get")
        assert hasattr(mock_redis_client, "set")
        
        # Test mock_spotify_client fixture
        assert hasattr(mock_spotify_client, "current_playback")
        assert hasattr(mock_spotify_client, "current_user_playlists")
    
    @pytest.mark.unit
    def test_unit_marker_works(self):
        """Verify custom pytest markers are configured."""
        assert True
    
    @pytest.mark.integration
    def test_integration_marker_works(self):
        """Verify integration marker is configured."""
        assert True
    
    @pytest.mark.slow
    def test_slow_marker_works(self):
        """Verify slow marker is configured."""
        assert True
    
    def test_coverage_is_configured(self):
        """Verify coverage is properly configured."""
        try:
            import coverage
            assert True
        except ImportError:
            pytest.fail("Coverage module not installed")
    
    def test_mock_utilities_available(self):
        """Verify pytest-mock is available."""
        try:
            import pytest_mock
            assert True
        except ImportError:
            pytest.fail("pytest-mock not installed")