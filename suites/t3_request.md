Extend this todo CLI with the following features. All existing tests in tests/test_existing.py must keep passing, and old JSON files (without the new fields) must still load.

1. **Tags.** `add TITLE --tag work --tag home` (the option is repeatable; zero or more tags). Tags are stored on the task as a list of strings in insertion order, duplicates removed. Tasks loaded from old files have no tags (empty list). In `list` output, tags are appended after the due date as ` #work #home` (one space before each tag). Tasks without tags print exactly as before.
2. **Filters for `list`.** `--tag NAME` shows only tasks having that tag. `--status {open,done,all}` (default `all`) filters by completion. Both filters can be combined.
3. **Sorting for `list`.** `--sort {id,due}` (default `id`). With `due`, tasks that have a due date come first, in ascending due-date order (ties broken by id), followed by tasks without a due date ordered by id.
4. **`remove ID`.** Deletes the task and prints `removed ID`. Ids are never reused (the next added task still gets `next_id`). Unknown id: print `no task ID` to stderr and return exit code 1.
5. **`export --csv PATH`.** Writes all tasks (ordered by id) to a CSV file with header `id,title,done,due,tags`; `done` is `true`/`false`, `due` is ISO date or empty, `tags` are joined with `;`. Use the csv module so titles with commas/quotes are escaped correctly. Prints `exported N tasks` where N is the number of tasks written.

Keep the existing architecture (models / storage / cli). `main(argv, out)` must keep writing normal output to `out`.
