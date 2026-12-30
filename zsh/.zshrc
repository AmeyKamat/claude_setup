export ZSH=$HOME/.oh-my-zsh
ZSH_THEME="aurora"
ZSH_COMPDUMP=$HOME/.cache/zcompdump-$ZSH_VERSION
HIST_STAMPS="dd/mm/yyyy"
zstyle ':omz:update' mode reminder

# zsh-syntax-highlighting must stay last
plugins=(git macos npm zsh-autosuggestions zsh-syntax-highlighting)

source $ZSH/oh-my-zsh.sh

alias cp="cp -iv"
alias mv="mv -iv"
alias mkdir="mkdir -pv"
alias ll="ls -lAFh"
alias path='print -l $path'
alias python="python3"
alias refresh="exec zsh"
alias ni="npm install --verbose"
alias nrs="npm run start"
alias w="cd ~/work"

findcmd() {
    print -l ${(k)commands} | grep -i -- "$1" | sort
}

list_after_cd() {
    (( ZSH_SUBSHELL )) || { print; ls -a }
}
autoload -Uz add-zsh-hook
add-zsh-hook chpwd list_after_cd

if [[ -f ~/.zshrc.local ]]; then source ~/.zshrc.local; fi

# MCP off by default; run `command claude` for a session with MCP
alias claude="claude --strict-mcp-config --no-chrome"
