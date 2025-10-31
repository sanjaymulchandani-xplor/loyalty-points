# Contributing to Loyalty Engine

We love your input! We want to make contributing to Loyalty Engine as easy and transparent as possible, whether it's:

- Reporting a bug
- Discussing the current state of the code
- Submitting a fix
- Proposing new features
- Becoming a maintainer

## Development Process

We use GitHub to host code, to track issues and feature requests, as well as accept pull requests.

1. Fork the repo and create your branch from `main`.
2. If you've added code that should be tested, add tests.
3. If you've changed APIs, update the documentation.
4. Ensure the test suite passes.
5. Make sure your code lints.
6. Issue that pull request!

## Development Setup

```bash
# Clone your fork
git clone https://github.com/YOUR_USERNAME/loyalty-engine.git
cd loyalty-engine

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install in development mode with all dependencies
pip install -e .[dev]

# Install pre-commit hooks
pre-commit install

# Run tests to make sure everything works
pytest
```

## Coding Standards

### Code Style

We use several tools to maintain code quality:

- **Black** for code formatting
- **isort** for import sorting
- **flake8** for linting
- **mypy** for type checking

Run all checks with:
```bash
# Format code
black src/ tests/
isort src/ tests/

# Check linting
flake8 src/ tests/

# Check types
mypy src/
```

Or use pre-commit to run all checks:
```bash
pre-commit run --all-files
```

### Code Structure

- Keep functions and classes focused and small
- Use type hints for all public APIs
- Write docstrings for all public functions and classes
- Follow PEP 8 naming conventions

### Documentation

- Update README.md if you change functionality
- Add docstrings to all public methods
- Update type hints when changing function signatures
- Add examples for new features

## Testing

We aim for high test coverage. Please add tests for any new code.

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=loyalty_engine --cov-report=html

# Run specific test files
pytest tests/test_models.py

# Run tests by marker
pytest -m "not slow"  # Skip slow tests
pytest -m "django"    # Only Django tests
pytest -m "fastapi"   # Only FastAPI tests
```

### Writing Tests

- Write unit tests for all new functions and classes
- Use descriptive test names
- Test both success and failure cases
- Use fixtures from `conftest.py` when possible
- Mock external dependencies

Example test:
```python
def test_earn_points_success(self, loyalty_service, sample_customer):
    """Test successfully earning points."""
    loyalty_service.add_customer(sample_customer)
    
    transaction = loyalty_service.earn_points(
        customer_id=sample_customer.id,
        points=100,
        description="Test points"
    )
    
    assert transaction.points == 100
    assert sample_customer.points.current == 100
```

## Pull Request Process

1. **Create a branch**: Create a branch for your changes
   ```bash
   git checkout -b feature/my-new-feature
   ```

2. **Make changes**: Make your changes and commit them
   ```bash
   git add .
   git commit -m "Add new feature: description"
   ```

3. **Run tests**: Ensure all tests pass
   ```bash
   pytest
   pre-commit run --all-files
   ```

4. **Push changes**: Push to your fork
   ```bash
   git push origin feature/my-new-feature
   ```

5. **Create PR**: Open a pull request with:
   - Clear title and description
   - Reference any related issues
   - Include test results
   - Update documentation if needed

## Bug Reports

We use GitHub issues to track bugs. Report a bug by [opening a new issue](https://github.com/sanjaymulchandani-xplor/loyalty-engine/issues).

**Great Bug Reports** tend to have:

- A quick summary and/or background
- Steps to reproduce
  - Be specific!
  - Give sample code if you can
- What you expected would happen
- What actually happens
- Notes (possibly including why you think this might be happening, or stuff you tried that didn't work)

## Feature Requests

We love feature requests! Please open an issue with:

- Clear description of the feature
- Use cases and motivation
- Possible implementation approach
- Any alternatives you've considered

## Release Process

Releases are handled by maintainers:

1. Update version in `pyproject.toml`
2. Update `CHANGELOG.md`
3. Create a git tag
4. GitHub Actions builds and publishes to PyPI

## Framework Integration Guidelines

When adding support for new frameworks:

### Directory Structure
```
src/loyalty_engine/integrations/
├── __init__.py
├── django/
│   ├── __init__.py
│   ├── models.py      # ORM models
│   ├── admin.py       # Admin interface
│   ├── service.py     # Framework-specific service
│   └── management/    # Management commands
├── fastapi/
│   ├── __init__.py
│   ├── routers.py     # API routes
│   ├── schemas.py     # Pydantic models
│   └── dependencies.py
└── your_framework/
    └── ...
```

### Requirements
- Handle framework not being installed gracefully
- Provide clear error messages
- Include comprehensive tests
- Update documentation and examples
- Follow framework conventions

## Code of Conduct

### Our Pledge

We pledge to make participation in our project a harassment-free experience for everyone, regardless of age, body size, disability, ethnicity, gender identity and expression, level of experience, nationality, personal appearance, race, religion, or sexual identity and orientation.

### Our Standards

Examples of behavior that contributes to creating a positive environment include:

- Using welcoming and inclusive language
- Being respectful of differing viewpoints and experiences
- Gracefully accepting constructive criticism
- Focusing on what is best for the community
- Showing empathy towards other community members

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

## Questions?

Feel free to open an issue or discussion if you have any questions!
