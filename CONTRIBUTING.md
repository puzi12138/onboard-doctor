# Contributing

Start with an issue that describes the repository shape, the contributor problem, and the expected report change. Small pull requests are easier to review.

## Development setup

```powershell
python -m pip install -e ".[test]"
python -m pytest
```

The checker is intentionally read-only. New checks should avoid running repository code, installing dependencies, reading secret contents, or making network requests.

## Pull requests

Include the motivation, the check behavior, tests, and an example of the resulting report. Keep user-facing messages actionable and stable enough for JSON consumers.
