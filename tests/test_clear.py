"""Tests for clearing Xcode provisioning profiles."""

import plistlib
from datetime import datetime
from pathlib import Path

from typer.testing import CliRunner

from src.main import app
from src.main import clear_app_profiles
from src.main import clear_provisioning_profiles


def test_clear_provisioning_profiles_removes_files_and_dirs(tmp_path: Path):
    file_path = tmp_path / "profile.mobileprovision"
    file_path.write_text("profile")
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "inner.txt").write_text("inner")

    removed = clear_provisioning_profiles(tmp_path)

    assert removed == 2
    assert list(tmp_path.iterdir()) == []
    assert tmp_path.exists()


def test_clear_provisioning_profiles_missing_dir(tmp_path: Path):
    missing = tmp_path / "does-not-exist"

    removed = clear_provisioning_profiles(missing)

    assert removed == 0


def test_clear_command_clears_without_running_the_check(monkeypatch, tmp_path: Path):
    calls: list[str] = []
    monkeypatch.setattr("src.main.PROVISIONING_PROFILES_DIR", tmp_path)
    monkeypatch.setattr("src.main.clear_provisioning_profiles", lambda: calls.append("clear") or 3)
    monkeypatch.setattr("src.main.check_certificates", lambda profiles: calls.append("check"))

    result = CliRunner().invoke(app, ["clear"])

    assert result.exit_code == 0
    assert calls == ["clear"]


def test_clear_app_profiles_removes_only_that_app_and_its_extensions(tmp_path: Path):
    for name, bundle_id in [
        ("trace", "org.mnalavadi.Trace"),
        ("widget", "org.mnalavadi.Trace.TraceWidgets"),
        ("lookalike", "org.mnalavadi.TraceLite"),
        ("other", "mnalavadi.Urban-Sports-Club"),
    ]:
        info = {
            "Entitlements": {"application-identifier": f"52K2BR328Z.{bundle_id}"},
            "ExpirationDate": datetime(2026, 11, 9, 8, 40),
        }
        (tmp_path / f"{name}.mobileprovision").write_bytes(b"\x30\x80" + plistlib.dumps(info))

    removed = clear_app_profiles("org.mnalavadi.Trace", tmp_path)

    assert removed == 2
    assert sorted(path.stem for path in tmp_path.iterdir()) == ["lookalike", "other"]


def test_clear_app_profiles_skips_a_profile_deleted_by_a_parallel_deploy(tmp_path: Path):
    listed_but_gone = tmp_path / "other.mobileprovision"
    listed_but_gone.symlink_to(tmp_path / "deleted")
    info = {
        "Entitlements": {"application-identifier": "52K2BR328Z.org.mnalavadi.Hub"},
        "ExpirationDate": datetime(2026, 11, 9, 8, 40),
    }
    app_profile = tmp_path / "hub.mobileprovision"
    app_profile.write_bytes(plistlib.dumps(info))

    removed = clear_app_profiles("org.mnalavadi.Hub", tmp_path)

    assert removed == 1
    assert not app_profile.exists()
