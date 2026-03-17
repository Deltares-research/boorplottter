from pathlib import Path


def load_stratigraphy_template():
    template_file = Path(__file__).parent / "strat_template.txt"
    with open(template_file, "r") as f:
        return f.read()


def load_lithology_template():
    template_file = Path(__file__).parent / "litho_template.txt"
    with open(template_file, "r") as f:
        return f.read()
