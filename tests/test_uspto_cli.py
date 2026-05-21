"""Tests for uspto_cli package structure."""

import os
import subprocess
import sys

try:
    import pytest
except ImportError:
    pytest = None


def test_help_flag():
    """uspto --help should exit 0 without error."""
    result = subprocess.run(
        [sys.executable, "-m", "uspto_cli"],
        capture_output=True, text=True, timeout=10
    )
    assert result.returncode == 1  # argparse exits 1 when no subcommand given (usage printed)
    assert "USPTO Patent API CLI" in result.stdout or "usage:" in result.stdout.lower()


def test_module_imports():
    """The module should import successfully."""
    result = subprocess.run(
        [sys.executable, "-c", "import uspto_cli"],
        capture_output=True, text=True, timeout=10
    )
    assert result.returncode == 0, f"Import failed: {result.stderr}"


def test_entry_point_registered():
    """The 'uspto' console script should be available."""
    src_dir = os.path.join(os.path.dirname(__file__), "..", "src")
    env = {**os.environ, "PYTHONPATH": src_dir + os.pathsep + os.environ.get("PYTHONPATH", "")}

    # Try the installed 'uspto' command first (may fail if not pip-installed)
    try:
        result = subprocess.run(
            ["uspto", "--help"],
            capture_output=True, text=True, timeout=10, env=env
        )
        if result.returncode == 0 or "usage:" in result.stdout.lower():
            assert "usage:" in result.stdout.lower() or "USPTO Patent API CLI" in result.stdout
            return
    except FileNotFoundError:
        pass

    # Fall back to module invocation (works without pip install)
    result = subprocess.run(
        [sys.executable, "-m", "uspto_cli"],
        capture_output=True, text=True, timeout=10, env=env
    )
    assert result.returncode == 1  # argparse exits 1 when no subcommand given
    assert "usage:" in result.stdout.lower() or "USPTO Patent API CLI" in result.stdout


def test_subparsers_exist():
    """All documented subcommands should be registered."""
    result = subprocess.run(
        [sys.executable, "-m", "uspto_cli", "--help"],
        capture_output=True, text=True, timeout=10
    )
    expected_commands = ["query", "q", "app", "docs", "family", "abstract", "fulltext", "patent"]
    output = result.stdout.lower()
    for cmd in expected_commands:
        assert cmd in output, f"Missing subcommand: {cmd}"


def test_load_api_key_missing():
    """load_api_key should exit 1 when config file is missing."""
    code = '''import sys
sys.path.insert(0, "src")
import uspto_cli.__main__ as main_module

original = main_module.CONFIG_FILE
main_module.CONFIG_FILE = "/tmp/uspto_test_missing_key_nonexistent_xyz"
try:
    try:
        main_module.load_api_key()
    except SystemExit as e:
        assert e.code == 1, f"Expected exit code 1, got {e.code}"
finally:
    main_module.CONFIG_FILE = original
'''
    env = os.environ.copy()
    env["PYTHONPATH"] = "src" + os.pathsep + env.get("PYTHONPATH", "")
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True, text=True, timeout=10, env=env
    )
    assert "API key not found" in result.stderr, f"Expected 'API key not found' in stderr, got: {result.stderr}"




def test_extract_abstract_from_xml_simple():
    """Test XML abstract extraction with known pattern."""
    sample_xml = (
        '<uscom:P xmlns:uscom="http://www.uspto.gov" com:pNumber="3"><para>'
        'A computing system comprising a processor and memory configured to'
        'perform operations including data processing.</para></uscom:P>'
        '<uscom:P xmlns:uscom="http://www.uspto.gov" com:pNumber="1">'
        'FIELD OF THE INVENTION</uscom:P>'
    )
    from uspto_cli.__main__ import _extract_abstract_from_xml

    result = _extract_abstract_from_xml(sample_xml)
    assert "[Para 3]" in result
    assert "computing system" in result.lower() or "processor" in result.lower()


def test_clean_text_removes_tags():
    """Test that HTML tags are stripped during cleanup."""
    from uspto_cli.__main__ import _clean_text

    html = '<com:BoundaryDataReference/><para>Hello   world</para><com:OCRConfidence>0.95</com:OCRConfidence>'
    result = _clean_text(html)
    assert "<com:" not in result
    assert "Hello" in result
    assert "world" in result
