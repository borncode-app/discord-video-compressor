# UI Language Rules (Stable)

These rules are stable and must not be relaxed by task-level prompts.

1. **All user-facing strings are English** — window titles, button labels, status messages, error dialogs, and file dialog titles. Use the wording in `docs/reference/ui-strings.md`.
2. **Console output is English** — warnings use the `[Warning]` prefix and errors use `ERR:`. Keep `OK:` for successful CLI runs.
3. **Keep identifiers and comments English** — variable names, function names, inline comments, and docstrings.
4. **When adding a new UI string** — add it to `docs/reference/ui-strings.md` with its source location and context.
5. **Output filenames** use English with the suffix `_compressed_9mb.mp4`.

The app previously shipped a Thai UI. The English UI is the current contract; do not reintroduce Thai strings without an explicit product decision.
