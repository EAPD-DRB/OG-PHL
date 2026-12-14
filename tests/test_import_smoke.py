"""
Import smoke tests for installed package usage.
"""

import json
import importlib.resources


def test_import_smoke():
    import ogphl
    from ogphl import macro_params
    from ogphl.calibrate import Calibration

    assert ogphl is not None
    assert macro_params is not None
    assert Calibration is not None


def test_packaged_data_available():
    """Packaged data files load from the installed wheel."""
    from ogphl import input_output

    sam = input_output.read_sam()
    assert sam.shape[0] == sam.shape[1]

    with importlib.resources.open_text(
        "ogphl", "ogphl_default_parameters.json"
    ) as f:
        defaults = json.load(f)
    assert isinstance(defaults, dict)
    with importlib.resources.open_text(
        "ogphl", "ogphl_multi_industry_parameters.json"
    ) as f:
        assert json.load(f)["M"] == 8
