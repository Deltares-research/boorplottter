import io
import logging

from plotly.subplots import make_subplots
import plotly.graph_objects as go
import plotly.io as pio
import pandas as pd

from boorplotter import styles, templates, utils

logger = logging.getLogger("borehole-plotter.api.interactive_chart")

STRAT_TEMPLATE = templates.load_stratigraphy_template()
LITHO_TEMPLATE = templates.load_lithology_template()


class InteractiveBoreholeChart:

    def __init__(self, item):
        self.item = item
        self.name = self.get_name()
        self.surface_elevation = self.get_surface_elevation()
        self.lithology_df = self.get_litho_data_frame()
        self.stratigraphy_df = self.get_strat_data_frame()
        self.max_depth = self.lithology_df["bottom"].max()

        titles = []
        if not self.lithology_df.empty:
            lithology = item.get("lithological_description")
            lithology_title = f"Lithology{self.get_confidentiality_html(lithology)}"
            titles.append(lithology_title)
        if not self.stratigraphy_df.empty:
            stratigraphy = item.get("stratigraphical_interpretation").get("preferred")
            stratigraphy_title = (
                f"Stratigraphy{self.get_confidentiality_html(stratigraphy)}"
            )
            titles.append(stratigraphy_title)

        self.fig = make_subplots(
            rows=1,
            cols=2,
            shared_yaxes=True,
            subplot_titles=tuple(titles),
            column_widths=[0.7, 0.3],
        )

    def get_name(self):
        # Get borehole name
        return self.item.get("name")

    def get_surface_elevation(self):
        return self.item.get("surface_elevation")

    def get_litho_data_frame(self):
        lithology = self.item.get("lithological_description").get("layers")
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
                lambda x: self.format_text_with_linebreaks(x, max_length=50)
            )
        data_frame = InteractiveBoreholeChart.set_nap_height_data_frame(
            self, data_frame
        )
        return data_frame

    def get_strat_data_frame(self):
        stratigraphy = None
        try:
            stratigraphy = self.item.get("stratigraphical_interpretation").get(
                "preferred"
            )
        except Exception as e:
            logger.error(f"Error getting stratigraphy: {e}")
        if not stratigraphy:
            return pd.DataFrame([])
        data_frame = utils.csv_to_data_frame(stratigraphy.get("layers"))
        for col in ["unit", "alt_unit"]:
            data_frame[col] = data_frame[col].apply(
                lambda x: self.format_text_with_linebreaks(x, max_length=50)
            )
        data_frame = InteractiveBoreholeChart.set_nap_height_data_frame(
            self, data_frame
        )
        return data_frame

    def set_nap_height_data_frame(self, data_frame):
        surface = pd.to_numeric(self.surface_elevation, errors="coerce")

        if pd.notna(surface):
            data_frame["top_nap"] = surface - data_frame["top"]
            data_frame["bottom_nap"] = surface - data_frame["bottom"]
        else:
            data_frame["top_nap"] = pd.NA
            data_frame["bottom_nap"] = pd.NA

        data_frame.insert(
            data_frame.columns.get_loc("bottom") + 1,
            "top_nap",
            data_frame.pop("top_nap"),
        )
        data_frame.insert(
            data_frame.columns.get_loc("top_nap") + 1,
            "bottom_nap",
            data_frame.pop("bottom_nap"),
        )

        return data_frame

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
                    lithology += f" ZX"
                if row["clay_admix"]:
                    lithology += f" KX"
                if row["silt_admix"]:
                    lithology += f" SX"
            case _:
                return lithology
        while "  " in lithology:
            lithology.replace("  ", " ")
        return lithology.strip()

    def draw_lithology(self):
        if self.lithology_df.empty:
            return
        self.lithology_df["class"] = self.lithology_df.apply(
            lambda row: f"{self.define_lithology(row)}", axis=1
        )
        logger.debug(f"Unique lithologies: {self.lithology_df['class'].unique()}")
        for lithology in self.lithology_df["class"].unique():
            try:
                df = self.lithology_df[self.lithology_df["class"] == lithology]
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
            except Exception as e:
                logger.error(f"Error drawing lithology: {lithology}")

    def draw_stratigraphy(self):
        if self.stratigraphy_df.empty:
            return
        for stratigraphy, properties in styles.stratigraphy_props.items():
            df = self.stratigraphy_df[self.stratigraphy_df["unit"] == stratigraphy]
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
            title=f"{self.name}{self.get_surface_elevation_html()}{self.get_confidentiality_html(self.item)}",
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

    @staticmethod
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
