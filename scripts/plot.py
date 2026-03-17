import json

from boorplotter.interactive import InteractiveBoreholeChart
from boorplotter.read import read_boris_xml

cores = read_boris_xml(r"c:\src\geost\tests\data\xml\test_boris_xml.xml")
json_file = r"c:\Users\knaake\OneDrive - Stichting Deltares\Documents\projects\deltares_tno_software\plotly_borehole\b32a0335.json"

with open(json_file, "r") as f:
    data = json.load(f)

test = InteractiveBoreholeChart.from_collection(cores, "VC21-9")
test.create()
# chart = InteractiveBoreholeChart.from_dict(data[0])
# chart.create()
print(2)
