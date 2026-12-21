# ledgerctl spec

`python -m ledgerctl FILE COMMAND [ARGS]`: reads a plain-text ledger file and reports on it.

## File format

    ; a comment line (ignored anywhere)
    2024-01-05 Groceries
        expenses:food        45.20
        assets:cash         -45.20

- A **transaction** starts with a header line at column 0: `DATE DESCRIPTION`. DATE must be a real calendar date written `YYYY-MM-DD`. The description is the rest of the line, stripped; it may be empty.
- Posting lines follow, indented by at least one space or tab: `ACCOUNT` then, optionally, `AMOUNT`. ACCOUNT and AMOUNT are separated by a tab or by two or more spaces, so an account name may contain single spaces (`expenses:eating out`). If there is no such separator the whole text is the account name and the posting has no amount.
- AMOUNT is an optional sign (`+` or `-`), digits, and optionally a `.` followed by one or two digits (`5`, `5.2`, `-45.20`). Anything else is a bad amount. Amounts are exact: work in whole cents.
- A blank line ends the transaction. Comment lines do not end it.
- At most one posting per transaction may omit its amount; it gets the amount that makes the transaction sum to zero.

## Output formats

- Money is printed as `-?W.CC`: integer part with no thousands separators, always two decimals, `-` only for negatives (`0.00`, `-45.20`, `1234.50`).
- Account order (where sorted) is plain string order of the account name.
- Account matching with a PREFIX or ACCOUNT argument: an account matches when it equals the argument or starts with the argument followed by `:`. (`assets` matches `assets` and `assets:cash`, not `assetsx`.)

## Commands

### `balance [PREFIX] [--all] [--from DATE] [--to DATE]`
Sum postings per account over the matching transactions (`--from` and `--to` are inclusive transaction dates, `YYYY-MM-DD`; PREFIX restricts to matching accounts). Print one line per account, sorted by account:

    {amount:>12}  {account}

then a line of 12 dashes, then the total of the printed accounts as `{total:>12}`. Accounts whose total is zero are left out unless `--all` is given. If nothing is left to print, print nothing at all (no dashes, no total).

### `register ACCOUNT [--from DATE] [--to DATE]`
One line per posting whose account matches ACCOUNT, in the order of transaction date (transactions with the same date keep their file order, postings keep their order within a transaction), with a running total of the amounts printed so far (starting at zero):

    {date}  {description:<20.20}  {amount:>10}  {running:>10}

The description is cut at 20 characters and padded to 20. No matching postings: print nothing.

### `check`
Validates the whole file. On success prints `ok: N transactions` (N counts valid transactions; always the word `transactions`) and exits 0.

## Errors

Every command validates the file first. Each problem is reported on stderr as `FILE:LINE: MESSAGE` (FILE exactly as given on the command line, LINE 1-based), one per line in line order, nothing is written to stdout, and the exit code is 1. All problems are reported, not just the first. Messages:

| situation | LINE | MESSAGE |
|---|---|---|
| header whose first word is not a valid `YYYY-MM-DD` calendar date (the rest of that transaction's indented lines are skipped silently) | the header | `invalid date 'WORD'` |
| indented line outside any transaction (before the first header, or after a blank line) | that line | `unexpected line` |
| posting with an invalid amount (the transaction is dropped; other postings in it are still checked for bad amounts, nothing else is reported for it) | that posting | `bad amount 'TEXT'` |
| transaction with fewer than two postings | the header | `transaction has fewer than two postings` |
| two or more postings without an amount | the header | `more than one posting without amount` |
| amounts do not sum to zero | the header | `unbalanced transaction (off by X)` where X is the signed sum (`0.10`, `-0.10`) |

(`TEXT` is the amount text with surrounding whitespace removed; `WORD` is the first word of the header as written.) Invalid transactions are never included in any report.

## Exit codes

- 0: success
- 1: the file has problems (see Errors)
- 2: usage problem: wrong or missing arguments, unknown command, a bad `--from`/`--to` date (`error: bad date 'X'` on stderr; checked before the file is read), or an unreadable file (`error: cannot read FILE`).
