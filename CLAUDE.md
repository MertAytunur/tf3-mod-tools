# Tag Force 3 mod – project rules

Personal mod of Yu-Gi-Oh! GX Tag Force 3 (PSP, ULES01183) for PPSSPP. The original ISO in `D:\PSP\` is never modified.

1. **Changelog.** After every change to decks, tools or game files, add an entry to `CHANGELOG.md` (newest first, dated):
   what changed, why (quote the owner's request), and whether it was tested.
2. **Binary documentation.** Every finding about the game's code or data (addresses, structures, file formats, opcodes,
   limits, crash causes) is written into `research/binary_notes.md` in the same session, in the matching section, with
   its status (confirmed / read / guess). Update or delete entries that turn out to be wrong, and keep the
   "Open questions" list current. The changelog records when and why; the notes record what is where.
   Read `research/binary_notes.md` before starting any reverse-engineering or patching work.
3. **Two ISOs.** `TF3_mod_stable.iso` (`python tools\build.py`, black-and-white icon) only gets changes the owner has
   confirmed in play. New or risky changes go to `TF3_mod_test.iso` (`--test`, purple/amber icon) first.
4. **Memory limit.** Anything that makes a RAM-resident game file bigger (story script above all) must be tested by the
   owner on a story-ending duel with a save before it goes to stable. See section 2 of the binary notes.
5. **Owner's decks.** Decks 000–011 are the owner's own; never auto-edit them.
6. **Git.** Commit only when asked, and push to `origin` (public: github.com/MertAytunur/tf3-mod-tools) after every commit
   (owner, 2026-12-09: "push every time you commit"). The repo is public: check new files for personal data before committing. No git identity is configured: use
   `-c user.name="TF3 mod" -c user.email="tf3mod@localhost"`.
7. **Shell.** Use `python -I`. In Git Bash, write multi-line Python that contains backslashes through the Write tool or a
   raw string; heredocs have mangled `\n`, `\r` and `\d` several times.
