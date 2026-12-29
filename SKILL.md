---
name: induct-names
description: Recursively scans one or more directories, correlates each file's name, location, and content, and induces a two-tier filename/placement rule-set (abstract general conventions plus concrete per-recurring-case rules) as two Markdown tables — printed in chat and saved to a versioned result file. Invoke as /induct-names followed by a directory, a list file, or several directories one per line, optionally --output <path>. Version v0.4.0.
argument-hint: "<directory | list-file | one directory per line> [--output <path>]"
disable-model-invocation: true
allowed-tools: Read, Write, Glob, Bash, PowerShell
---

# Filename Pattern Inductor (v0.4.0)

Reverse-engineers a filename/placement rule-set from an existing, already-organized
collection of files: point it at one or more folders and it infers "content like
*this* tends to end up named/placed like *that*." The output is a two-tier rule-set —
a handful of abstract conventions plus many concrete per-recurring-case rules — meant
to feed a *different* skill that suggests names/locations for *new* files.

## Step zero: the briefing

Before anything else, show the user `${CLAUDE_SKILL_DIR}/references/briefing.md`, translated
into their language. Verbatim in substance, not in wording: same sections, same brevity, nothing
added, and **the tables stay tables**.

Open it with one line naming the version: "Filename Pattern Inductor vX.Y.Z", the version from
the heading of this file.

Then continue immediately. **Do not wait for a reply**: it is a signpost, not a question. Do not
repeat it on a second run in the same conversation; once is orientation, twice is noise.

## Setup (once per machine)

Requires `python` on `PATH` (stdlib only — nothing to install).

## Arguments

The invocation text, verbatim:

```
$ARGUMENTS
```

If it contains `--output`, split there: everything before it is the **input spec**,
everything after it is the output path override (trim surrounding whitespace/quotes;
expand a leading `~`). If `--output` is absent, the entire text is the input spec.

## Input spec

Trim the input spec of surrounding whitespace, then resolve it into a list of
absolute scan-root directories. Line breaks are the only separator: never split a
line at spaces, because Windows paths routinely contain them (this very repo's own
path is a live example).

- **Several non-empty lines** → each non-empty line that doesn't start with `#` is
  one directory path (trim whitespace and surrounding quotes, expand a leading `~`).
  These are the scan roots.
- **One line naming an existing directory** → that is the one scan root.
- **One line naming an existing file** → read it as UTF-8 text and apply the
  several-lines rule above to its content. Useful for a list kept between runs.
- **Anything that doesn't resolve** (typo, a relative path that doesn't resolve from
  the session's cwd, a listed line that is not an existing directory, several paths
  that arrived on one line) → do not guess. State what you tried to resolve and ask
  the user for the correct path(s).

Resolve every scan root to an absolute path. If one scan root is a subdirectory of
another, keep only the outermost and say so.

## Paths across shells

On Windows, Git Bash spells `C:\Users` as `/c/Users` and WSL as `/mnt/c/Users`. A native
Windows program (Python included) reads both as a path on the *current* drive (`D:\c\Users`),
and an unquoted backslash path passed through Git Bash loses its separators (a file named
`C:Users...` in the cwd). Both have created stray files and folders in real runs. So, for
every path this skill writes to or passes on:

- Write it absolute, with its drive letter and forward slashes: `C:/Users/...`. This one
  form means the same thing to the `Write` tool, Git Bash, PowerShell and Python. Never
  convert it to `/c/...` or `/mnt/c/...`.
- Quote it in every shell command.
- Write intermediate files only with the `Write` tool or the scripts under `scripts/` —
  never with a shell redirect, a heredoc that creates a file, or ad-hoc Python. The
  scripts normalize `/c/...` and `/mnt/c/...` and reject a rooted path without a drive.
- Never write into the session cwd or a scan root.

## Guardrails (before reading any file content)

1. Enumerate every file under each scan root recursively (`Glob` — files only,
   directories excluded from the result). Exclude `.git`, `node_modules`,
   `__pycache__`, `.venv`, `venv`, `dist`, `build`, and other conventionally
   generated/vendored directories — unless a scan root points *directly inside* one
   of these (the user explicitly asked for it).
2. If the total file count exceeds **200**, report the count (overall and per scan
   root) and ask the user whether to proceed, narrow the input, or cap it. Do not
   read content until they answer. There is no upper limit: if the user confirms,
   process the full set, however large it is — never refuse or silently reduce it.
3. For each remaining file, skip content reads — classify by name/extension/location
   only — for common binary/media extensions (images, audio, video, archives,
   executables, fonts) and for anything above roughly 2 MB. Note in the final output
   which files were classified this way, since those rows rest on weaker evidence.

## Procedure

