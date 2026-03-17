import io
import re

import pandas as pd


def csv_to_data_frame(csv: list[str]) -> pd.DataFrame:
    df = pd.read_csv(io.StringIO("\n".join(csv)), delimiter=",", quotechar="'")
    return df


def snakecase_to_camelcase(snake_str: str) -> str:
    components = snake_str.split("_")
    return components[0] + "".join(x.title() for x in components[1:])


def camelcase_to_snakecase(camel_str: str) -> str:
    snake_str = re.sub(r"(?<!^)(?=[A-Z])", "_", camel_str).lower()
    return snake_str


def format_text_with_linebreaks(text, max_length=30):
    """
    Breaks text into lines of maximum length.
    """
    text = str(text)
    if len(text) <= max_length:
        return text
    else:
        # Split text into lines of max_length characters
        return "<br>".join(
            [text[i : i + max_length] for i in range(0, len(text), max_length)]
        )


def set_nap_height_data_frame(
    df: pd.DataFrame, surface_elevation: float
) -> pd.DataFrame:
    surface = pd.to_numeric(surface_elevation, errors="coerce")

    if pd.notna(surface):
        df["top_nap"] = surface - df["top"]
        df["bottom_nap"] = surface - df["bottom"]
    else:
        df["top_nap"] = pd.NA
        df["bottom_nap"] = pd.NA

    df.insert(
        df.columns.get_loc("bottom") + 1,
        "top_nap",
        df.pop("top_nap"),
    )
    df.insert(
        df.columns.get_loc("top_nap") + 1,
        "bottom_nap",
        df.pop("bottom_nap"),
    )

    return df
