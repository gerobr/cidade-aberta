"""Smoke test to verify package imports correctly."""


def test_imports() -> None:
    """Test that the package can be imported."""
    import cidade_aberta

    assert cidade_aberta.__version__ == "0.1.0"
