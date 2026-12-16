# Browser automation

The optional Playwright adapter is isolated from the default installation.
Install it with:

\`\`\`bash
pip install "skydive-linux[browser]"
playwright install chromium
\`\`\`

The initial adapter supports explicitly confirmed navigation and bounded page
text observation only. It blocks downloads and routes requests through a strict
host allowlist. Add only domains that the user intends to access. Form filling,
clicking, file uploads, downloads, and external submissions are not enabled by
this initial browser milestone.
