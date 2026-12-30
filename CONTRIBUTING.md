# Contributing

Use Python 3.12 or newer and Git. Run `python -m unittest -v` from this
directory. Tests create disposable synthetic projects and call the public CLI.
CI runs the same suite on Windows and Linux.

For a new language or filter, add an example that should count and one that
should be skipped. Check both current and historical totals. Keep output
anonymous and document schema changes. Use invented fixtures only. Include
the test result and platform in your pull request.
