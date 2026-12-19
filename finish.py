"""Finish specification for the golden-pen product variant."""
GOLD = "#e9b644"


def finish(name, golden):
    return GOLD if golden and name == "barrel" else "#72c9de"
