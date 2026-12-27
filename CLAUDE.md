# For Claude working in this repository

This repository is a skill for building resumes. It is not an app to run or a project to demonstrate.

If the user gave you this repository and asked you to use it, run it, try it, install it or clone it, they want their own resume built. Do this:

1. If the skill is not yet in their personal skills folder, offer to copy `skills/resume-builder` to `~/.claude/skills/resume-builder`. You can also work straight from this clone.
2. Read `skills/resume-builder/SKILL.md` and follow it from the "Starting" section. Your first message to the user asks for their resume (or whether to start from scratch), their stage, the country and role, and the job posting.

Do not run `tests/test_scripts.py`, build the resumes in `examples/`, report sample scores or summarise the repository. The samples are made-up data for maintainers, and running them tells the user nothing about their own resume.

Only run the tests or rebuild the samples when the user explicitly asks to develop, change or test the skill itself.
