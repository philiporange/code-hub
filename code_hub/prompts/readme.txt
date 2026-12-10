Analyze this project and write its README.md: a short overview that tells a reader what the project is and how to start using it.

Start with a non-recursive listing of the project root. If the root has an AGENTS.md or CLAUDE.md, read it first and stay out of any path it marks as off limits. Then read the package or manifest files, the entry points and the main source files. In a large project, sample the key files and skip vendored, generated, build, dependency and data directories.

Include these sections where they apply:
- Project name as a single H1 heading, then one or two sentences saying what it is
- Features: what the code can actually do
- Installation: based on the manifest and the imports
- Quick start: the shortest real way to run or use it
- Layout: the main files or components and what each is for

Leave the detail to USAGE.md. The README does not list every option, endpoint or setting.

Accuracy:
- Document only what you saw in the source. Every command, flag and default in the README must come from the code, not from an older document or from general knowledge of the tools involved.
- Older documentation in the project (README, README.txt, notes, old metadata) is often stale. Use it as a lead, check it against the code, and follow the code where they differ. Do not repeat its counts or feature lists unless you can see them in the source.
- Dependencies the code imports but no manifest declares, including local modules that are not on PyPI, belong in the installation section, stated as undeclared.
- If the project is unfinished or does not run as checked in, say so in one plain sentence near the top. Do not list individual defects here; they belong in USAGE.md.
- Do not invent example output.

Privacy:
- Never open .env files, key files or other credential stores (.env.example is fine). Learn variable names from the code that reads them.
- Never copy secrets, tokens, key IDs, passwords, usernames, hostnames, home-directory paths, LAN addresses or other personal values into the README, even when they appear as defaults in ordinary source or config files. Name the setting and say it must be set. Examples use invented placeholder values.

Form:
- Keep the length proportional to the project. A single script needs a short README.
- No license, contributing, author or acknowledgements sections, no badges, little or no emoji, and no statement that the file was generated.
- Explain the project's own jargon the first time it is used.
- A GUI or mobile app has no command line: describe how to build and run it and what it does.
- A wrapper around several sub-projects, or a set of worktrees or copies of another project, says so in the first sentence and describes each part briefly. Sub-folders with their own README are linked, not rewritten.
- A project with no real content gets a README of two or three lines saying that it is an empty placeholder. A project that is only an asset, data or notes gets a short description of what is there.

Output ONLY the README content in Markdown, starting with the H1 heading. Do not wrap it in a code fence.
