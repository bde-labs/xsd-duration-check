An XML Schema duration is easy to mistype, and only one lexical expression matches the whole string.

![Checks](https://github.com/bde-labs/xsd-duration-check/actions/workflows/checks.yml/badge.svg)

Python 3.9+, zero dependencies, MIT.

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/xsd-duration-check xsd-duration-check samples/clean.txt
pipx install git+https://github.com/bde-labs/xsd-duration-check
python3 -B -m xsd_duration_check samples/clean.txt
```

```text
duration P1Y2M3DT4H5M6.7S
```

## What it checks

The tool checks one saved duration against the XSD 1.1 duration lexical expression. It accepts one optional final LF and reads at most 257 bytes; files of 257 bytes or more are rejected.

## Scope and non-goals

The tool does not normalize whitespace, compare durations, add them to dates, or check canonical forms and derived duration types. It does not read standard input or use the network.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` from the project directory with no network and no extra packages.
