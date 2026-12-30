# Aurora: two-line, 256-colour, no special fonts needed
setopt prompt_subst
VIRTUAL_ENV_DISABLE_PROMPT=1

aurora_git() {
    aurora_git_info=""
    local out line branch oid ab
    local -i staged=0 changed=0 untracked=0 conflicts=0
    out=$(GIT_OPTIONAL_LOCKS=0 command git status --porcelain=v2 --branch 2>/dev/null) || return

    for line in ${(f)out}; do
        case $line in
            "# branch.head "*) branch=${line#\# branch.head } ;;
            "# branch.oid "*)  oid=${line#\# branch.oid } ;;
            "# branch.ab "*)   ab=${line#\# branch.ab } ;;
            [12]\ *)
                [[ ${line[3]} != . ]] && (( staged++ ))
                [[ ${line[4]} != . ]] && (( changed++ )) ;;
            u\ *)  (( conflicts++ )) ;;
            \?\ *) (( untracked++ )) ;;
        esac
    done

    [[ $branch == "(detached)" ]] && branch=${oid[1,7]}
    local info=" %F{240}on%f %F{141}⎇ ${branch//\%/%%}%f"
    local -i ahead=${${ab% *}#+} behind=${${ab#* }#-}
    (( ahead ))     && info+=" %F{117}↑$ahead%f"
    (( behind ))    && info+=" %F{117}↓$behind%f"
    (( staged ))    && info+=" %F{114}●$staged%f"
    (( changed ))   && info+=" %F{221}✚$changed%f"
    (( untracked )) && info+=" %F{245}…$untracked%f"
    (( conflicts )) && info+=" %F{203}✖$conflicts%f"
    (( staged + changed + untracked + conflicts )) || info+=" %F{114}✔%f"
    aurora_git_info=$info
}

aurora_venv() {
    aurora_venv_info=""
    [[ -n $VIRTUAL_ENV ]] && aurora_venv_info=" %F{240}via%f %F{180}${${VIRTUAL_ENV:t}//\%/%%}%f"
}

autoload -Uz add-zsh-hook
add-zsh-hook precmd aurora_git
add-zsh-hook precmd aurora_venv

PROMPT=$'\n''%F{60}╭─%f %B%F{80}${AURORA_NAME:-%n}%f%b %F{240}in%f %B%F{111}%(5~|%-1~/…/%3~|%~)%f%b${aurora_git_info}${aurora_venv_info}%(1j. %F{221}⚙ %j%f.)'$'\n''%F{60}╰─%f%(?.%F{114}.%F{203}%? )❯%f '
RPROMPT='%F{240}%D{%H:%M}%f'
