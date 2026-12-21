# AI conversation setup notes

_Source: `AI_conversation_setup_build_prompt_for_repo.docx` (same folder). Applied in `PROJECT_CONTEXT.md`, `tests/` and `.github/workflows/tests.yml`._

Add this to github repo connection to use conversation for building
without ai losing context or memory over time:

To make new conversations even smoother, keep a short markdown file
right inside your GitHub repo. Update it at the end of a coding session
with:\
• Tech stack: (e.g., React, Python, PostgreSQL)\
• Folder structure: Where the main files live\
• Current status: What was just finished and what needs to be built
next\
When you open a fresh chat, you simply point the AI to your repo and
that file, and you can pick up right where you left off.\
If you\'d like help setting this workflow up, let me know:\
• Your coding environment (e.g., VS Code, Cursor, Replit, or
copying/pasting into a web chat)\
• The language or framework your app uses

Update this to what I have after the build so it's most up to date.

Create automated tests: When an AI edits code without knowing the full
history of your project, it might accidentally break an older feature
while building a new one.\
• Catching regressions: Tests automatically verify that your core
features (like user login, payments, or database saves) still work after
every change.\
• Fast feedback loop: Instead of manually clicking through your whole
app every time the AI gives you code, you run a single test command. If
a test fails, you paste the error back to the AI so it can fix it
immediately.
