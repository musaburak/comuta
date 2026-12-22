# Tab completion of comuta for zsh.
# Load it at the end of ~/.zshrc:  eval "$(comuta completion zsh)"

_comuta() {
    local -a commands
    commands=(
        'check:validate workspace files'
        'setup:create the starter workspace and an app menu entry'
        'purge:delete what comuta created'
        'prompt:print a guide for AI agents'
        'completion:print a completion script for your shell'
    )
    if (( CURRENT == 2 )); then
        if [[ $PREFIX == -* ]]; then
            _arguments '--help[show help]' '--version[show the version]'
        else
            _describe -t commands command commands
            _files -g '*.(yaml|yml)'
        fi
        return
    fi

    local command=$words[2]
    shift words
    (( CURRENT-- ))
    case $command in
        check) _arguments '--help[show help]' '*:workspace file:_files -g "*.(yaml|yml)"' ;;
        setup) _arguments '--autostart[also start comuta when you log in (Linux only)]' '--help[show help]' ;;
        purge) _arguments '--yes[do not ask for confirmation]' '--help[show help]' ;;
        prompt) _arguments '--help[show help]' ;;
        completion) _arguments '--help[show help]' '1:shell:(bash zsh)' ;;
    esac
}

# A zsh without any settings, as on a new Mac, has not started its completion system yet.
(( $+functions[compdef] )) || { autoload -Uz compinit && compinit -i }
compdef _comuta comuta
