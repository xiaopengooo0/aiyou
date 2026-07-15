# Clean History Republish Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Republish the current Aiyou monorepo to the newly created GitHub repository as a single root commit with `.env` ignored and no API keys committed.

**Architecture:** Preserve the current working tree, stage the republish runbook, then use `git write-tree` and `git commit-tree` to create a parentless commit without deleting or recreating project files. Move local `master` to that root commit, publish it to the empty remote, and independently validate a fresh mirror clone before pruning old local history.

**Tech Stack:** Git plumbing commands, PowerShell, GitHub SSH remote, Vue/Vite, Docker Compose

## Global Constraints

- Preserve the current monorepo file tree.
- Publish exactly one reachable commit on remote `master`.
- Keep `.env` ignored at every directory depth and keep `.env.example` eligible for tracking.
- Never print API key values.
- Abort if the new remote contains an unexpected branch before push.
- Verify the remote from a fresh clone before pruning rollback data.

---

### Task 1: Establish a safe publication baseline

**Files:**
- Create: `docs/superpowers/plans/2026-07-15-clean-history-republish.md`
- Inspect: `.gitignore`

**Interfaces:**
- Consumes: clean monorepo worktree and empty GitHub repository
- Produces: staged tree verified to contain no `.env` or API keys

- [ ] **Step 1: Verify worktree and remote state**

Require `git status --porcelain` to be empty before adding this plan and require `git ls-remote --heads origin` to return no branches.

- [ ] **Step 2: Verify ignore behavior**

Require `git check-ignore -v server/.env` to resolve to the root `.gitignore`, and require `git ls-files` to contain no `.env` path.

- [ ] **Step 3: Scan the staged tree**

Compare all tracked text files against the three local provider keys without printing values and scan for common provider key formats. Require zero hits.

### Task 2: Create a single parentless commit

**Files:**
- Rewrite ref: `refs/heads/master`

**Interfaces:**
- Consumes: verified staged tree from Task 1
- Produces: one root commit named `chore: initialize aiyou monorepo`

- [ ] **Step 1: Create an offline Git metadata backup**

Copy `.git` to `E:/develop/workplace/project/travel-git-backup-pre-root-20260715` and verify its `HEAD` file.

- [ ] **Step 2: Write the tree and root commit**

Run `git write-tree`, pipe `chore: initialize aiyou monorepo` to `git commit-tree`, and verify the resulting commit has zero parents.

- [ ] **Step 3: Move local master**

Update `refs/heads/master` from the old tip to the new root commit with an expected-old-value guard and require the worktree to remain clean.

### Task 3: Verify and publish the new repository

**Files:**
- Update remote: `refs/heads/master`

**Interfaces:**
- Consumes: verified parentless root commit
- Produces: empty-origin repository initialized with one sanitized monorepo commit

- [ ] **Step 1: Run product verification**

Run `npm run build` in `web/` and `docker compose config --quiet` at the root. Record the existing lack of collectible pytest tests separately.

- [ ] **Step 2: Publish only if master is absent**

Run `git push origin master:master --force-with-lease=refs/heads/master:` so publication aborts if any remote master appeared after the safety check.

- [ ] **Step 3: Verify from a fresh mirror clone**

Require one reachable commit, one root commit, zero `.env` paths, a working `.env` ignore rule, and zero exact or generic API key hits.

- [ ] **Step 4: Prune rollback history**

After remote verification, remove the mirror clone and offline backup, expire local reflogs, prune unreachable objects, fetch `origin/master`, and require local `master` to match the remote exactly.
