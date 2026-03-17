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
