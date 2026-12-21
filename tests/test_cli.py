import subprocess
import sys

import pytest

from deep_stone_crypt import __version__
from deep_stone_crypt.cli import main


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_no_args_prints_help(capsys):
    assert main([]) == 0
    assert "usage: deep-stone-crypt" in capsys.readouterr().out


def test_module_entrypoint_runs():
    out = subprocess.run(
        [sys.executable, "-m", "deep_stone_crypt", "--version"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert out.stdout.startswith("dsc ")
