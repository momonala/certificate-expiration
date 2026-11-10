"""Tests for clearing Xcode provisioning profiles."""

from pathlib import Path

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
