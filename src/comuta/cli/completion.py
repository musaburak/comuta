# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Musa Burak Erdihan
"""`comuta completion`: print the Tab completion script for a shell."""
from __future__ import annotations

from importlib.resources import files

SHELLS = ("bash", "zsh")


def script(shell: str) -> str:
    """The completion script that ships with comuta. Static, so pressing Tab does not start Python."""
    return files("comuta").joinpath("completions").joinpath(f"comuta.{shell}").read_text()


def run(shell: str) -> None:
    print(script(shell), end="")
