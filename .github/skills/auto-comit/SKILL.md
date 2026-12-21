---
name: auto-comit
description: "Use Auto_comit_ with GitHub to prepare, commit and verify explicitly selected UTF-8 files, or to preview a change without writing. Trigger on Auto_comit_.SKILL.md, auto-comit, or a request to commit named files to a GitHub branch. ใช้เมื่อขอคอมมิตไฟล์ที่เลือกและอ่านกลับจาก GitHub"
---

# Auto_comit_ for GitHub

Read [Auto_comit_.SKILL.md](Auto_comit_.SKILL.md) before acting. It contains the complete procedure, examples and input contract for [commit_guard.py](scripts/commit_guard.py).

Run once for the requested repository and files. Preview unless the user authorised publication. Preserve existing paths by default. Check the candidate against its parent, then re-read the branch and the published bytes before reporting success. Never publish source evidence or private notes merely because they were used to verify the change.
