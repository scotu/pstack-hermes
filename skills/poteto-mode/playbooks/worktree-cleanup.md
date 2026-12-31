### Worktree and simulator cleanup

1. Record disk usage and run `scripts/worktree-audit.sh [-b <base>] [repo-path]` with Python 3 available. It reads local refs, PR status and host session metadata. Check base freshness separately. Use paths from `git worktree list`.
2. Check active and pinned sessions with the operator. The date reflects workspace metadata only. Missing or old history requires review. Preserve uncertain paths and any worktree with local changes, untracked files or ignored artifacts.
3. Confirm each exact removal with the operator. Use ordinary `git worktree remove` on clean, confirmed paths only. Never force removal. Check disk usage again and report blocked paths.
4. Inventory simulator and cache usage separately. Remove only individually approved items.

**Reply:** `df -h /` before and after with space reclaimed, the worktrees pruned, and a one-line reason for each held back (in-use by which chat, or uncommitted work).
