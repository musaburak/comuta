# shellcheck shell=bash
# Tab completion of comuta for bash, 3.2 (macOS) and newer.
# Load it from ~/.bashrc:  eval "$(comuta completion bash)"

_comuta() {
    local cur=${COMP_WORDS[COMP_CWORD]} words="" files="" line
    COMPREPLY=()
    # The word as typed, without its opening quote and backslashes: my\ fi -> my fi
    cur=${cur#[\"\']}
    cur=${cur//\\/}

    if [ "$COMP_CWORD" -eq 1 ]; then
        words="check setup purge prompt completion"
        files=1
        case $cur in -*) words="--help --version" ;; esac
    else
        case ${COMP_WORDS[1]} in
            check) files=1; case $cur in -*) words="--help" ;; esac ;;
            setup) words="--autostart --help" ;;
            purge) words="--yes --help" ;;
            prompt) words="--help" ;;
            completion) words="bash zsh"; case $cur in -*) words="--help" ;; esac ;;
        esac
    fi

    while IFS= read -r line; do
        COMPREPLY+=("$line")
    done < <(
        compgen -W "$words" -- "$cur"
        if [ -n "$files" ]; then
            compgen -d -- "$cur"
            compgen -f -X '!*.yaml' -- "$cur"
            compgen -f -X '!*.yml' -- "$cur"
        fi
    )
}
complete -o filenames -F _comuta comuta
