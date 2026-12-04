"""Every parameter carries a source note; assumed ones say so."""
from src.params import BASE


def test_every_param_has_source():
    for k, v in BASE.items():
        assert v.source.strip(), k
        if v.assumed:
            assert "ASSUMED" in v.source, k
