"""comuta completion: the scripts against the command line, and Tab in a real shell."""
from __future__ import annotations

import os
import pty
import re
import select
import shutil
import subprocess
import sys
import time

import pytest

from comuta import cli
from comuta.cli import completion

BASH = "/bin/bash" if os.path.exists("/bin/bash") else shutil.which("bash")  # 3.2 on macOS


def bash_words(command: str) -> set[str]:
    """What the bash script offers after `comuta COMMAND`: its words, and options once - is typed."""
    probe = completion.script("bash") + """
for cur in "" -; do COMP_WORDS=(comuta "$1" "$cur"); COMP_CWORD=2; _comuta; printf '%s\\n' "${COMPREPLY[@]}"; done
"""
    out = subprocess.run([BASH, "-c", probe, "bash", command], capture_output=True, text=True, check=True, cwd="/dev")
    return {w for w in out.stdout.split() if w.startswith("-") or w in completion.SHELLS}


def test_scripts_know_every_command_and_option():
    bash, zsh = completion.script("bash"), completion.script("zsh")
    assert f'words="{" ".join(cli.COMMANDS)}"' in bash
    assert re.findall(r"^        '(\w+):", zsh, re.M) == list(cli.COMMANDS)
    for command in cli.COMMANDS:
        actions = cli._command_parser(command)._actions
        expected = {o for a in actions for o in a.option_strings if o.startswith("--")}
        expected |= {c for a in actions for c in a.choices or ()}
        assert bash_words(command) == expected, command
        line = re.search(rf"^        {command}\) (.*);;$", zsh, re.M)[1]
        found = set(re.findall(r"'(--\w+)\[", line)) | set(" ".join(re.findall(r":\(([^)]*)\)'", line)).split())
        assert found == expected, command


def test_completion_prints_the_script_and_rejects_other_shells():
    def run(*args):
        return subprocess.run([sys.executable, "-m", "comuta", "completion", *args], capture_output=True, text=True)

    for shell in completion.SHELLS:
        assert run(shell).stdout == completion.script(shell)
    assert run().returncode == 2
    assert run("tcsh").returncode == 2


@pytest.fixture(params=completion.SHELLS)
def tab(request, tmp_path):
    """Types a line with Tabs into an interactive shell and returns the arguments comuta then gets."""
    shell = request.param
    exe = BASH if shell == "bash" else shutil.which("zsh")
    if not exe:
        pytest.skip(f"needs {shell}")
    folder = tmp_path / "files"
    (folder / "sub").mkdir(parents=True)
    for name in ("web.yaml", "web.txt", "api.yml", "my work.yaml", "sub/deep.yaml"):
        (folder / name).touch()
    rc = tmp_path / (".bashrc" if shell == "bash" else ".zshrc")
    rc.write_text(completion.script(shell) + "\ncomuta() { printf 'GOT'; printf '<%s>' \"$@\"; echo; }\necho REA''DY\n")
    argv = [exe, "--noprofile", "--rcfile", str(rc), "-i"] if shell == "bash" else [exe, "-d", "-i"]
    env = {"HOME": str(tmp_path), "ZDOTDIR": str(tmp_path), "PATH": os.environ["PATH"], "TERM": "xterm"}

    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(folder)
        os.execve(exe, argv, env)

    def wait_for(pattern: str) -> re.Match:
        seen, end = "", time.monotonic() + 15
        while time.monotonic() < end:
            if select.select([fd], [], [], 0.2)[0]:
                seen += os.read(fd, 4096).decode(errors="replace")
            if match := re.search(pattern, seen):
                return match
        raise AssertionError(f"no {pattern!r} in {seen!r}")

    def type_line(line: str) -> str:
        os.write(fd, line.encode() + b"\r")
        return wait_for(r"GOT((?:<[^>]*>)*)\r\n")[1]

    wait_for("READY")
    yield type_line
    os.close(fd)
    os.waitpid(pid, 0)


def test_tab_in_a_real_shell(tab):
    assert tab("comuta set\t") == "<setup>"
    assert tab("comuta setup --a\t") == "<setup><--autostart>"
    assert tab("comuta completion z\t") == "<completion><zsh>"
    assert tab("comuta --v\t") == "<--version>"
    assert tab("comuta we\t") == "<web.yaml>"  # not web.txt
    assert tab("comuta check ap\t") == "<check><api.yml>"
    assert tab("comuta check web.yaml my\t") == "<check><web.yaml><my work.yaml>"
    assert tab("comuta check my\\ w\t") == "<check><my work.yaml>"
    assert tab("comuta su\tde\t") == "<sub/deep.yaml>"
