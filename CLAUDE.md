@AGENTS.md

## Claude Code only

`.claude/settings.json` also blocks your file tools from these three folders,
and blocks any shell command that names `entregas`, `estudiantes` or
`final/`. It works only when this folder is the session's working directory.
If the session started in a folder above this one, stop and ask the TA to
open this folder itself.

Never ask for access to a folder outside this one (no `/add-dir`, no extra
working directories), and never read a path outside it with your own tools.
The two folders the TA may name for `--from` and `--con` (see the rules) go
to the tools as arguments only. If a step seems to need another folder, the
path is wrong: rebuild it from this folder's absolute path.
