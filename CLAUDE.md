# Working in this repo

Three separate projects share this repo: `Drop A Safe/`, `Fragile Express/` and `fisch-macro/`. Read the README in the folder you are working on.

## Git

- Start new work from an up-to-date `origin/main`, on its own branch, and keep a branch to one project.
- Several sessions can share the main checkout. Don't switch its branch, or commit or undo changes you didn't make. Use a worktree in `.claude/worktrees/` (ignored by git) when another session is working there.
- Finished work belongs in `main`. When the user is happy with it, offer to merge it, then to delete its branch and worktree.
- Before deleting a branch, check that `git rev-list --count origin/main..<branch>` is 0, and ask the user.
- The repo is public: never commit keys, cookies or personal details.

## Fisch macro releases

- Never delete, rename or force-push `feature/fisch-macro`: source copies of the macro update from it, so pushing there ships to users.
- A release is a new `VERSION` in `fisch-macro/version.py`, `build_exe.ps1`, and a GitHub release tagged `fisch-macro-v<VERSION>` with `FischMacro.exe` attached. Never replace the file on an old release.
- After a release, merge `feature/fisch-macro` into `main`.