1. Resolve the input spec and the guardrails above.
2. Read content for every remaining file (the `Read` tool's own handling of PDFs,
   notebooks, and large text files is fine — don't fight it). If there are more than
   ~40 such files, batch them (~20–40 per batch) and delegate each batch to a
   parallel subagent (this session's Task/Agent-style subagent-dispatch tool, if
   available — otherwise fall back to reading them yourself in batches), instructing
   each to produce a compact structured summary per file: one JSON object per line
   with `path` (relative), `ext`, `gist` (a short one-line content gist) and
   `entities` (recognizable dates, vendor/sender name, document type,
   invoice/reference numbers, category). Never have a subagent return full raw file
   content back to you.

   Before dispatching, fix **one results directory** yourself: `results/` under this
   session's scratchpad directory if the environment names one, otherwise under the
   OS temp directory — absolute, in `C:/...` form (see "Paths across shells"). Give
   every subagent that exact string verbatim plus its batch number, and tell it to
   save its lines with

   ```
   python "${CLAUDE_SKILL_DIR}/scripts/write_batch_result.py" --results-dir "<results dir>" --batch <N>
   ```

   piping the JSONL to it on stdin, and to return only the path the script prints.
   Do not let a subagent choose, convert or invent a path, and do not let it write
   the file any other way. Then read the `r<NNN>.jsonl` files back with `Read`. **Do not use the `Workflow` tool** for
   this — it requires the end user's own explicit per-session opt-in and must never
   be invoked automatically from inside a skill.
3. Using filename, folder location, and content summary *together* — the correlation
   between them is the actual signal, not any one alone — group files into recurring
   patterns:
   - **Folder locations first**: before writing any rule, look for folders that move
     between places (see "Folder locations" below). Files from all places of such a
     folder count together as examples of the same rule.
   - **Abstract rules**: a small number (aim for 3–8) of overarching conventions most
     or all files share to some degree — e.g. a date-prefix format, a language, a
     casing style, a top-level category-folder scheme.
   - **Concrete/case-based rules**: one row per distinct, recurring content "case" (a
     specific type/category/source of file). Promote a pattern to a concrete rule
     only once you have **at least 2** consistent example files following it — a
     single example is noise, not a rule.
   - Write `THEN target path` and `THEN target filename` as **templates using
     placeholder tokens** (e.g. `<Vendor>`, `<YYYY-MM-DD>`, `<InvoiceNumber>`,
     `<Category>`), not literal paths copied from one scan root — the goal is a
     reusable pattern a downstream skill can apply to *new* files, not a transcript
     of what you found. State this convention once in the output preamble rather
     than repeating it per row.
4. Render exactly two Markdown tables, each with columns `IF`, `THEN target path`,
   `THEN target filename` (no other columns — see "Output format" below). Precede
   them with a short preamble: scan roots used, total files found, how many were read
   for content vs. classified by name/extension only, and a one-line reminder that
   target paths/filenames are templates. If step 3 found folder groups, the preamble
   also carries their `Folder locations` lines. Print all of this in the chat response.
5. Resolve the result file target:
   - `--output <path>` given, and `<path>` resolves to an existing directory → target
     is `<path>\<default filename>` (below).
   - `--output <path>` given, and `<path>` does not resolve to an existing directory
     → `<path>` itself is the full target file path (append `.md` if it has none).
   - No `--output` → target is
     `<session-cwd>\<YYYYMMDD-hhmmss>_filename naming rules_v01.md` (capture the
     timestamp once, at the start of this step, in local `YYYYMMDD-hhmmss` format).

   Because the default filename embeds a fresh timestamp every run, its `_vNN` will
   almost always resolve to `_v01` — the archiving/versioning machinery below only
   meaningfully accumulates versions when `--output` names a **stable** path across
   repeated runs (the realistic "keep the rule-set current" workflow). This is
   expected, not a bug — say so if the user seems to expect otherwise.
6. Write the rendered preamble + two tables with the `Write` tool to a temporary file
   in the session's scratchpad or the OS temp directory, in `C:/...` form (never
   inside a scanned directory — this skill runs against arbitrary
   folders once installed and cannot assume write access or a scratch convention
   there).
7. Run:
   ```
   python "${CLAUDE_SKILL_DIR}/scripts/save_versioned_result.py" --target "<resolved target path>" --content-file "<temp file path>"
   ```
   This archives any prior version of that exact target and writes the new one; it
   prints the final saved path to stdout — read that back rather than re-deriving it
   yourself. It first checks the `Folder locations` lines; on an error it saves nothing
   and names the line and the problem. Correct the temporary file and run it again;
   never drop the line just to get past the check.
8. Report back to the user: the final saved path, and the preamble summary (scan
   roots, file counts). The two tables were already shown in step 4 — no need to
   repeat them in full again, just confirm they were saved.
   **Name the version** in this report, the second and last time in the run:
   "Filename Pattern Inductor vX.Y.Z", the version from the heading of this file.

