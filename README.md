# InfoBIM

InfoBIM is the `infobim` command-line package (version 0.20.0) for an OntoBDC project that carries an IfcProject. It registers the files of a project, reads and edits IFC, federates elements, joins a part of that federation into one IFC file, classifies elements into the AECO disciplines, and validates models against IDS requirements.

Author: Elias Magalhães, BrasiData (`elias@brasidata.com`, GitHub [EliasMPJunior](https://github.com/EliasMPJunior)). The engine is [OntoBDC](https://github.com/EliasMPJunior/ontobdc-wip). Vocabularies and the buildingSMART Data Dictionary (bSDD) names ship in [brasidatacenter](https://github.com/EliasMPJunior/brasidatacenter).

The same commands are what the web app at [databim.tech](https://databim.tech) runs. The site is [infobim.org](https://infobim.org).

| Repository | Role |
|---|---|
| [infobim-wip](https://github.com/EliasMPJunior/infobim-wip) | This package: the `infobim` CLI |
| [ontobdc-wip](https://github.com/EliasMPJunior/ontobdc-wip) | Container, dataset, annotation, comment and state-machine engine |
| [brasidatacenter](https://github.com/EliasMPJunior/brasidatacenter) | Ontologies, AECO kinds, bSDD IFC 4.3 names |
| [ontobdc-ddock](https://github.com/EliasMPJunior/ontobdc-ddock) | Application shell |
| [databim.tech](https://github.com/EliasMPJunior/databim.tech) | Web addon `org.infobim` |
| [ontobdc-addon](https://github.com/EliasMPJunior/ontobdc-addon) | Annotation, productivity and brasibim addons |
| [brasibim](https://github.com/EliasMPJunior/brasibim) | Django server |
| [ontobdc-dev](https://github.com/EliasMPJunior/ontobdc-dev) | Development tools behind `infobim dev` |

License: Apache 2.0.

## Install

`pyproject.toml` allows Python `>=3.10`. The required `brasidatacenter>=0.23.0` requires Python `>=3.11`, so a working environment is Python 3.11 or later.

```bash
pip install infobim
```

That installs the console script `infobim = infobim.cli:main` and these dependencies, at the pins in `pyproject.toml`:

| Package | Pin |
|---|---|
| ontobdc | `>=0.31.0` |
| brasidatacenter | `>=0.23.0` |
| openpyxl | `>=3.1` |
| matplotlib | `>=3.8` |
| PyYAML | `>=6.0` |
| textual-datepicker | `>=0.2.4` |
| ezdxf | `>=1.4.4,<2` |
| ifcopenshell | no version pin |
| pytest | `>=8` (imported by ifcopenshell's EXPRESS rule runner) |
| PyMuPDF | `>=1.24` |
| textual | `>=8` |
| textual-image | `>=0.12` |
| pillow | `>=10` |

Optional extras, each adding `PySide6` with no version pin:

| Extra | What it is used for |
|---|---|
| `infobim[2d]` | Qt DXF viewer. `infobim 2d --enable` runs `pip install --upgrade 'infobim[2d]'` in the current interpreter. |
| `infobim[3d]` | Qt Quick 3D IFC viewer opened from the interactive project tree. |
| `infobim[all]` | Both. |

Reading a DWG needs Node.js and npm. `infobim init` installs the npm packages under `src/infobim/drawing/node` (`dwgdxf` 2.1.0), which convert a DWG to a DXF.

From a checkout, `./reinstall.sh` uninstalls `infobim`, deletes `build/`, `dist/` and the egg-info, and runs `pip install -e .`. To develop against the sibling checkouts:

```bash
pip install -e ../brasidatacenter -e ../ontobdc-wip -e .
```

## Output

Every command can be rendered as Rich text (the default), `--json`, or `--html`. `--silent` and `-s` suppress the response. An interactive command (`project --inspect --interactive`) rejects `--json` and `--html`. `infobim` with no arguments, `infobim hello`, `infobim --help` and `infobim -h` print the command tree. `infobim --version` and `infobim -v` print the installed distribution version.

`infobim <command> --help` starts with a few examples ready to be copied, and `infobim <command> --examples` shows complete flows, step by step (`project`, `ifc`, `drawing`, `annotate`, `comment`, `context` and `run`). A rejected invocation says which flag is wrong, or lacks its value, and shows the closest command and the examples.

A project command uses the project of the current directory, or `--global-id` (the IfcProject GlobalId, or the container storage id).

## Quick start

```bash
mkdir ~/obras && cd ~/obras
infobim init
infobim project --create "Hospital Norte"
cd hospital-norte
cp ~/Downloads/estrutura.ifc ~/Downloads/planta.dxf .
infobim project --refresh
infobim project --inspect
infobim project --health
infobim ifc --health --ifc-model-path estrutura.ifc
```

`infobim init` runs OntoBDC's init, then installs the DWG npm packages and, on Windows, writes `InfoBIM-Serve.lnk`, which starts `infobim serve` in that folder.

`infobim serve` listens on `127.0.0.1:8765` until interrupted. `GET /ping` returns JSON with `status`, `app` (`infobim`) and `version`. Any other path returns 404.

## Project

`infobim project --create "<title>"` makes a folder from the title's slug, registers it in the storage index, writes the reserved dataset `.__infobim__/`, and refreshes the project. The folder is made in the current directory. The answer has the `global_id` of the project and the command that inspects it.

```text
hospital-norte/
├── .__ontobdc__/
├── .__infobim__/
│   └── payload/
│       ├── triple/ifc_project.ttl
│       ├── triple/federated_elements.ttl
│       ├── federated/
│       └── cache/
├── .__report__/payload/document/    # markdown from `ifc --health`
├── estrutura.ifc
└── planta.dxf
```

The IfcProject in `payload/triple/ifc_project.ttl` is the project's identity. Its schema is the buildingSMART release URI encoded by the ifcOWL type (default `https://standards.buildingsmart.org/IFC/RELEASE/IFC4_3/`).

| Command | What it does |
|---|---|
| `infobim project --list` | Projects registered in the storage root. |
| `infobim project --inspect` | Tree of the project. |
| `infobim project --inspect --interactive` | Same tree in a Textual screen (`-i`). Keys: e expand all, c collapse all, q quit, arrows, Enter or Space. Opening an IFC file uses the Qt 3D viewer; a drawing uses the Qt 2D viewer. |
| `infobim project --health` | Checks `project_dataset_ready`, `ifc_project_ready`, `ifc_project_schema_ready`, then the OntoBDC container checks. |
| `infobim project --health --config <yaml-or-json>` | Same, and warns when the project does not hold the constraints in that text. |
| `infobim project --refresh` | Reconciles the container and the IfcProject with the folder. |
| `infobim project --update <file.csv\|file.json\|key=value,…>` | Writes metadata from that source. |
| `infobim project --create-dataset "<title>"` | Dataset inside the project. |
| `infobim project --attach [--project-path <path>\|--project <path>] [--config <text>]` | Registers a project copied from elsewhere. Refuses a folder that is not an InfoBIM project. `--config` is copied into the project by the refresh that follows. |
| `infobim project --attach-dataset <folder>` | Registers a folder of the project that carries a dataset's metadata (for example one copied from another container), then refreshes. The refresh warns about datasets it finds and does not register. |
| `infobim project --scan [--root <folder>]` | Scans a tree of folders (the current directory by default) for projects, registered or not, and answers each one's name, description and path relative to the root. A folder that cannot be read is answered apart. |
| `infobim project --delete <storage-id>` | Removes the index entry. The files stay. |
| `infobim project --remote <http(s)-url-of-a-.obdc>` | Downloads that file into the current directory. An existing file of the same name is left in place. |
| `infobim project --entity` | Entities, by dataset. |
| `infobim project --entity <type> --list` | Instances of one type. `IfcElement` is read from the IFC models with ifcopenshell. |
| `infobim project --entity <type> --tree` | Those instances as a tree. |
| `infobim project --entity <type> --dataset` | Ensures the dataset for that type exists. |
| `infobim project --entity <id> --inspect` | One entity. An id no dataset keeps is answered as an IFC element. |
| `infobim project --entity <id> --update <source>` | Changes that entity, or the IFC element with that id. |
| `infobim project --kind <identifier> --list` | IFC elements of one AECO kind. See Classification. |
| `infobim run --fsm <statechart.yaml> [--<parameter> <value>…]` | Runs that state machine on the project. |

Creating, updating and deleting other entity types uses OntoBDC's container entity commands, with `--global-id` instead of `--container`.

## Federation and merge

Federated elements are indexed in `.__infobim__/payload/triple/federated_elements.ttl` (GlobalId, name, IFC class, file, and the site, building, storey and space, each by GlobalId and name). A drawing layout also records the drawing path and the layout name.

| Command | What it does |
|---|---|
| `infobim project --federate --ifc-model-path <model.ifc> --guid <GlobalId>` | Copies one element into `payload/federated`. `IfcRelAssociatesClassification` and the other relationships the machine copies are kept on the copy. |
| `infobim project --federated` | Lists the index. Each class includes bSDD `labels`. |
| `infobim project --federate-new --list` | IFC classes an element can be created as: non-abstract subclasses of `IfcElement` in the project's schema, with bSDD labels. |
| `infobim project --federate-new --ifc-class <IfcClass>` | New element in the federation, with no place in the spatial hierarchy. |
| `infobim project --federated-entities --ifc-class <IfcClass>` | Those elements as a group `federated:<IfcClass>`, with property values and `addableColumns`. |
| `infobim project --federated-export --ifc-class <IfcClass> --language <tag>` | Those elements as an Excel workbook in the cache of the project; the answer has its `relative_path`. |
| `infobim project --federated-columns --ifc-class <IfcClass>` | Property sets that can be added as columns of that table. |
| `infobim project --delete-federated --guid <GlobalId>` | Removes the element from the index and deletes its federated file. |
| `infobim project --guid <GlobalId> --by '[x, y, z]'` | Moves it in the federated file, in metres, in world axes. The orientation stays. |
| `infobim project --guid <GlobalId> --rotation '[r00, r01, r02, r10, r11, r12, r20, r21, r22]'` | Rotates it about its own origin. The origin stays. |

`infobim project --merge-federated` writes one IFC file for a scope of the federation and validates it against its schema and EXPRESS rules (`ifcopenshell.validate`, `express_rules=True`). A file that fails is deleted. The response `content.file` is the path relative to the project. A scope with no element fails.

The scope is one of:

```bash
infobim project --merge-federated --guid <site-or-building-or-storey-or-space-GlobalId>
infobim project --merge-federated --guid <GlobalId> --direct
infobim project --merge-federated --direct
infobim project --merge-federated --guid <GlobalId> --ifc-class IfcBeam
infobim project --merge-federated --guid <GlobalId> --direct --ifc-class IfcBeam
infobim project --merge-federated --direct --ifc-class IfcBeam
```

- `--guid` is every federated element under that spatial node.
- `--guid` and `--direct` is only the elements whose last place is that node (a storey's elements that are in none of its spaces).
- `--direct` with no `--guid` is the elements that are in no place.
- `--ifc-class` keeps one IFC class. The class name is letters and digits.
- `--guid` or `--direct` is required. The flags can be combined and are not repeated.

The cache file is named `<place-or-unplaced>[-<IfcClass>][-direct].<signature>.ifc`. A later join of the same scope replaces that scope's file and leaves the files of other scopes.

## IFC

`infobim ifc --health [--ifc-model-path <model.ifc>]` checks each model the RO-Crate declares, or the one file named. It does not repair the model. Each check records why it failed. The checks are: model declared, writable and readable; IfcProject in sync with the project; units; geometric representation context; shape representation contexts; spatial structure (`IfcProject` → `IfcSite` → `IfcBuilding` → `IfcBuildingStorey`); object placements; then the schema and EXPRESS rules. The markdown report is written under `.__report__/payload/document/`, created when the project has no report dataset. The file name is the model path with `/` replaced by `__`, plus `.md`.

| Command | What it does |
|---|---|
| `infobim ifc --guid <GlobalId> --inspect [--ifc-model-path <model.ifc>]` | One element: class, attributes (with bSDD labels), and the fields the facade allows. |
| `infobim ifc --guid <GlobalId> --update <json\|csv\|key=value,…>` | Writes the editable facade fields (name, description, tag). An empty value clears the attribute. |
| `infobim ifc --guid <GlobalId> --pset [<set name>]` | Property sets and quantity sets, with bSDD labels. |
| `infobim ifc --guid <GlobalId> --pset <set> --update '<json or name=value>'` | Changes one set. An empty text removes a property. |
| `infobim ifc --ifc-class <class> --describe [--schema IFC2X3\|IFC4\|IFC4X3]` | Attributes and applicable property/quantity sets from the schema and ifcopenshell templates. Schema defaults to `IFC4`. No project is required. |
| `infobim ifc --guid <IfcProject GlobalId> --ifc-model-path .__infobim__ --units` | Unit fields of the IfcProject descriptor (`LENGTHUNIT` and the rest of `IfcUnitEnum` except `USERDEFINED`). |
| `infobim ifc --guid <IfcProject GlobalId> --ifc-model-path .__infobim__ --units --update '<json>'` | Sets or clears those units in `ifc_project.ttl`. A symbol the unit type does not offer is refused. Derived units are left as they are. |

The same `--guid` commands read and write the IfcProject when `--ifc-model-path` is `.__infobim__`. Changes go to `ifc_project.ttl`, not to an IFC file. A quantity set, or a property that is not a single value, is refused.

## ICS visualization rules

An Information Color Specification (`.icsx`) is an IDS-like file for visualization: each rule names which elements are shown and, optionally, the color and transparency they take. Unmatched elements are hidden. When several rules match, the first rule wins. The format is specified in [docs/ics.md](docs/ics.md).

```bash
infobim ics --validate cores-por-fase.icsx
infobim ics --list
infobim ics --evaluate cores-por-fase.icsx --ifc-model-path model.ifc
infobim ics --evaluate cores-por-fase.icsx --federated
infobim ics --from-element --guid ELEMENT_GUID
infobim ics --create cores-por-fase.icsx --document DOCUMENT_JSON
```

`--inspect` returns the file as JSON. `--update` replaces the file from that JSON. Evaluation answers the matched elements of each rule, the resolved color of each shown element, the hidden GlobalIds, and the legend.

## IDS validation

IDS validation checks the IFC models of a project against the `.ids` requirement files in that project: the information a contract or an edital asks the models to carry.

```bash
infobim ids --validate walls-need-phase.ids
infobim ids --list
infobim ids --evaluate walls-need-phase.ids --ifc-model-path model.ifc
infobim ids --evaluate walls-need-phase.ids --federated
infobim ids --from-element --guid ELEMENT_GUID
infobim ids --create walls-need-phase.ids --document DOCUMENT_JSON
```

`--evaluate` answers, for each specification, the elements its applicability catches, which pass, which fail, and `missing` on each failing element.

## bSDD

Class, attribute, property and property-set labels come from the IFC 4.3 buildingSMART Data Dictionary packaged in brasidatacenter (`brasidatacenter.tool.adapter.ifc_terms`, directory `third_party/bsdd_ifc_4_3`). Languages are `en`, `pt-br` and `es-es`. A name the dictionary has not translated is omitted. Terms the dictionary does not name, and English names it splits mid-word, are taken from brasidatacenter's `ifc_terms.ttl` first.

Those labels are returned by `project --federated`, `project --federate-new --list`, `project --federated-entities`, `ifc --describe`, `ifc --inspect` and `ifc --pset`.

`infobim context --entity <term> --describe` returns the published facade, or the IFC4 class definition, or a search of AECO kinds and IFC class names (`kind` is `facade`, `definition` or `search`). `infobim context --entity <term> --inspect` resolves an IFC class name to its IFC4 ifcOWL URI.

## Disciplines

Elements are classified into the 11 disciplines of the AECO taxonomy:

| Discipline | Name |
|---|---|
| Architectural | Arquitetura |
| Facade | Fachada |
| Structural | Estrutura |
| MEP | Instalações (MEP) |
| Mechanical | Mecânica |
| Electrical | Elétrica |
| Plumbing | Hidráulica |
| Lighting | Iluminação |
| FireLifeSafety | Segurança contra incêndio |
| Masterplan | Plano diretor |
| Civil | Civil |

Coordination lists the federated elements under these disciplines.

## Classification

`infobim context --kind --inspect` lists the AECO kinds whose elements can be listed: identifier, and the names and plurals in each language. `infobim project --kind <identifier> --list` returns the IFC elements that match a criterion the kind's binding states: a predefined type, a material name (`requiresIfcMaterial`, matched to the IfcMaterial of the element's material associations), or a property with an expected value or a list of forbidden values (`ifcPropertyCriterion`). A kind with no criterion of its own is not guessed: the command warns with how many elements of the bound IFC class the model has, and lists none.

`infobim drawing --view <sheet.dxf|sheet.dwg>` finds the views on a sheet and classifies each one as a plan, section, elevation or detail from its title, labels and markers. A view none of the rules recognise stays unclassified. A DWG is converted to DXF by the Node script first. When the DXF already exists:

```bash
infobim drawing --view <sheet.dwg> --dxf <converted.dxf>
```

Federating one layout:

```bash
infobim drawing --view <sheet.dxf> --federate-view "<title>" --storey <storey-GlobalId> --layout <Model-or-sheet-name> --regions '<json>'
```

`--regions` is a JSON array of `{minX, minY, maxX, maxY}`. A sheet viewport also needs `paperPerModel`. A DWG is federated from the DXF it was converted into (`--view` plus `--dxf`, with the same federate flags).

## Drawing sheets

A sheet template is the entity `SheetTemplate`. It holds a clean DXF with the frame and the title block, the paper size, and the ATTDEF tags read from that DXF. The ontology ships with InfoBIM; registering a template copies it into the project, creates the dataset of the entity, and writes the triples in that dataset's `payload/triple` and in the reserved index `payload/triple/sheet_templates.ttl`. The template is edited with the other entities (`infobim project --entity <id> --inspect|--update`). There is no Federate action for a template.

```bash
infobim drawing --sheet-template --register template.dxf --name "A3 title block" --paper-size A3
infobim drawing --sheet-template --list
infobim project --entity SheetTemplate --list
```

A drawing sheet is created from one template in the federated IFC. `IfcDocumentInformation` has no GlobalId, so the sheet is an `IfcAnnotation` associated with an `IfcDocumentInformation` and an `IfcDocumentReference` to the template DXF. Paper size, discipline, scale, revision and title-block values are property sets `EPset_Sheet` and `EPset_TitleBlock`. Sheets are indexed in `payload/triple/federated_sheets.ttl`, apart from the spatial federation. Placing model views on the sheet is not in this version; `EPset_SheetViews` is reserved for that.

```bash
infobim drawing --drawing-sheet --create --template <template-id> --number A-001 --title "Ground floor plan" --discipline Architectural --revision A --scale 1:100
infobim drawing --drawing-sheet --guid <sheet-GlobalId> --update '{"DATE":"2026-01-15","RESPONSIBLE":"A. Designer"}'
infobim drawing --drawing-sheet --guid <sheet-GlobalId> --generate
```

`--generate` writes the template DXF with the title block attributes filled. A sample A3 template is packaged at `infobim/drawing/fixture/a3_sheet_template.dxf`.

## Annotations, comments, 2D

`infobim annotate` is OntoBDC's annotation commands, with `--global-id` as the project selector. Annotations are stored by `AnnotationCsvRepository`.

```bash
infobim annotate --list [--type <type>] [--open]
infobim annotate --export excel --type <type> [--only <id>|<id>…] [--output <file>] [--language en|pt-br|es-es]
```

`--only` is global ids separated by `|`. `--language` defaults to `en`. Point creation opens the Qt viewer on a DXF of the project; the arguments are OntoBDC's point-creation command. The other annotate commands (create, update, clear, delete geometry, move, restore, shape, style, view) are the OntoBDC ones, with `--global-id` in place of `--container`.

```bash
infobim comment --guid <id> --create "<text>" [--author <name>] [--reply-to <comment-id>]
```

`--list`, `--update` and `--delete` are the matching OntoBDC comment commands. An IFC element that no dataset keeps has its thread in `.__infobim__/payload/triple/comment_<GlobalId>.ttl`.

`infobim dev` forwards to the `ontobdc-dev` tools, with the test repository name `infobim`.

## Source layout

```text
src/infobim/
├── cli/        init, serve, version, welcome
├── project/    project, federation, merge
├── ifc/        elements, health, property sets, units
├── ics/        Information Color Specification (.icsx)
├── ids/        Information Delivery Specification (.ids)
├── drawing/    view discovery, DWG to DXF (drawing/node)
├── context/    entity and kind lookup
├── annotate/   annotation commands and CSV store
├── comment/    comments, including on IFC elements
├── _2d/        Qt DXF viewer (package infobim[2d])
├── 2d/         proxy so the loader sees the component name "2d"
├── _3d/        Qt Quick 3D IFC viewer (package infobim[3d])
├── run/        infobim run --fsm
├── dev/        proxy to ontobdc-dev
└── shared/
legacy/         earlier code, not installed
test/           pytest suite (testpaths in pyproject.toml)
```

Commands are discovered under `infobim/<component>/plugin/command`. The installed package is `src/infobim` only. `legacy/` is not on that path. The offline IFCX HTML viewer under `legacy/_3d/asset` is described in that directory's README. The 3D viewer this package opens is `src/infobim/_3d`.

## Tests

From this repository, with pytest, InfoBIM, OntoBDC and brasidatacenter installed:

```bash
PYTHONPATH="$PWD/src:$PWD" python -m pytest -q test/e2e
PYTHONPATH="$PWD/src:$PWD" python -m pytest -q test/unit
```

End-to-end tests run the `infobim` executable in a subprocess with `--json`. See `test/e2e/README.md` and `test/e2e/annotate/README.md`. The queue-panel suite covers `project --inspect`, `--refresh`, `--federated`, `--federated-spreadsheets`, `--entity`, `--entity Day --list`, `--move`, `annotate --list` and `context --entity IfcProject --inspect`. The startup suite covers `project --list --json`, `init --json` and `project --attach --project-path <path> --json --config` with the multiline YAML body dDock passes.
