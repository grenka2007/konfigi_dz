"""Чтение файла конфигурации и вывод XML 1.0 в UTF-8."""

import argparse
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from translator import translate


def element(value):
    """Каждому значению соответствует XML-элемент с именем типа."""
    if isinstance(value, dict):
        node = ET.Element("dict")
        for key, child in value.items():
            entry = ET.SubElement(node, "entry", key=key)
            entry.append(element(child))
    elif isinstance(value, list):
        node = ET.Element("array")
        node.extend(element(child) for child in value)
    else:
        node = ET.Element("number" if isinstance(value, int) else "string")
        node.text = str(value)
    return node


def main():
    parser = argparse.ArgumentParser(description="Конфигурация → XML")
    parser.add_argument("-i", "--input", required=True, type=Path,
                        help="путь к файлу конфигурации UTF-8")
    path = parser.parse_args().input
    try:
        value = translate(path.read_text(encoding="utf-8-sig"))
        root = element(value)
        ET.indent(root)
        data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        sys.stdout.buffer.write(data.replace(b"\r", b"&#13;") + b"\n")
    except (ValueError, OSError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
