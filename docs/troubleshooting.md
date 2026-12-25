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

In some rare cases, `/clear` might drop the plugin from a long-running session, leaving a plain Claude
Code session that no longer knows the roles or the rules. The leads might suggest using `/compact` instead,
which frees most of the context and keeps the session's agent.

If it happens, start a new session with `claude --agent codewright:arch` or
`claude --agent codewright:refactor`. The lead reads the status page and picks up where the work
stopped. A session without the plugin finds the guard at the top of the status page and won't
carry on the recorded work by itself.

## Most of the usage is on Opus, not Sonnet

Work meant for a Sonnet agent ran on Opus instead. Two possible causes to check first:

- **The plugin is not loaded.** This usually happen after a resume without `--plugin-dir`, so the lead lost its
  agents and did the work itself or through generic agents, which inherit Opus.
- **Outdated plugin**. An older version of *codewrighté used to spawn its reading agents without naming a model, so they inherited Opus. Update the plugin.

## The session is still running after I closed it

`claude --continue` answers "Your most recent conversation is running in the background". Claude Code
moved the session there, on `/bg` or on `←` at an empty prompt. From then on `/exit`, Ctrl+C and
closing the terminal only detach from it.

Stop it with the ID from the message, then launch it again as usual. The conversation is kept:

```sh
claude stop <session id>
```

Run `/codewright:pause` first if a milestone is in progress. Inside a background session, `/stop`
ends it. To keep `←` from doing this by accident, turn off `leftArrowOpensAgents` in `/config`.
