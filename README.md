# wordfreq-cli

Count word frequencies across text files and print the top N. Only the
Python standard library is used, and the output is deterministic: rows
sort by descending count, with ties falling back to the position of the
first occurrence in the input order.

Source: https://github.com/nuk25092005/wordfreq-cli

## Quick start

```console
$ python -m pip install -e .
$ wordfreq notes/a.txt notes/b.txt --top 3
     4  the
     2  corpus
     2  token
3 unique words, 8 tokens from 2 file(s)
```

The summary line goes to stderr, so redirecting stdout leaves a clean
table. The package has no runtime dependencies beyond the standard
library.

## Options

| Flag | Default | Meaning |
| --- | --- | --- |
| `FILE ...` | required | Input files; shell-style globs are expanded and sorted |
| `--top N` | `20` | Rows to print; `0` prints the whole table |
| `--min-length N` | `1` | Skip tokens shorter than N characters |
| `--json` | off | Emit a JSON document instead of the aligned table |
| `--quiet` | off | Suppress the summary line on stderr |

Tokenisation is case-insensitive and keeps internal apostrophes, so
`Don't` and `don't` count as one token. An unmatched glob, a path that
is not a regular file, or a negative bound stops the run with exit code
2 and a message on stderr.

## Worked example

`notes/a.txt` holds `the token the corpus` and `notes/b.txt` holds
`the corpus token the`.

```console
$ wordfreq 'notes/*.txt' --top 3
     4  the
     2  corpus
     2  token
3 unique words, 8 tokens from 2 file(s)
```

`corpus` and `token` tie at two occurrences. `corpus` is first seen in
`notes/a.txt`, so it is printed first.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Table or JSON written to stdout |
| `2` | Unmatched glob, missing file, or invalid bound |

## Tests

```console
$ python -m unittest discover -s tests -t .
```
