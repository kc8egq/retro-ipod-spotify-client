# Testing Infrastructure

This project uses Poetry for dependency management and pytest for testing.

## Setup

1. Install Poetry if not already installed:
   ```bash
   curl -sSL https://install.python-poetry.org | python3 -
   ```

2. Install dependencies:
   ```bash
   poetry install
   ```

## Running Tests

You can run tests in several ways:

```bash
# Run all tests
poetry run pytest

# Run tests with verbose output
poetry run pytest -v

# Run only unit tests
poetry run pytest -m unit

# Run only integration tests
poetry run pytest -m integration

# Run tests for a specific file
poetry run pytest tests/test_specific.py

# Run tests with coverage report
poetry run pytest --cov

# Run tests without coverage
poetry run pytest --no-cov
```

## Test Structure

```
tests/
├── __init__.py
├── conftest.py          # Shared fixtures
├── unit/               # Unit tests
│   └── __init__.py
└── integration/        # Integration tests
    └── __init__.py
```

## Writing Tests

1. Place unit tests in `tests/unit/`
2. Place integration tests in `tests/integration/`
3. Use the fixtures defined in `conftest.py`
4. Mark tests appropriately:
   - `@pytest.mark.unit` for unit tests
   - `@pytest.mark.integration` for integration tests
   - `@pytest.mark.slow` for slow-running tests

## Coverage Reports

- Terminal coverage: Automatically shown after test runs
- HTML coverage: Open `htmlcov/index.html` in a browser
- XML coverage: Available at `coverage.xml` for CI integration

## Available Fixtures

- `temp_dir`: Creates a temporary directory
- `mock_redis_client`: Mock Redis client
- `mock_spotify_client`: Mock Spotify client
- `sample_config`: Sample configuration dict
- `mock_image`: Mock PIL Image object
- `mock_file_system`: Creates test file structure
- `capture_logs`: Captures log output during tests