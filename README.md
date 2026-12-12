# Onboard Doctor

**English** · [简体中文](README.zh-CN.md)

Onboard Doctor is a read-only onboarding diagnostic for small Python repositories. It helps a first-time contributor answer four questions quickly.

- Can I understand how to start?
- Can I identify the Python project metadata?
- Can I find the test and CI entry points?
- Do the local documentation links work?

The `0.1` release checks repository documents, Python metadata, tests, GitHub Actions workflows, relative Markdown links, and common secret-like filenames. It does not install dependencies, execute project code, access the network, or modify the inspected repository.

## Run it

```powershell
python -m pip install -e .
onboard-doctor .
onboard-doctor . --format markdown --output onboard-report.md
onboard-doctor . --format json --strict
```

The command exits with code `0` when there are no errors. It exits with code `1` when an error is found, or when `--strict` turns a warning into a failure. It exits with code `2` for an invalid path or command-line error.

## Check ids

Use `--checks` to run a subset.

```text
repository, docs, metadata, tests, ci, links, sensitive-files
```

For example, `onboard-doctor . --checks docs,links` checks only contributor-facing documents and their relative links.

## GitHub Action

The repository includes `action.yml` for a local composite action. A consuming repository can run the checker from a checkout after copying or referencing this repository.

## Development

```powershell
python -m pip install -e ".[test]"
python -m pytest
```

Contributions are welcome through focused issues and pull requests. See [CONTRIBUTING.md](CONTRIBUTING.md).
