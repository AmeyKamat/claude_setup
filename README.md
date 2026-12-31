# dev_setup

My development setup: zsh config and theme, a Claude Code status line script, global CLAUDE.md instructions and the software-factory skill.
The files live in this repo and are symlinked into place, so editing them here updates your shell and Claude Code.

```
status_line/statusline.js   -> status line shown in Claude Code
claude_md/CLAUDE.md         -> global instructions for every project
skills/software-factory     -> skill that takes a mission to tested software with a team of agents
zsh/                        -> .zshrc, .zprofile and the Aurora prompt theme
```

## Requirements

- Claude Code
- Git
- Node.js (used by the status line script; no extra packages needed)
- Python 3 (used by the software-factory dashboard)

## Setup on a new system

1. Clone the repo into the repositories folder:

   ```sh
   mkdir -p /Users/amey/ask/repositories
   git clone https://github.com/AmeyKamat/dev_setup.git /Users/amey/ask/repositories/dev_setup
   ```

2. Create the Claude config folders if they don't exist:

   ```sh
   mkdir -p ~/.claude/skills ~/.claude/agents
   ```

3. Symlink the files into `~/.claude`:

   ```sh
   REPO=/Users/amey/ask/repositories/dev_setup
   ln -sf "$REPO/status_line/statusline.js" ~/.claude/statusline.js
   ln -sf "$REPO/claude_md/CLAUDE.md" ~/.claude/CLAUDE.md
   ln -sfn "$REPO/skills/software-factory" ~/.claude/skills/software-factory
   ln -sf "$REPO"/skills/software-factory/agent-types/*.md ~/.claude/agents/
   ```

   If a real file already exists at either path, back it up or delete it first, otherwise `ln` will not replace it. `ln -sf` replaces an existing symlink.

4. Add the status line to `~/.claude/settings.json` (create the file if missing). Merge this into your existing settings:

   ```json
   {
     "statusLine": {
       "type": "command",
       "command": "node /Users/amey/.claude/statusline.js"
     }
   }
   ```

5. Start a new Claude Code session. The status line appears after your first prompt.

## Zsh

Needs [oh-my-zsh](https://ohmyz.sh) with the [zsh-autosuggestions](https://github.com/zsh-users/zsh-autosuggestions) and [zsh-syntax-highlighting](https://github.com/zsh-users/zsh-syntax-highlighting) plugins installed. Back up any existing `.zshrc` and `.zprofile` first, as these commands replace them.

```sh
REPO=/Users/amey/ask/repositories/dev_setup
mkdir -p ~/.oh-my-zsh/custom/themes ~/.cache
ln -sf "$REPO/zsh/.zshrc" ~/.zshrc
ln -sf "$REPO/zsh/.zprofile" ~/.zprofile
ln -sf "$REPO/zsh/aurora.zsh-theme" ~/.oh-my-zsh/custom/themes/aurora.zsh-theme
```

Keep machine-specific settings and secrets in `~/.zshrc.local`, which is not in this repo. Set `AURORA_NAME` there to change the name shown in the prompt (default: your username).

## Notes

- The symlink targets are absolute paths. If you clone the repo somewhere other than `/Users/amey/ask/repositories/dev_setup`, change `REPO` in step 3.
- `settings.json` is not in this repo, since it holds machine-specific and plugin settings. Only the `statusLine` block is needed from this setup.
- To verify the status line script without Claude Code, run:

  ```sh
  echo '{"model":{"display_name":"Opus 5.6"},"workspace":{"current_dir":"'$HOME'"},"context_window":{"used_percentage":30}}' | node ~/.claude/statusline.js
  ```
