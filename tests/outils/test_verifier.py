"""Préparer la copie : la relecture de chaque envoi doit vraiment être en place."""

import os
import subprocess
from pathlib import Path

import pytest

import verifier


def test_le_crochet_est_pose_et_peut_se_lancer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)  # noqa: S603, S607
    crochet = tmp_path / ".githooks" / "pre-push"
    crochet.parent.mkdir()
    crochet.write_text("#!/bin/sh\n", encoding="utf-8")
    crochet.chmod(0o600)
    monkeypatch.setattr(verifier, "RACINE", tmp_path)
    verifier.poser_le_crochet()
    assert os.access(crochet, os.X_OK)
    assert "hooksPath = .githooks" in (tmp_path / ".git" / "config").read_text(encoding="utf-8")


def test_une_copie_sans_crochet_le_dit_sans_planter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Le crochet reste sur le PC du responsable : une copie neuve du dépôt ne l'a pas."""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)  # noqa: S603, S607
    monkeypatch.setattr(verifier, "RACINE", tmp_path)
    verifier.poser_le_crochet()
    assert "ne sont pas relus" in capsys.readouterr().out
    assert "hooksPath" not in (tmp_path / ".git" / "config").read_text(encoding="utf-8")