## Folder locations

Some folders move as a whole, typically year folders that the user puts into an archive
some day. Only the user decides when, so no rule may depend on it. The rule file lists
the places such a folder can have, and the downstream skill takes the one that exists.

**Detect.** From the enumerated paths, look for a group where all of this holds:

- Folders of the same kind (same name pattern, e.g. four-digit years) stand in two or
  more places below one common root. The places may come from different scan roots.
- One place is the other plus an intermediate folder (`Archiv`, `Archive`, `old`, …):
  `<Root>/<YYYY>/` and `<Root>/Archive/<YYYY>/`.
- The folders have a similar substructure in both places.
- Each place holds **at least 2** such folders. Fewer is not a group.

**Do not guess.** If it is unclear whether both places hold the same kind of folder at
different times (the substructures differ noticeably, or the same folder name exists in
both places), show the user the paths and ask before writing rules. No group → no line.

**Write rules for the first place only.** The first path of the line is the one the
rules use; it also applies to a folder that exists nowhere yet, such as a new year.
Normally that is the place without the intermediate folder. The `THEN target path` of
every rule for these folders starts with exactly that path. No second rule for the
archive, no path alternatives, no year limits in `IF` or `THEN`.

**Format of the line**, one per group, in the preamble before `## Abstract rules`:

- The label `**Folder locations:**` is fixed and English, whatever language the rest of
  the file has.
- At least two paths, comma-separated, each in its own backticks, nothing else after them.
- Every path starts with a root placeholder (`<Name>`, letters and digits only), never
  with a real drive path. Name in the preamble which real folder the root stands for.
- All paths of a line contain the same placeholders.
- A placeholder made only of `Y`, `M`, `D` (`<YYYY>`) matches exactly that many digits;
  any other matches one folder name.

## Output format

```
<preamble>
- **Folder locations:** `<Root>/<YYYY>/`, `<Root>/Archive/<YYYY>/`

## Abstract rules

| IF | THEN target path | THEN target filename |
|---|---|---|
| ... | ... | ... |

## Concrete / case-based rules

| IF | THEN target path | THEN target filename |
|---|---|---|
| ... | ... | ... |
```

No `confidence` column and no merged single table — always these two separate
sections, in this order. The `Folder locations` line appears once per folder group and
is omitted when there is none.

Example with a folder group (all names invented):

```
- `<ClubRoot>` stands for `X:/Example Club`.
- **Folder locations:** `<ClubRoot>/<YYYY>/`, `<ClubRoot>/Archive/<YYYY>/`

## Abstract rules

| IF | THEN target path | THEN target filename |
|---|---|---|
| Any document that belongs to one year | `<ClubRoot>/<YYYY>/<Category>/` | `<YYYY-MM-DD>_<short-description>.<ext>` |

## Concrete / case-based rules

| IF | THEN target path | THEN target filename |
|---|---|---|
| Minutes of a board meeting (5 matching files) | `<ClubRoot>/<YYYY>/Minutes/` | `<YYYY-MM-DD>_Board-Minutes.pdf` |
```

## Example rules (illustrates expected granularity — not literal output)

### Abstract rules

| IF | THEN target path | THEN target filename |
|---|---|---|
| Any file whose content names a clear category and date | `<Category>/<YYYY>/` | `<YYYY-MM-DD>_<short-description>.<ext>` |
| Filename already contains a recognizable reference/invoice number | (same target path convention as the matching concrete rule) | append `_<ReferenceNumber>` before the extension |

### Concrete / case-based rules

| IF | THEN target path | THEN target filename |
|---|---|---|
| PDF content mentions a specific recurring vendor plus an invoice number (3 matching files) | `finance/invoices/<Vendor>/<YYYY>/` | `<Vendor>_Invoice_<InvoiceNumber>.pdf` |
| Markdown file is meeting notes (has a date heading and attendee list) (4 matching files) | `notes/meetings/` | `<YYYY-MM-DD>_<topic-slug>.md` |

## Files

- `SKILL.md` — this file.
- `scripts/save_versioned_result.py` — deterministic archive+version+write helper;
  see its own docstring for the algorithm. Do not replicate its logic by hand in
  step 7 above — always call it.
- `scripts/test_save_versioned_result.py` — its test suite.
- `scripts/write_batch_result.py` — writes one subagent's JSONL batch result to
  `<results dir>/r<NNN>.jsonl` (step 2); validates lines, never overwrites.
- `scripts/folder_locations.py` — format check for the `Folder locations` lines; called
  by `save_versioned_result.py` in step 7, also runnable on a file by itself.
- `scripts/paths.py` — shared path normalization: maps `/c/...` and `/mnt/c/...` to
  their drive, rejects rooted paths without a drive. The scripts above use it.
- `README.md` — human-facing usage guide + installation notes.
