# Boorplotter

Python package to create interactive logs of geological boreholes obtained from BORIS XML
files. The original code was developed by TNO but is adapted here to be used from [GeoST](https://deltares-research.github.io/geost/index.html) objects.

## Installation

Currently not available via PyPi so installation can be done by installing from GitHub
directly:

With `Pixi`:
```
pixi add --git https://github.com/Deltares-research/boorplottter.git boorplotter --pypi
```

Or with `pip`:
```
pip install https://github.com/Deltares-research/boorplottter.git
```


## Usage
```python
from boorplotter.interactive import InteractiveBoreholeChart
from boorplotter.read import read_boris_xml

cores = read_boris_xml("boris_file.xml")

plot = InteractiveBoreholeChart.from_collection(cores, "VC21-9") # Select a borehole to plot
plot.create() # This automatically opens a browser page with the plot

plot.fig.write_image("VC21-9_log.png")
```