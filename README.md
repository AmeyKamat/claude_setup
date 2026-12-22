# claude_setup

My Claude Code setup: a status line script and global CLAUDE.md instructions.
The files live in this repo and are symlinked into `~/.claude`, so editing them here updates Claude Code.

```
status_line/statusline.js   -> status line shown in Claude Code
claude_md/CLAUDE.md         -> global instructions for every project
```

## Requirements

- Claude Code
- Git
- Node.js (used by the status line script; no extra packages needed)

## Setup on a new system

1. Clone the repo into the repositories folder:

   ```sh
   mkdir -p /Users/amey/ask/repositories
   git clone https://github.com/AmeyKamat/claude_setup.git /Users/amey/ask/repositories/claude_setup
   ```

2. Create the Claude config folder if it doesn't exist:

   ```sh
   mkdir -p ~/.claude
   ```

3. Symlink the files into `~/.claude`:

   ```sh
   REPO=/Users/amey/ask/repositories/claude_setup
   ln -sf "$REPO/status_line/statusline.js" ~/.claude/statusline.js
   ln -sf "$REPO/claude_md/CLAUDE.md" ~/.claude/CLAUDE.md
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

## Notes

- The symlink targets are absolute paths. If you clone the repo somewhere other than `/Users/amey/ask/repositories/claude_setup`, change `REPO` in step 3.
- `settings.json` is not in this repo, since it holds machine-specific and plugin settings. Only the `statusLine` block is needed from this setup.
- To verify the status line script without Claude Code, run:

  ```sh
  echo '{"model":{"display_name":"Opus 5.6"},"workspace":{"current_dir":"'$HOME'"},"context_window":{"used_percentage":30}}' | node ~/.claude/statusline.js
  ```
