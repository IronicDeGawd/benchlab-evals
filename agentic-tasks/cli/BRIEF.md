<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
`repo/` contains `ledgerctl`, a half-built command-line tool (`python -m ledgerctl FILE COMMAND [ARGS]`) that reports on a plain-text ledger file. `repo/SPEC.md` is the full specification: file format, output formats, the commands `balance`, `register` and `check`, the error messages, and the exit codes. Only part of it is implemented; the places that still need work are marked `TODO` in the code.

Finish the tool so it behaves exactly as SPEC.md says (that includes: an indented line that follows a blank line is an `unexpected line` error, and `check` always prints the plural word `transactions`, even for one), including every error message, edge case and exit code the spec states. Output formats are exact (spacing, widths, ordering). Standard library only; do not rename the package or change the command line shape.

You can check your work by running the tool on ledger files you write yourself, and with `python -m unittest discover -s tests -v` inside `repo/`; the existing tests must keep passing. Adding your own tests is welcome.
