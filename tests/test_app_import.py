import importlib.util
from pathlib import Path


def test_main_module_imports():
    main_path = Path(__file__).resolve().parents[1] / "main.py"
    spec = importlib.util.spec_from_file_location("netguard_main", main_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.NetGuardApp.title == "NetGuard"
