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
    """Packaged data files load from the installed wheel, and the packaged
    parameters, with the multi-industry overlay, load into the installed
    ogcore."""
    from ogcore.parameters import Specifications
    from ogphl import input_output

    sam = input_output.read_sam()
    assert sam.shape[0] == sam.shape[1]

    with importlib.resources.open_text(
        "ogphl", "ogphl_default_parameters.json"
    ) as f:
        defaults = json.load(f)
    assert isinstance(defaults, dict)
    p = Specifications()
    p.update_specifications(defaults)
    with importlib.resources.open_text(
        "ogphl", "ogphl_multi_industry_parameters.json"
    ) as f:
        multi = json.load(f)
    assert multi["M"] == 8
    p.update_specifications(multi)
