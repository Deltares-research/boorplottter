from boorplotter.utils import camelcase_to_snakecase


def read_boris_xml(file_path):
    import geost

    cores = geost.read_xml_boris(file_path)
    cores.data.columns = [camelcase_to_snakecase(col) for col in cores.data.columns]
    return cores
