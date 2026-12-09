from typing import Optional

from infobim.drawing.adapter.dwg_node import DwgNodeScript


def main(root_path: Optional[str] = None) -> int:
    return 0 if not DwgNodeScript.is_required() or DwgNodeScript.is_installed() else 1
