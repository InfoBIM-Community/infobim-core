"""The Node script that converts a DWG into a DXF, the Node.js runtime that runs it and the npm packages it needs."""

import hashlib
import os
import platform
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from typing import ClassVar, Dict, List
from pathlib import Path


class DwgNodeScript:
    DIRECTORY: ClassVar[Path] = Path(__file__).resolve().parent.parent / "node"
    SCRIPT_NAME: ClassVar[str] = "dwg_to_dxf.mjs"
    PACKAGE: ClassVar[str] = "dwgdxf"
    INSTALL_TIMEOUT: ClassVar[int] = 600
    CONVERT_TIMEOUT: ClassVar[int] = 300
    # The Node.js that runs the conversion is always this one, kept inside the package, so the result does not depend on
    # what the machine has installed, or on whether its PATH has it.
    NODE_VERSION: ClassVar[str] = "v22.11.0"
    NODE_DOWNLOAD: ClassVar[str] = "https://nodejs.org/dist"
    RUNTIME_DIRECTORY: ClassVar[Path] = DIRECTORY / "runtime"
    DOWNLOAD_TIMEOUT: ClassVar[int] = 300
    NODE_SYSTEMS: ClassVar[Dict[str, str]] = {"Darwin": "darwin", "Linux": "linux", "Windows": "win"}
    NODE_MACHINES: ClassVar[Dict[str, str]] = {"arm64": "arm64", "aarch64": "arm64", "x86_64": "x64", "amd64": "x64"}

    @classmethod
    def is_required(cls) -> bool:
        """Whether this machine converts a DWG with Node.js. In the browser (Python on WebAssembly) there are no processes: the browser converts the DWG and hands the DXF in."""
        return platform.system() != "Emscripten"

    @classmethod
    def is_installed(cls) -> bool:
        return cls.is_runtime_installed() and (cls.DIRECTORY / "node_modules" / cls.PACKAGE / "package.json").is_file()

    @classmethod
    def is_runtime_installed(cls) -> bool:
        return cls._node_path().is_file() and cls._npm_path().is_file()

    @classmethod
    def install(cls) -> None:
        if not cls.is_runtime_installed():
            cls.install_runtime()
        cls._run([str(cls._npm_path()), "install", "--no-audit", "--no-fund"], cls.INSTALL_TIMEOUT, "npm install")
        if not cls.is_installed():
            raise RuntimeError(f"npm install finished but '{cls.PACKAGE}' is not in {cls.DIRECTORY / 'node_modules'}.")

    @classmethod
    def install_runtime(cls) -> None:
        """Download the Node.js (with npm) of ``NODE_VERSION`` for this machine, check it against the published checksum and unpack it."""
        name: str = cls._runtime_name()
        archive: str = f"{name}.zip" if cls._is_windows() else f"{name}.tar.gz"
        base: str = f"{cls.NODE_DOWNLOAD}/{cls.NODE_VERSION}"
        checksums: str = cls._download(f"{base}/SHASUMS256.txt").decode("utf-8")
        expected: List[str] = [line.split()[0] for line in checksums.splitlines() if line.strip().endswith(f"  {archive}")]
        if len(expected) != 1:
            raise RuntimeError(f"{base}/SHASUMS256.txt has {len(expected)} checksums for {archive}, and it has to have exactly one.")
        content: bytes = cls._download(f"{base}/{archive}")
        found: str = hashlib.sha256(content).hexdigest()
        if found != expected[0]:
            raise RuntimeError(f"The download of {archive} is corrupted: its SHA-256 is {found}, and it has to be {expected[0]}.")

        cls.RUNTIME_DIRECTORY.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=cls.RUNTIME_DIRECTORY) as work:
            package: Path = Path(work) / archive
            package.write_bytes(content)
            if cls._is_windows():
                with zipfile.ZipFile(package) as zipped:
                    zipped.extractall(work)
            else:
                with tarfile.open(package) as tarred:
                    tarred.extractall(work, filter="data")
            unpacked: Path = Path(work) / name
            if not unpacked.is_dir():
                raise RuntimeError(f"{archive} does not have the directory {name}.")
            target: Path = cls.RUNTIME_DIRECTORY / name
            if target.exists():
                raise RuntimeError(f"{target} exists, and the Node.js in it is incomplete: remove it and run 'infobim init' again.")
            os.replace(unpacked, target)
        if not cls.is_runtime_installed():
            raise RuntimeError(f"The Node.js unpacked into {cls.RUNTIME_DIRECTORY / name} has no node and npm.")

    @classmethod
    def convert(cls, source: Path, destination: Path) -> None:
        if not cls.is_required():
            raise RuntimeError(f"A DWG is not converted here: the browser converts {source.name} and hands its DXF in with --dxf.")
        if not cls.is_installed():
            raise RuntimeError(
                f"The npm package '{cls.PACKAGE}' or the Node.js that runs it is not installed in {cls.DIRECTORY}. Run 'infobim init' to install them."
            )
        cls._run(
            [str(cls._node_path()), cls.SCRIPT_NAME, str(source), str(destination)],
            cls.CONVERT_TIMEOUT,
            f"DWG conversion of {source.name}",
        )
        if not destination.is_file():
            raise RuntimeError(f"DWG conversion of {source.name} produced no file.")

    @classmethod
    def _is_windows(cls) -> bool:
        return platform.system() == "Windows"

    @classmethod
    def _runtime_name(cls) -> str:
        system: str | None = cls.NODE_SYSTEMS.get(platform.system())
        machine: str | None = cls.NODE_MACHINES.get(platform.machine().lower())
        if system is None or machine is None:
            raise RuntimeError(f"There is no Node.js to install for {platform.system()} on {platform.machine()}.")
        return f"node-{cls.NODE_VERSION}-{system}-{machine}"

    @classmethod
    def _runtime_root(cls) -> Path:
        return cls.RUNTIME_DIRECTORY / cls._runtime_name()

    @classmethod
    def _node_path(cls) -> Path:
        return cls._runtime_root() / ("node.exe" if cls._is_windows() else "bin/node")

    @classmethod
    def _npm_path(cls) -> Path:
        return cls._runtime_root() / ("npm.cmd" if cls._is_windows() else "bin/npm")

    @classmethod
    def _download(cls, url: str) -> bytes:
        print(f"Downloading {url}", file=sys.stderr)
        with urllib.request.urlopen(url, timeout=cls.DOWNLOAD_TIMEOUT) as response:
            return response.read()

    @classmethod
    def _run(cls, command: List[str], timeout: int, what: str) -> None:
        result: subprocess.CompletedProcess[str] = subprocess.run(
            command,
            cwd=cls.DIRECTORY,
            # npm and the scripts it runs look for `node` on the PATH: it has to be the one of the runtime.
            env={**os.environ, "PATH": f"{cls._node_path().parent}{os.pathsep}{os.environ['PATH']}"},
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"{what} failed (exit {result.returncode}). "
                f"stdout: {result.stdout.strip()}; stderr: {result.stderr.strip()}"
            )
