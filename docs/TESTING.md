# Testing Guide

This document provides comprehensive information about testing the Expert Interviewers system.

## Table of Contents

- [Overview](#overview)
- [Test Structure](#test-structure)
- [Running Tests](#running-tests)
- [Test Categories](#test-categories)
- [Writing Tests](#writing-tests)
- [Coverage](#coverage)
- [CI/CD Integration](#cicd-integration)
- [Troubleshooting](#troubleshooting)

## Overview

The Expert Interviewers project uses **pytest** as its testing framework, with comprehensive test coverage across all layers:

- **Unit Tests**: Individual component testing
- **Integration Tests**: Multi-component interaction testing
- **API Tests**: RESTful endpoint testing
- **Performance Tests**: Load and concurrency testing

**Test Philosophy**:
- All tests run without requiring real API keys (using mocks by default)
- Integration tests with real APIs are marked with `@pytest.mark.requires_api_keys` and skipped in CI
- Fast execution for rapid development feedback
- High code coverage target: 80%+

## Test Structure

```
tests/
├── conftest.py                 # Shared fixtures and configuration
├── __init__.py
│
├── voice_engine/               # Voice engine tests
│   ├── test_stt.py            # Speech-to-Text tests
│   └── test_tts.py            # Text-to-Speech tests
│
├── intelligence/               # Intelligence layer tests
│   ├── test_llm_provider.py   # LLM provider tests
│   ├── test_response_analyzer.py
│   ├── test_follow_up_generator.py (TODO)
│   ├── test_advanced_nlu.py (TODO)
│   └── test_cross_interview_analyzer.py (TODO)
│
├── models/                     # Data model tests
│   ├── test_interview.py      # Interview models
│   ├── test_call_guide.py (TODO)
│   └── test_analytics.py (TODO)
│
├── monitoring/                 # Monitoring system tests
│   └── test_quality_monitor.py
│
├── orchestration/              # Orchestration layer tests (TODO)
│   ├── test_interview_orchestrator.py
│   └── test_conversation_state.py
│
├── integration/                # Integration tests
│   └── test_interview_flow.py
│
└── api/                        # API endpoint tests
    └── test_health.py
```

## Running Tests

### Basic Test Execution

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/voice_engine/test_stt.py

# Run specific test class
pytest tests/voice_engine/test_stt.py::TestMockSTT

# Run specific test function
pytest tests/voice_engine/test_stt.py::TestMockSTT::test_mock_transcribe_stream
```

### Running Tests by Category

Tests are organized using pytest markers:

```bash
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Run only API tests
pytest -m api

# Run fast tests only (exclude slow tests)
pytest -m "not slow"

# Run all except tests requiring API keys
pytest -m "not requires_api_keys"
```

### Parallel Test Execution

For faster execution, run tests in parallel using pytest-xdist:

```bash
# Install pytest-xdist
pip install pytest-xdist

# Run tests in parallel (auto-detect CPU cores)
pytest -n auto

# Run tests using 4 processes
pytest -n 4
```

## Test Categories

### Unit Tests (`@pytest.mark.unit`)

Test individual components in isolation.

**Examples**:
- Voice engine providers (STT, TTS)
- LLM providers
- Data models
- Response analyzers

**Running**:
```bash
pytest -m unit
```

### Integration Tests (`@pytest.mark.integration`)

Test multiple components working together.

**Examples**:
- Complete interview flow
- STT → LLM → TTS pipeline
- Cross-component data flow

**Running**:
```bash
pytest -m integration
```

### API Tests (`@pytest.mark.api`)

Test RESTful API endpoints.

**Note**: Many API tests are currently skipped as they require a running FastAPI server.

**Running**:
```bash
pytest -m api
```

### Slow Tests (`@pytest.mark.slow`)

Tests that take longer to execute (>1 second).

**Running**:
```bash
# Run only slow tests
pytest -m slow

# Skip slow tests for quick feedback
pytest -m "not slow"
```

### Tests Requiring API Keys (`@pytest.mark.requires_api_keys`)

Tests that require real API credentials (Deepgram, ElevenLabs, Anthropic).

These tests are **automatically skipped** in CI and when API keys are not available.

**Running with real APIs**:
```bash
# Set environment variables
export DEEPGRAM_API_KEY=your_key
export ELEVENLABS_API_KEY=your_key
export ELEVENLABS_VOICE_ID=your_voice_id
export ANTHROPIC_API_KEY=your_key

# Run tests requiring API keys
pytest -m requires_api_keys
```

## Writing Tests

### Basic Test Structure

```python
import pytest
from unittest.mock import AsyncMock, MagicMock

class TestMyComponent:
    """Test MyComponent class"""

    @pytest.fixture
    def my_component(self):
        """Create component instance for testing"""
        return MyComponent()

    def test_basic_functionality(self, my_component):
        """Test basic component functionality"""
        result = my_component.do_something()
        assert result == expected_value

    @pytest.mark.asyncio
    async def test_async_functionality(self, my_component):
        """Test async component functionality"""
        result = await my_component.do_async_something()
        assert result is not None
```

### Using Shared Fixtures

Shared fixtures are available in `tests/conftest.py`:

```python
def test_with_shared_fixtures(
    sample_call_guide,
    sample_interview,
    mock_llm_provider,
    mock_stt_provider,
    mock_tts_provider,
):
    """Test using shared fixtures"""
    # Use pre-configured mocks and test data
    assert sample_call_guide.call_guide_id
    assert sample_interview.status == InterviewStatus.SCHEDULED
```

### Mocking External Services

```python
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_with_mock():
    """Test with mocked external service"""
    with patch('src.voice_engine.stt.Deepgram') as mock_deepgram:
        mock_client = MagicMock()
        mock_deepgram.return_value = mock_client
        mock_client.transcription.prerecorded = AsyncMock(
            return_value={"results": {...}}
        )

        # Test code here
        stt = DeepgramSTT(api_key="test_key")
        result = await stt.transcribe_file("test.wav")
        assert result.text
```

### Testing Error Handling

```python
@pytest.mark.asyncio
async def test_error_handling():
    """Test component error handling"""
    component = MyComponent()

    with pytest.raises(ValueError, match="Invalid input"):
        await component.process(invalid_input)
```

## Coverage

### Generating Coverage Reports

Coverage is automatically tracked when running tests with the configuration in `pytest.ini`.

```bash
# Run tests with coverage (HTML report)
pytest --cov=src --cov-report=html

# Run tests with coverage (terminal report)
pytest --cov=src --cov-report=term-missing

# View HTML coverage report
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

### Coverage Configuration

Coverage is configured in `pytest.ini`:

```ini
addopts =
    --cov=src
    --cov-report=html
    --cov-report=term-missing
    --cov-branch
    --cov-fail-under=80
```

**Coverage Targets**:
- Overall: 80%+
- Critical modules (voice engine, intelligence): 90%+
- Models: 95%+

### Checking Coverage

```bash
# Run tests and fail if coverage is below 80%
pytest --cov-fail-under=80

# Generate coverage report and view missing lines
pytest --cov=src --cov-report=term-missing
```

## CI/CD Integration

### GitHub Actions

Tests automatically run in CI on:
- Push to main branch
- Pull requests
- Scheduled nightly builds

**Example workflow** (`.github/workflows/test.yml`):

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.9'

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt

      - name: Run tests
        run: |
          pytest -v --cov=src --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
```

### Pre-commit Hooks

Run tests before committing (optional):

```bash
# Install pre-commit
pip install pre-commit

# Set up git hooks
cat > .git/hooks/pre-commit << EOF
#!/bin/bash
pytest -m "not slow and not requires_api_keys" --cov=src --cov-fail-under=80
EOF

chmod +x .git/hooks/pre-commit
```

## Troubleshooting

### Common Issues

#### 1. Import Errors

**Problem**: `ModuleNotFoundError: No module named 'src'`

**Solution**:
```bash
# Ensure you're in the project root
cd /path/to/expert-interviewers

# Install package in editable mode
pip install -e .

# Or set PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
```

#### 2. Async Test Failures

**Problem**: `RuntimeError: Event loop is closed`

**Solution**: Ensure `pytest-asyncio` is installed and configured:
```bash
pip install pytest-asyncio
```

Check `pytest.ini` has:
```ini
asyncio_mode = auto
```

#### 3. Fixture Not Found

**Problem**: `fixture 'my_fixture' not found`

**Solution**:
- Check fixture is defined in `conftest.py` or the test file
- Ensure fixture name matches exactly (case-sensitive)
- Check fixture scope matches test requirements

#### 4. Tests Pass Locally but Fail in CI

**Problem**: Tests work on your machine but fail in CI

**Common causes**:
- Missing dependencies in `requirements.txt`
- Environment-specific behavior
- Timing issues in async code
- File path differences (Windows vs Linux)

**Solution**:
```bash
# Test in clean environment locally
python -m venv test_venv
source test_venv/bin/activate
pip install -r requirements.txt
pytest
```

#### 5. Slow Test Execution

**Problem**: Tests take too long to run

**Solution**:
```bash
# Run tests in parallel
pytest -n auto

# Skip slow tests during development
pytest -m "not slow"

# Profile slow tests
pytest --durations=10
```

### Getting Help

If you encounter issues:

1. Check test output carefully for error messages
2. Run with verbose mode: `pytest -vv`
3. Run single failing test in isolation
4. Check `tests/conftest.py` for fixture definitions
5. Review test markers and skip conditions

## Best Practices

1. **Keep tests isolated**: Each test should be independent
2. **Use descriptive names**: Test names should clearly indicate what they test
3. **Mock external dependencies**: Don't make real API calls in unit tests
4. **Test edge cases**: Include tests for error conditions and boundary cases
5. **Keep tests fast**: Unit tests should run in milliseconds
6. **Use fixtures**: Reuse test data with fixtures
7. **Document complex tests**: Add docstrings explaining test purpose
8. **Assert meaningfully**: Use specific assertions with clear failure messages

## Test Metrics

Current test metrics:

| Category | Tests | Coverage |
|----------|-------|----------|
| Voice Engine | 40+ | 90%+ |
| Intelligence Layer | 50+ | 85%+ |
| Models | 30+ | 95%+ |
| Monitoring | 25+ | 85%+ |
| Integration | 15+ | N/A |
| API | 10+ | TBD |
| **Total** | **170+** | **85%+** |

## Next Steps

- [ ] Add tests for remaining intelligence modules (follow_up_generator, advanced_nlu, cross_interview_analyzer)
- [ ] Add tests for orchestration layer
- [ ] Implement full API tests with test client
- [ ] Add performance benchmarking tests
- [ ] Set up mutation testing
- [ ] Add property-based testing with Hypothesis

---

**Happy Testing!** 🧪✨
