# InfoBIM

**Open-source data control for engineering projects.**

InfoBIM turns a folder of engineering project files (IFC models, DWG/DXF drawings, PDFs, spreadsheets) into an organized, checkable project, so people, scripts and AI work on the same trusted information, without changing software or converting files.

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![PyPI](https://img.shields.io/pypi/v/infobim.svg)](https://pypi.org/project/infobim/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.22857432.svg)](https://doi.org/10.5281/zenodo.22857432)

**Get started:** `pip install brasidatacenter ontobdc infobim` · [Quickstart](#quickstart) · [Try it in the browser](https://databim.tech) · [Website](https://infobim.org)

---

## Why InfoBIM

On a real job, project information lives in dozens of files from different companies and tools. Nobody is quite sure which model is current, what a drawing refers to, or whether a delivery meets the client's requirements. Adding AI on top makes it worse: it answers confidently over data nobody has checked.

InfoBIM fixes the ground the work stands on:

- **Know what you have.** One command registers every file of the job with its type and identity, and shows what each IFC model contains, from the IfcProject down, without opening an authoring tool.
- **Check before you deliver.** `infobim project --health` runs the project's checks (project identity, units, spatial structure, placements…) and repairs what is safe to repair. Checking models against client requirements (IDS) is on the roadmap.
- **Let scripts and AI work safely.** Every command answers in JSON. Actions run through declared steps and checks, so automation and AI agents act on verified data and their results can be verified too.

Your files stay where they are, in their original formats. InfoBIM adds a small, open, machine-readable layer next to them.

## Who it's for

- **BIM coordinators and document controllers** who receive models and drawings from many parties and need to know what arrived and whether it's OK.
- **Engineering and construction firms** that want automation and AI on project data, with answers they can check.
- **Developers** building tools, scripts or AI agents over project files who need a stable, queryable view of a project instead of re-parsing IFC and DXF every time.

## What it looks like

```bash
pip install brasidatacenter ontobdc infobim

infobim init                               # this folder now holds your projects
infobim project --create "Hospital Norte"  # a new project, ready to use
cd hospital-norte && cp ~/Downloads/estrutura.ifc ~/Downloads/planta.dxf .
infobim project --refresh                  # register the new files
infobim project --health                   # is everything consistent?
infobim project --inspect --json           # the same answer, for your script or agent
```

The same CLI runs in the browser at [databim.tech](https://databim.tech).

## What makes it different

- **No lock-in.** Files stay in IFC, DWG/DXF, PDF, XLSX. Nothing is imported into a proprietary database.
- **Rules first, AI where it helps.** Formal rules stay formal and calculations stay verifiable. AI is used for interpretation and language, not as the source of truth.
- **Open standards underneath.** IFC, IDS, SHACL, RDF/SPARQL, ISO 21597 (ICDD) and RO-Crate. If InfoBIM disappeared tomorrow, your project description would still be readable.
- **Open source.** Apache 2.0, built in the open, backed by applied research.

---

## How it's built

InfoBIM is the building-information layer of the **OntoBDC** ecosystem:

- **[OntoBDC](https://pypi.org/project/ontobdc/)** is the generic engine. It handles containers, datasets, the storage index, the RO-Crate and Data Package manifests, health checks and state machines.
- **InfoBIM** adds only what depends on IFC and buildingSMART semantics.

The shared vocabularies (AECO kinds, file encodings, facades) come from the
[brasidatacenter](https://pypi.org/project/brasidatacenter/) package and are looked up by the IRI they are published at.

## Install

InfoBIM needs **Python 3.11 or later**, which `brasidatacenter` requires.
Install its two sibling packages first, then InfoBIM:

```bash
pip install brasidatacenter ontobdc infobim
```

To work on the code, install the three repositories in editable mode in one
virtual environment (`reinstall.sh` does it for InfoBIM):

```bash
pip install -e ../brasidatacenter -e ../ontobdc-wip -e .
```

Optional extras:

| Extra | What it adds |
|---|---|
| `infobim[2d]` | The 2D drawing viewer (PySide6), used to pick points on a drawing. `infobim 2d --enable` installs it into the running environment. |
| `infobim[3d]` | The 3D viewer (PySide6). |
| `infobim[all]` | Both. |

To read **DWG** drawings, install Node.js with npm. `infobim init` installs the
`dwgdxf` npm package that converts a DWG into a DXF.

## Quickstart

```bash
mkdir ~/obras && cd ~/obras
infobim init                              # makes this folder a storage root

infobim project --create "Hospital Norte"   # creates and registers ./hospital-norte
cd hospital-norte

cp ~/Downloads/estrutura.ifc ~/Downloads/planta.dxf .
infobim project --refresh                 # registers the new files in the project

infobim project --inspect                 # what the project holds, from its IfcProject down
infobim project --entity                  # the entities the project holds, by dataset
infobim project --health                  # every check the project must pass
infobim project --list                    # (from anywhere under the root) every project
```

Every command answers in JSON with `--json`. This is how databim.tech reads
the answers.

## Concepts

### Storage root

`infobim init` makes a folder a **storage root** by creating a
`.__ontobdc__/` directory in it:

- `config.yaml` is the marker that identifies the root.
- `storage.ttl` is the index of the projects registered under the root.

Commands find the root by walking up from the current directory to that
marker. A root can be moved, or created in one file system and opened in
another (for example, created in the browser and opened on disk): the
locations recorded in the index are read relative to where the root is now.
A recorded location outside the root is an error, not something silently
tolerated.

### Project

A project is an **OntoBDC container**, a folder registered in the root's index,
that carries InfoBIM's **reserved dataset**, `.__infobim__/`. That dataset
holds the IfcProject declaration. The IfcProject's GlobalId is the project's
identity.

```text
hospital-norte/
├── .__ontobdc__/
│   ├── container.ttl             the container's metadata and its datasets
│   ├── ro-crate-metadata.json    every file of the project, with its media type
│   └── datapackage.json          the tabular files, for frictionless
├── .__infobim__/                 the reserved InfoBIM dataset
│   ├── .__ontobdc__/dataset.ttl
│   └── payload/
│       ├── triple/ifc_project.ttl    the IfcProject (GlobalId, name)
│       └── linkset/dataset_facade.ttl
├── estrutura.ifc
└── planta.dxf
```

`--create <name>` takes a **name**. The project goes into a subfolder named
after its slug (`"Hospital Norte"` → `hospital-norte/`) under the current
storage root. Creating a project also refreshes it, so a new project already
passes `project --health`.

### Choosing the project a command acts on

Every project command acts on:

- the project of the **current directory**, or
- the project whose IfcProject GlobalId is given with `--global-id <GlobalId>`.

### Refresh

`infobim project --refresh` brings a project in line with its folder, in two
stages:

1. **OntoBDC's container refresh.** It checks the container and each of its
   datasets, repairing what fails. It removes stray files. It rewrites the
   Data Package and the RO-Crate, so files added, changed or removed are
   recorded. A dataset still unhealthy after its repair **fails the refresh**,
   naming the dataset and the checks it fails.
2. **InfoBIM's project refresh.** It reconciles the reserved dataset and the
   IfcProject on top of the refreshed container.

Each file is recorded in the RO-Crate with a media type (`encodingFormat`):

- For the domain's own formats, it is the one the AECO ontology declares:
  `application/x-step` for IFC, `image/vnd.dxf` for DXF.
- For any other file, it is the type built into Python.
- An extension that neither knows gets no media type.

The result is the same on every machine.

## Commands

| What | Command |
|---|---|
| Make the current folder a storage root | `infobim init` |
| Show the version | `infobim --version` |
| Create a project under the current root | `infobim project --create "<name>"` |
| List the registered projects | `infobim project --list` |
| Show what a project holds | `infobim project --inspect` |
| The same, in an interactive tree (Textual) | `infobim project --inspect --interactive` |
| Check a project's health | `infobim project --health` |
| Register a project's files after they change | `infobim project --refresh` |
| Write metadata from a source | `infobim project --update <file.csv \| file.json \| key=value,…>` |
| Create a dataset inside a project | `infobim project --create-dataset "<title>"` |
| Register a project copied from elsewhere | `infobim project --project-path <path> --attach` |
| Unregister a project (its files stay) | `infobim project --delete <GlobalId>` |
| Look a term up in the ontology dictionary | `infobim context --term "<term>" --inspect` |
| Create IFC elements of the kind a term names, at points picked on a drawing | `infobim ifc --term "<term>" --point <drawing.dxf\|.dwg> [--ifc-model-path <model.ifc>]` |
| Install the 2D extra | `infobim 2d --enable` |
| Run the development tools (tests, …) of `ontobdc-dev` | `infobim dev …` |

Every project command also accepts `--global-id <GlobalId>` instead of the
current directory, and `--json` for a machine-readable answer. `infobim --help`
lists every command with its flags.

`infobim ifc --point` opens the drawing in the 2D viewer to pick the points. It
creates the elements in the model `--ifc-model-path` names. Without it, they
go into the project's own model, named after its IfcProject GlobalId; that
model is created and declared in the project if it does not exist yet.

## Source layout

```text
src/infobim/
├── cli/        entry point, init, --version, the welcome screen
├── project/    project lifecycle: create, list, inspect, health, refresh, update, attach, delete
├── ifc/        IFC elements: creation from points, IFC model bootstrap
├── drawing/    drawings: DXF reading, DWG → DXF through a Node script
├── context/    the ontology dictionary command
├── 2d/, _2d/   the 2D viewer (optional PySide6 extra) and its proxy
├── _3d/        the 3D viewer (optional PySide6 extra)
├── dev/        proxy to the ontobdc-dev tools
└── shared/     configuration shared by the components
legacy/         earlier implementation and its test suite, kept for reference; not packaged
```

Each component follows OntoBDC's plugin layout: `plugin/command/`,
`plugin/parameter/`, `plugin/check/` (with a `check.py` and its `hotfix.py`),
`plugin/capability/`, `plugin/machine/` (state machines in YAML), `adapter/` and
`domain/`. The CLI discovers commands from these folders.

## Tests

Tests run through the `ontobdc-dev` tools:

```bash
infobim dev test          # the InfoBIM test suite
infobim dev test --e2e    # the end-to-end tests, which run the real infobim executable
```

The previous end-to-end suite now lives under `legacy/test/` with the earlier
implementation. The active suite under `test/` is being rebuilt.

## Professional support

Rolling InfoBIM out across an engineering firm? Implementation and support are available: [elias@brasidata.com](mailto:elias@brasidata.com).

## Cite

Magalhães da Paixão Junior, E., & de Mattos Nascimento, D. L. (2026). *InfoBIM* [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.22857431

## License

Apache License 2.0.
