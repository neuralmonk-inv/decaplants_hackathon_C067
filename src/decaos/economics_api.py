"""Load the client's scoring functions without copying them."""

import importlib.util

from decaos.paths import TOOLS


def load_economics():
    path = TOOLS / "economics.py"
    spec = importlib.util.spec_from_file_location("client_economics", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
