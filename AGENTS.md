# 给打开这个仓库的 AI · For agents opening this repository

这个仓库是一个 Agent Skill：用代码从头画讲故事的短片。

- **用户要做片子，或者只要其中一样（人、手、节奏、字幕、声音）**：读 [`skills/vibe-video-framework/SKILL.md`](skills/vibe-video-framework/SKILL.md)，照它做。片子建在这个仓库外面。
- **用户想装上，以后都能用**：`npx skills add XIANYU-HW/vibe-video-framework -g`，别的装法在 [README](README.zh-CN.md#安装)。
- **用户要改这个仓库**：改完跑 `python3 tests/check.py`（几秒）和 `python3 tests/smoke.py`（几分钟），改了什么、为什么，记进 `CHANGELOG.md`。

This repository is an Agent Skill for making story shorts entirely from code. To make a film, or to get help with just the people, hands, pacing, subtitles or sound in one, follow [`skills/vibe-video-framework/SKILL.md`](skills/vibe-video-framework/SKILL.md) and create the film outside this repository. The skill's pages are in Chinese; talk to the user, and write the subtitles, in the user's own language. To change the repository itself, run both scripts in `tests/` and record the change in `CHANGELOG.md`.
