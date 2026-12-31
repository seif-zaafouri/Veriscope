"""Read settings at call time so local runs can override the environment."""
import os


def setting(name, default=None):
    """An explicit empty value disables a setting even on older installations."""
    return os.getenv(f"VERISCOPE_{name}", os.getenv(f"PAPERTRACE_{name}", default))


def required(name):
    value = setting(name)
    if value is None:
        raise KeyError(f"VERISCOPE_{name}")
    return value
