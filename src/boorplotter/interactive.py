import logging

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots

from boorplotter import styles, templates, utils

logger = logging.getLogger("borehole-plotter.api.interactive_chart")

STRAT_TEMPLATE = templates.load_stratigraphy_template()
LITHO_TEMPLATE = templates.load_lithology_template()


class InteractiveBoreholeChart:
    def __init__(
        self,
        name: str,
        surface_elevation: int | float,
        lithology: pd.DataFrame,
        stratigraphy: pd.DataFrame,
        max_depth: int | float,
        confidentiality: str,
        titles: list[str],
    ):
        self.name = name
        self.surface_elevation = surface_elevation
        self.lithology = lithology
        self.stratigraphy = stratigraphy
        self.max_depth = max_depth
        self.confidentiality = confidentiality
        self.titles = titles

        self.fig = make_subplots(
            rows=1,
            cols=2,
            shared_yaxes=True,
            subplot_titles=tuple(titles),
            column_widths=[0.7, 0.3],
        )

    @classmethod
    def from_dict(cls, item):
        name = item.get("name")
        surface_elevation = item.get("surface_elevation")

        lithology = cls.get_lithology_df(item)
        lithology = utils.set_nap_height_data_frame(lithology, surface_elevation)

        stratigraphy = cls.get_stratigraphy_df(item)
        stratigraphy = utils.set_nap_height_data_frame(stratigraphy, surface_elevation)
        confidentiality = cls.get_confidentiality_html(item)

        titles = []
        if not lithology.empty:
            lith_confidentiality = cls.get_confidentiality_html(
                item.get("lithological_description")
            )
            lithology_title = f"Lithology{lith_confidentiality}"
            titles.append(lithology_title)

        if not stratigraphy.empty:
            strat_confidentiality = cls.get_confidentiality_html(
                item.get("stratigraphical_interpretation").get("preferred")
            )
            stratigraphy_title = f"Stratigraphy{strat_confidentiality}"
            titles.append(stratigraphy_title)

        return cls(
            name,
            surface_elevation,
            lithology,
            stratigraphy,
            lithology["bottom"].max(),
            confidentiality,
            titles,
        )

    @classmethod
    def from_collection(cls, collection, borehole_id: str):
        sel = collection.get(borehole_id)

        if sel.header.empty:
            raise ValueError(f"No data found for borehole ID: {borehole_id}")

        elevation = sel.header["surface"].iloc[0]

        confidentiality = "<br><sup>Confidentiality: Public</sup>"
        titles = [confidentiality]

        lithology = sel.data
        lithology = utils.set_nap_height_data_frame(lithology, elevation)
        lithology.rename(columns={"remark": "bordb_description"}, inplace=True)

        stratigraphy = pd.DataFrame()

        return cls(
            borehole_id,
            elevation,
            lithology,
            stratigraphy,
            lithology["bottom"].max(),
            confidentiality,
            titles,
        )

    @staticmethod
    def get_lithology_df(item):
        lithology = item.get("lithological_description").get("layers")
        data_frame = utils.csv_to_data_frame(lithology)
        for col in [
            "sand_median_class",
            "gravel_admix",
            "sand_admix",
            "clay_admix",
            "silt_admix",
            "humus_admix",
            "bordb_description",
        ]:
            data_frame[col] = data_frame[col].apply(
                lambda x: utils.format_text_with_linebreaks(x, max_length=50)
            )
        return data_frame

    @staticmethod
    def get_stratigraphy_df(item):
        stratigraphy = None
        try:
            stratigraphy = item.get("stratigraphical_interpretation").get("preferred")
        except Exception as e:
            logger.error(f"Error getting stratigraphy: {e}")
        if not stratigraphy:
            return pd.DataFrame([])

        df = utils.csv_to_data_frame(stratigraphy.get("layers"))
        for col in ["unit", "alt_unit"]:
            df[col] = df[col].apply(
                lambda x: utils.format_text_with_linebreaks(x, max_length=50)
            )

        return df

    def create(self):
        self.draw_lithology()
        self.draw_stratigraphy()
        self.set_layout()
        self.set_legend()
        self.show()

    @staticmethod
    def define_lithology(row):
        lithology = row["lithology"]
        match row["lithology"]:
            case "Z":
                lithology += f" {row['sand_median_class']}"
            case "SHE":
                if row["sand_admix"]:
                    lithology += " ZX"
                if row["clay_admix"]:
                    lithology += " KX"
                if row["silt_admix"]:
                    lithology += " SX"
            case _:
                return lithology
        while "  " in lithology:
            lithology.replace("  ", " ")
        return lithology.strip()

    def draw_lithology(self):
        if self.lithology.empty:
            return
        self.lithology["class"] = self.lithology.apply(
            lambda row: f"{self.define_lithology(row)}", axis=1
        )
        logger.debug(f"Unique lithologies: {self.lithology['class'].unique()}")
        for lithology in self.lithology["class"].unique():
            try:
                df = self.lithology[self.lithology["class"] == lithology]
                if not df.empty:
                    properties = styles.dino_lth_props.get(lithology)
                    self.fig.add_trace(
                        go.Bar(
                            x=[properties["width"] / 2] * len(df),
                            y=df["bottom"] - df["top"],
                            base=df["top"],
                            name=lithology,
                            marker_color=properties["color"],
                            marker_line_color="black",
                            marker_line_width=1,
                            width=properties["width"],
                            showlegend=True,
                            legend="legend",
                            hovertemplate=LITHO_TEMPLATE,
                            customdata=df[
                                [
                                    "top",
                                    "bottom",
                                    "top_nap",
                                    "bottom_nap",
                                    "lithology",
                                    "sand_median_class",
                                    "gravel_admix",
                                    "sand_admix",
                                    "clay_admix",
                                    "silt_admix",
                                    "humus_admix",
                                    "bordb_description",
                                ]
                            ].values,
                        ),
                        row=1,
                        col=1,
                    )
            except Exception:
                logger.error(f"Error drawing lithology: {lithology}")

    def draw_stratigraphy(self):
        if self.stratigraphy.empty:
            return
        for stratigraphy, properties in styles.stratigraphy_props.items():
            df = self.stratigraphy[self.stratigraphy["unit"] == stratigraphy]
            if not df.empty:
                self.fig.add_trace(
                    go.Bar(
                        x=[0.2 / 2] * len(df),
                        y=df["bottom"] - df["top"],
                        base=df["top"],
                        name=stratigraphy,
                        marker_color=properties["color"],
                        marker_line_color="black",
                        marker_line_width=1,
                        width=0.2,
                        showlegend=True,
                        legend="legend2",
                        hovertemplate=STRAT_TEMPLATE,
                        customdata=df[
                            [
                                "top",
                                "bottom",
                                "top_nap",
                                "bottom_nap",
                                "unit",
                                "alt_unit",
                            ]
                        ].values,
                    ),
                    row=1,
                    col=2,
                )

    def get_surface_elevation_html(self):
        return f"<br><sup>{self.surface_elevation} m NAP</sup>"

    @staticmethod
    def get_confidentiality_html(item):
        confidentiality = item.get("confidentiality")
        code = confidentiality.get("code")
        date = confidentiality.get("date")
        match code:
            case "OPB":
                return "<br><sup>Confidentiality: Public</sup>"
            case "VER":
                return f"<br><sup>Confidential until {date[:10]}</sup>"
            case _:
                return "<br><sup>Confidentiality: Unknown</sup>"

    def set_layout(self):
        self.fig.update_layout(
            barmode="stack",
            yaxis=self.get_y_axis(),
            yaxis2=self.get_y_axis(),
            xaxis=self.get_x_axis("Lithology", 0.5),
            xaxis2=self.get_x_axis("Stratigraphy", 0.3),
            title=f"{self.name}{self.get_surface_elevation_html()}{self.confidentiality}",
            margin=dict(r=150),
            width=1000,
            height=1100,
        )

    def get_y_axis(self):
        y_ticks = list(range(0, int(self.max_depth) + 10, 10))
        return dict(
            title="Depth (m)",
            autorange="reversed",
            showgrid=True,
            gridcolor="lightgray",
            gridwidth=0.5,
            tickvals=y_ticks,
            ticktext=[str(y) + " m" for y in y_ticks],
        )

    @staticmethod
    def get_x_axis(title, xmax):
        return dict(title=title, tickvals=[], ticktext=[], range=[0, xmax])

    def set_legend(self):
        self.fig.update_layout(
            legend=dict(x=1, y=1, title="Lithology"),
            legend2=dict(x=1, y=0.5, title="Stratigraphy"),
        )

    def show(self):
        self.fig.show()  # Show the plot

    def to_html(self):
        return pio.to_html(self.fig, full_html=True, include_plotlyjs="cdn")
