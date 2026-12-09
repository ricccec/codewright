# Troubleshooting

## The terminal tab shows only the Claude Code version

A session started with `--agent` gets no generated title. codewright's `SessionStart` hook gives a
lead's session its own title, such as "codewright refactor · my-repo", and sends it to the terminal
tab.

A terminal that labels tabs by process name shows the binary's version (for example "2.1.340")
instead. VS Code does this by default, including with `claudeCode.useTerminal`. To show the title,
add this to your VS Code user settings:

```json
"terminal.integrated.tabs.title": "${sequence}${separator}${process}"
```

Under tmux, title sequences also need `set -g allow-passthrough on` (tmux 3.3 or later).

## The agent no longer follows the workflow after `/clear`

`/clear` has at least once dropped the plugin from a long-running session, leaving a plain Claude
Code session that no longer knows the roles or the rules. The leads suggest `/compact` instead,
which frees most of the context and keeps the session's agent.

If it happens, start a new session with `claude --agent codewright:arch` or
`claude --agent codewright:refactor`. The lead reads the status page and picks up where the work
stopped. A session without the plugin finds the guard at the top of the status page and won't
carry on the recorded work by itself.
