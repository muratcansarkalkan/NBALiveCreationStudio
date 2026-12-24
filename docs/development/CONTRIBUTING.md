# Contributing

Contributions to this project are licensed GPL-3.0-only. Keep the SPDX header on Python source and preserve dependency notices.

Keep schema/DBF logic independent of Qt. Preserve physical records and all unedited bytes. Add a regression case when a change can affect serialization, IDs or paired player/appearance transactions. Use the retained C++ core as a migration reference; do not infer that a formula is engine-verified solely because the two ports agree.

Keep calculation code, roster operations and UI code in their respective modules. Do not add original game data to tests or package archives; use synthetic fixtures.

Run `python -m unittest discover -s tests -v` before submitting changes. The optional native comparison is described in [tests/README.md](../../tests/README.md).
