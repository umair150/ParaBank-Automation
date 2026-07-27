import xml.etree.ElementTree as ET
from pathlib import Path


def load_xml(path) -> ET.Element:
    tree = ET.parse(Path(path))
    return tree.getroot()


def element_to_dict(element: ET.Element) -> dict:
    """Converts an ElementTree Element into a plain dict, keyed by
    child tag name. Repeated child tags collapse to the last one seen —
    fine for the flat, non-repeating XML shapes REST responses like
    ParaBank's tend to use."""
    children = list(element)
    if not children:
        return element.text.strip() if element.text else ""
    return {child.tag: element_to_dict(child) for child in children}


def build_xml(root_tag: str, data: dict) -> ET.Element:
    root = ET.Element(root_tag)
    for key, value in data.items():
        child = ET.SubElement(root, key)
        if isinstance(value, dict):
            for sub_key, sub_value in value.items():
                ET.SubElement(child, sub_key).text = str(sub_value)
        else:
            child.text = str(value)
    return root


def save_xml(path, element: ET.Element) -> None:
    ET.ElementTree(element).write(Path(path), encoding="utf-8", xml_declaration=True)
