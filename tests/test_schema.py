"""schema/workspace.json, which editors use, against config.py, which decides."""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest
import yaml

from comuta import config as comuta_config

REPO = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((REPO / "schema/workspace.json").read_text())
VALIDATOR = jsonschema.Draft7Validator(SCHEMA)
EXAMPLES = sorted((REPO / "examples").glob("*.yaml")) + sorted((REPO / "src/comuta/starters").glob("*.yaml"))


def test_schema_has_the_keys_and_modes_of_config():
    jsonschema.Draft7Validator.check_schema(SCHEMA)
    group, button = SCHEMA["definitions"]["group"], SCHEMA["definitions"]["button"]
    settings = SCHEMA["properties"]["settings"]
    for level, keys in ((SCHEMA, comuta_config.TOP_KEYS), (settings, comuta_config.SETTINGS_KEYS),
                        (group, comuta_config.GROUP_KEYS), (button, comuta_config.BUTTON_KEYS)):
        assert tuple(level["properties"]) == keys
        assert level["additionalProperties"] is False
        assert all(p["description"] for p in level["properties"].values())
    assert tuple(button["properties"]["mode"]["enum"]) == comuta_config.MODES


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda p: p.name)
def test_schema_accepts_the_examples(example):
    assert [e.message for e in VALIDATOR.iter_errors(yaml.safe_load(example.read_text()))] == []


BUTTON = "groups: [{name: G, buttons: [%s]}]"


@pytest.mark.parametrize("text, valid", [
    ("groups: []", True),
    ("groups: [{buttons: []}]", True),
    ("{name: 2024, settings: {shell: /bin/sh, terminal: xterm -e, status_interval: 0.5}, groups: []}", True),
    (BUTTON % "{name: A, cmd: x, mode: window, status: y, confirm: true, single: false, cwd: z}", True),
    (BUTTON % "{name: A, steps: [x, y]}", True),
    (BUTTON % "{name: A, parallel: [x, y], mode: detach}", True),
    ("name: X", False),
    ("- just a list", False),
    ("groups: {name: G}", False),
    ("{groups: [], extra: 1}", False),
    ("{groups: [], settings: {status_interval: 0}}", False),
    ("{groups: [], settings: {status_interval: true}}", False),
    (BUTTON % "{cmd: x}", False),
    (BUTTON % "{name: A}", False),
    (BUTTON % "{name: A, cmd: x, steps: [y]}", False),
    (BUTTON % "{name: A, steps: []}", False),
    (BUTTON % "{name: A, steps: [1, 2]}", False),
    (BUTTON % "{name: A, cmd: [x, y]}", False),
    (BUTTON % "{name: A, cmd: x, mode: fast}", False),
    (BUTTON % "{name: A, cmd: x, confirm: please}", False),
    (BUTTON % "{name: A, cmd: x, confim: true}", False),
])
def test_schema_agrees_with_comuta_check(workspace, text, valid):
    assert VALIDATOR.is_valid(yaml.safe_load(text)) is valid
    assert (not any(p.error for p in comuta_config.check_config(workspace(text))[1])) is valid
