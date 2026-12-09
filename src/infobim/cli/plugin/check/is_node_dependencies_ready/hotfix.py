from typing import Optional

from infobim.drawing.adapter.dwg_node import DwgNodeScript


def main(root_path: Optional[str] = None) -> int:
    DwgNodeScript.install()
    return 0
