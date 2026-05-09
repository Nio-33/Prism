# prism-action

A GitHub Action that scans a domain with [Prism](https://github.com/Oriverse/prism) on every PR and fails the workflow if the grade drops below your threshold.

## Usage

```yaml
# .github/workflows/prism.yml
name: Prism scan
on: [pull_request, push]

jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: oriverse/prism-action@v1
        with:
          domain: pathora.cc
          min-grade: A-
```

## Inputs

| Input             | Default                          | Description                                                                          |
|-------------------|----------------------------------|--------------------------------------------------------------------------------------|
| `domain`          | (required)                       | Domain to scan, e.g. `pathora.cc`.                                                   |
| `min-grade`       | `B`                              | Minimum acceptable grade. Workflow fails if below.                                   |
| `endpoint`        | `https://prism.oriverse.world`   | Override to point at a self-hosted Prism instance.                                   |
| `secret`          | (none)                           | Optional shared secret if your self-hosted instance requires it.                     |
| `timeout-seconds` | `180`                            | Max wait for the scan to complete.                                                   |

## Outputs

| Output     | Description                                  |
|------------|----------------------------------------------|
| `grade`    | The letter grade returned by Prism.          |
| `score`    | The overall numeric score (0-100).           |
| `scan-url` | Public URL of the full scan report.          |

## Building

```bash
npm install
npm run build  # produces dist/index.js, the actual entrypoint
```

`dist/` must be committed because GitHub Actions runs from the tag without npm install.
