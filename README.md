# promptdiff

Prompt revisions drift. A line that said "must return JSON" quietly turns into
"return JSON when possible", and nobody notices until the model starts
answering in prose. This tool diffs two prompt files line by line, normalises
the noise, and calls out dropped constraints.

## what it does

- normalises each line before comparing: bullet markers, whitespace runs and
  trailing punctuation are ignored, case is folded
- reports added and removed lines with the line number from each side
- flags removed lines that read like constraints (must, never, always, do not,
  required, only, at most, at least, cannot, shall)
- stores every revision and comparison in a local sqlite file so a prompt can
  be tracked across runs
- exit codes: 0 identical, 1 changed, 2 changed with a constraint dropped

## usage

```
python -m promptdiff.cli diff prompts/v1.md prompts/v2.md
python -m promptdiff.cli --db runs.db save agent prompts/v2.md
python -m promptdiff.cli --db runs.db log
```

Sample output:

```
- 12: You must answer with a JSON object only.
+ 12: Prefer a JSON object when the answer is short.
! dropped constraint at line 12
```

## caveats

- comparison is line based, so rewrapping a paragraph shows up as a change
- the constraint list is a plain keyword match, not a parser
- sqlite is the only store; the diff subcommand can emit `--json` but there is
  no history export yet

## tests

```
python -m unittest discover -s tests -v
```
