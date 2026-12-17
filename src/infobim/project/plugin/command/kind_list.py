import unicodedata
from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Set, Tuple

from brasidatacenter.tool.adapter.kind_search import kind_bindings
from ontobdc.cli.domain.model.command import CliCommandMetadata
from ontobdc.cli.domain.port.command import CliCommandPort
from ontobdc.cli.domain.request.command import CliCommandRequest
from ontobdc.cli.domain.response.command import CommandResponse

from infobim.ifc.adapter.element import IfcElementEntity
from infobim.ifc.adapter.models import IfcProjectModels
from infobim.project.adapter.contract import ProjectGuard


class ProjectKindListCommand(CliCommandPort):
    """
    List the IFC elements of a project that are of a kind of the AECO taxonomy: ``infobim project --kind <identifier> --list``.

    A binding filters only when it has a criterion of its own: a predefined type, a material name, or a property with either
    an expected value or a list of forbidden values. The elements of that IFC class that satisfy every criterion of the
    binding are answered in the shape of the listing of the entities of a container. A kind whose bindings state no criterion
    is not guessed: the answer says how many elements of the bound IFC class the models have, and lists none. When the
    binding says the material is a fallback, a predefined type that matches (on the element, or else on its type object)
    needs no material, another predefined type is not the kind, and the material applies only when both are unset,
    NOTDEFINED or USERDEFINED. Reading IFC needs ``ifcopenshell``.
    """

    METADATA: CliCommandMetadata = CliCommandMetadata(
        id="project_kind_list",
        logical_component="project",
        description="List the IFC elements of an InfoBIM project that are of a kind of the AECO taxonomy.",
        arguments=[
            {
                "accepts": ["--global-id"],
                "valued": True,
                "parameter": "global_id",
                "description": (
                    "Select the project by the GlobalId carried by its IfcProject. When omitted, resolve the project from "
                    "the current working directory."
                ),
                "type": "str",
            },
            {
                "accepts": ["--kind"],
                "valued": True,
                "parameter": "kind_id",
                "description": "The identifier of the kind in the AECO taxonomy, such as Porta.",
                "type": "str",
            },
            {
                "accepts": ["--list"],
                "description": "List the elements of the project that are of the kind.",
                "usage": "infobim project --kind <identifier> --list [--global-id <project-global-id>]",
            },
        ],
    )

    COMPONENT: ClassVar[str] = "project"
    LIST_FLAG: ClassVar[str] = "--list"
    KIND_FLAG: ClassVar[str] = "--kind"
    SELECTOR_FLAG: ClassVar[str] = "--global-id"
    PROJECT_PATH_KEY: ClassVar[str] = "container_path"
    KIND_KEY: ClassVar[str] = "kind_id"
    BINDING_KEYS: ClassVar[Tuple[str, ...]] = (
        "class",
        "predefined",
        "when_undefined",
        "materials",
        "material_fallback",
        "properties",
    )
    UNDECIDED_PREDEFINED: ClassVar[Tuple[str, ...]] = ("NOTDEFINED", "USERDEFINED")
    PROPERTY_KEYS: ClassVar[Tuple[str, ...]] = ("name", "equals", "forbidden")

    @staticmethod
    def accepts(args: List[str]) -> bool:
        """
        Match the listing of the elements of a kind at the CLI routing stage.
        """
        if not args or args[0] != ProjectKindListCommand.COMPONENT:
            return False

        return ProjectKindListCommand._matches(args[1:])

    def __init__(self, request: CliCommandRequest) -> None:
        self._request: CliCommandRequest = request

    def check(self) -> bool:
        """
        Check if the command is valid.
        Returns True if the command is valid, False otherwise.
        """
        if not self._matches(self._request.command_args):
            return False

        project_path: Any = self._request.context.get_parameter_value(self.PROJECT_PATH_KEY)
        if not isinstance(project_path, str) or not project_path.strip():
            return False

        ProjectGuard.guard(
            Path(project_path).expanduser().resolve(),
            self._request.context.root_path,
        )

        return True

    def run(self) -> CommandResponse:
        """
        Read the elements of the kind in the models of the project.

        Raises:
            LookupError: the kind is not in the taxonomy or is bound to no IFC class, or the project's RO-Crate cannot be read.
            RuntimeError: ifcopenshell, which reading an IFC model needs, is not installed, or it cannot read material associations.
            ValueError: a binding does not carry the criterion fields, or a property criterion has no expected value and no forbidden values.
        """
        try:
            import ifcopenshell
            import ifcopenshell.util.element
        except ModuleNotFoundError as error:
            if error.name != "ifcopenshell":
                raise
            raise RuntimeError("Reading IFC models needs ifcopenshell, which is not installed here.") from error

        context: Any = self._request.context
        project_path: Path = Path(str(context.get_parameter_value(self.PROJECT_PATH_KEY))).expanduser().resolve()
        kind: str = str(context.get_parameter_value(self.KIND_KEY))
        bindings: List[Dict[str, Any]] = kind_bindings(kind)
        self._validated(bindings)
        selective: List[Dict[str, Any]] = [binding for binding in bindings if self._has_criterion(binding)]
        covered: Set[str] = {binding["class"] for binding in selective}
        plain_classes: List[str] = sorted({binding["class"] for binding in bindings if binding["class"] not in covered})

        models: Optional[List[Path]] = IfcProjectModels.paths(project_path)
        if models is None:
            raise LookupError("The project's RO-Crate could not be read.")

        datasets: List[Dict[str, Any]] = []
        failed: List[Dict[str, str]] = []
        unresolved_counts: Dict[str, int] = {name: 0 for name in plain_classes}
        for model_path in sorted(models):
            try:
                model: Any = ifcopenshell.open(str(model_path))
            except OSError as error:
                failed.append(IfcProjectModels.failure(project_path, model_path, error))
                continue
            for name in plain_classes:
                unresolved_counts[name] += len(list(model.by_type(name)))
            if not selective:
                continue
            elements: List[Any] = []
            seen: Set[str] = set()
            for binding in selective:
                for element in model.by_type(binding["class"]):
                    if element.GlobalId in seen or not self._satisfies(element, binding, ifcopenshell.util.element):
                        continue
                    seen.add(element.GlobalId)
                    elements.append(element)
            if elements:
                datasets.append(IfcElementEntity.dataset(project_path, model_path, model, elements, detailed=False))

        unresolved: List[Dict[str, Any]] = [
            {"class": name, "count": unresolved_counts[name]} for name in plain_classes
        ]
        if not selective:
            return CommandResponse(
                title="Kind Not Distinguished",
                description=self._unresolved_text(kind, unresolved, whole=True),
                content={"datasets": [], "unresolved": unresolved, **({"failed": failed} if failed else {})},
                severity="WARNING",
            )

        count: int = sum(len(dataset["entities"]) for dataset in datasets)
        description: str = f"{count} IFC element(s) of the kind {kind} in the models of the project."
        content: Dict[str, Any] = {"datasets": datasets}
        severity: Optional[str] = None
        if failed:
            description = f"{description} {len(failed)} IFC model(s) could not be read."
            content["failed"] = failed
            severity = "WARNING"
        if unresolved:
            description = f"{description} {self._unresolved_text(kind, unresolved, whole=False)}"
            content["unresolved"] = unresolved
            severity = "WARNING"
        return CommandResponse(
            title="Container Entities",
            description=description,
            content=content,
            severity=severity,
        )

    @staticmethod
    def _validated(bindings: List[Dict[str, Any]]) -> None:
        """
        Refuse a binding that does not carry the criterion fields, or a property that is only a name.

        Raises:
            ValueError: a field is missing or a property criterion is not an expected value or a list of forbidden values.
        """
        if not isinstance(bindings, list) or not bindings:
            raise ValueError("The kind is bound to no IFC class.")
        for binding in bindings:
            if not isinstance(binding, dict):
                raise ValueError(f"A kind binding must describe the IFC class and its criteria. Got {binding!r}.")
            missing: List[str] = [key for key in ProjectKindListCommand.BINDING_KEYS if key not in binding]
            if missing:
                raise ValueError(
                    "A kind binding must carry class, predefined, when_undefined, materials, material_fallback and properties. "
                    f"Missing: {', '.join(missing)}."
                )
            if not isinstance(binding["class"], str) or not binding["class"].strip():
                raise ValueError("A kind binding must name its IFC class.")
            if binding["predefined"] is not None and not isinstance(binding["predefined"], str):
                raise ValueError(f"The predefined type of {binding['class']} must be text or none.")
            if not isinstance(binding["when_undefined"], bool):
                raise ValueError(f"when_undefined of {binding['class']} must be true or false.")
            if not isinstance(binding["material_fallback"], bool):
                raise ValueError(f"material_fallback of {binding['class']} must be true or false.")
            materials: Any = binding["materials"]
            if not isinstance(materials, list) or any(not isinstance(name, str) or not name.strip() for name in materials):
                raise ValueError(f"The materials of {binding['class']} must be a list of non-empty names.")
            if binding["material_fallback"] and (
                binding["predefined"] is None or not materials or binding["when_undefined"]
            ):
                raise ValueError(
                    f"The material of {binding['class']} is a fallback, so the binding must name the predefined type and at least one material, and it must not also match the undefined type as the plain kind."
                )
            properties: Any = binding["properties"]
            if not isinstance(properties, list):
                raise ValueError(f"The properties of {binding['class']} must be a list of criteria.")
            for criterion in properties:
                ProjectKindListCommand._property(criterion)

    @staticmethod
    def _property(criterion: Any) -> None:
        """
        Refuse a property criterion that is only a name, or that states both an expected value and forbidden values.

        Raises:
            ValueError: the criterion is not a name plus exactly one of an expected value or forbidden values.
        """
        if isinstance(criterion, str) or not isinstance(criterion, dict):
            raise ValueError(
                "A property criterion must name the property and either an expected value or forbidden values. "
                f"Got {criterion!r}."
            )
        missing: List[str] = [key for key in ProjectKindListCommand.PROPERTY_KEYS if key not in criterion]
        if missing:
            raise ValueError(
                "A property criterion must carry name, equals and forbidden. "
                f"Missing: {', '.join(missing)}."
            )
        name: Any = criterion["name"]
        if not isinstance(name, str) or name.count(".") != 1 or name.startswith(".") or name.endswith("."):
            raise ValueError(
                f"A property criterion must be the property set, a dot and the property. Got {name!r}."
            )
        equals: Any = criterion["equals"]
        forbidden: Any = criterion["forbidden"]
        has_equals: bool = equals is not None
        has_forbidden: bool = forbidden is not None
        if has_equals == has_forbidden:
            raise ValueError(f"The property criterion {name} must have either an expected value or forbidden values.")
        if has_equals and not isinstance(equals, str):
            raise ValueError(f"The expected value of {name} must be text.")
        if has_forbidden and (
            not isinstance(forbidden, list) or not forbidden or any(not isinstance(item, str) for item in forbidden)
        ):
            raise ValueError(f"The forbidden values of {name} must be a non-empty list of text.")

    @staticmethod
    def _has_criterion(binding: Dict[str, Any]) -> bool:
        """Whether the binding states a predefined type, a material, or a property value of its own."""
        return binding["predefined"] is not None or bool(binding["materials"]) or bool(binding["properties"])

    @staticmethod
    def _unresolved_text(kind: str, unresolved: List[Dict[str, Any]], whole: bool) -> str:
        """The warning that the class cannot be told apart, for the whole kind or for the bindings that state no criterion."""
        if whole:
            parts: List[str] = [f"{row['count']} {row['class']} element(s)" for row in unresolved]
            phrase: str = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
            return (
                f"The kind {kind} has no criterion of its own. "
                f"There are {phrase} in the models of the project, and which of them are of the kind cannot be told."
            )
        return " ".join(
            (
                f"The binding to {row['class']} has no criterion of its own: there are {row['count']} element(s) of that class "
                f"in the models of the project, and which of them are of the kind cannot be told."
            )
            for row in unresolved
        )

    @staticmethod
    def _satisfies(element: Any, binding: Dict[str, Any], util: Any) -> bool:
        """
        Whether the element meets every criterion the binding states. A predefined type that is not defined (the class has
        none in its schema, as the IfcDoor of IFC2X3, or it is empty or NOTDEFINED) meets that criterion only when the
        binding says the kind is the plain one of the class (``when_undefined``). When the material is a fallback, the
        predefined type of the element is used when it is decided, otherwise the predefined type of its type object; both
        unset, NOTDEFINED or USERDEFINED leave the type undecided and the material names apply. A decided type that matches
        needs no material, and another decided type is not the kind. A material criterion matches the whole name of an
        IfcMaterial reached from the element's material associations. A property matches its expected value, or is rejected
        when its value is one of the forbidden ones; a missing or empty value is the empty string.
        """
        if not ProjectKindListCommand._has_criterion(binding):
            return False

        apply_material: bool = bool(binding["materials"])
        if binding["predefined"] is not None:
            resolved: Optional[str] = ProjectKindListCommand._resolved_predefined(element)
            if resolved is None:
                if not binding["material_fallback"] and not binding["when_undefined"]:
                    return False
            elif resolved != binding["predefined"]:
                return False
            elif binding["material_fallback"]:
                apply_material = False

        if apply_material and binding["materials"]:
            accepted: Set[str] = {ProjectKindListCommand._fold(name) for name in binding["materials"]}
            found: Set[str] = {
                ProjectKindListCommand._fold(str(material.Name))
                for material in ProjectKindListCommand._materials(element, util)
                if getattr(material, "Name", None)
            }
            if accepted.isdisjoint(found):
                return False

        if not binding["properties"]:
            return True

        property_sets: Dict[str, Dict[str, Any]] = util.get_psets(element)
        for criterion in binding["properties"]:
            set_name, _, property_name = criterion["name"].partition(".")
            value: Any = property_sets.get(set_name, {}).get(property_name)
            if isinstance(value, (list, tuple, dict)):
                raise ValueError(
                    f"The property {criterion['name']} has several values ({value!r}), and a criterion compares one value."
                )
            text: str = ProjectKindListCommand._fold(ProjectKindListCommand._property_text(value))
            if criterion["equals"] is not None:
                if text != ProjectKindListCommand._fold(criterion["equals"]):
                    return False
            elif text in {ProjectKindListCommand._fold(item) for item in criterion["forbidden"]}:
                return False

        return True

    @staticmethod
    def _resolved_predefined(element: Any) -> Optional[str]:
        """
        The predefined type that decides the element: its own when that type is decided, otherwise its type object's.

        A type is undecided when the attribute is missing, empty, NOTDEFINED or USERDEFINED. The element is undecided only
        when its own type and every type object's type are undecided.

        Raises:
            ValueError: the element is typed by more than one object and those objects name different decided types.
        """
        own: Optional[str] = ProjectKindListCommand._decided_predefined(element)
        if own is not None:
            return own
        decided: Set[str] = set()
        for relationship in getattr(element, "IsTypedBy", None) or []:
            if not relationship.is_a("IfcRelDefinesByType"):
                continue
            relating: Any = getattr(relationship, "RelatingType", None)
            if relating is None:
                continue
            typed: Optional[str] = ProjectKindListCommand._decided_predefined(relating)
            if typed is not None:
                decided.add(typed)
        if len(decided) > 1:
            raise ValueError(
                f"The element {element.GlobalId} is typed by objects with different predefined types: {sorted(decided)}."
            )
        if decided:
            return next(iter(decided))
        return None

    @staticmethod
    def _decided_predefined(entity: Any) -> Optional[str]:
        """The entity's predefined type when it names one, otherwise None for a missing, empty, NOTDEFINED or USERDEFINED type."""
        names: List[str] = [entity.attribute_name(index) for index in range(len(entity))]
        if "PredefinedType" not in names:
            return None
        declared: Any = entity.PredefinedType
        if declared is None or declared in ProjectKindListCommand.UNDECIDED_PREDEFINED:
            return None
        if not isinstance(declared, str) or not declared.strip():
            return None
        return declared

    @staticmethod
    def _materials(element: Any, util: Any) -> List[Any]:
        """
        The IfcMaterial entities the element is associated with.

        Every material association of the element is read. When the element has none, the materials ifcopenshell reports
        are used, which are the ones inherited from the element's type.

        Raises:
            RuntimeError: the element has no material association of its own and this ifcopenshell cannot read materials.
            ValueError: a material association is neither an IfcMaterial nor a material set.
        """
        relationships: List[Any] = [
            relationship
            for relationship in (getattr(element, "HasAssociations", None) or [])
            if relationship.is_a("IfcRelAssociatesMaterial")
        ]
        if relationships:
            materials: List[Any] = []
            for relationship in relationships:
                materials.extend(ProjectKindListCommand._leaf_materials(relationship.RelatingMaterial))
            return materials

        get_materials: Any = getattr(util, "get_materials", None)
        if get_materials is None:
            raise RuntimeError(
                "Reading material associations needs ifcopenshell.util.element.get_materials, which this ifcopenshell does not provide."
            )
        return list(get_materials(element))

    @staticmethod
    def _leaf_materials(relating: Any) -> List[Any]:
        """The IfcMaterial entities inside one relating material, including a layer, profile or constituent set."""
        if relating is None:
            return []
        if relating.is_a("IfcMaterial"):
            return [relating]
        if relating.is_a("IfcMaterialLayerSetUsage"):
            return ProjectKindListCommand._leaf_materials(relating.ForLayerSet)
        if relating.is_a("IfcMaterialProfileSetUsage"):
            return ProjectKindListCommand._leaf_materials(relating.ForProfileSet)
        if relating.is_a("IfcMaterialLayerSet"):
            return [layer.Material for layer in (relating.MaterialLayers or []) if layer.Material]
        if relating.is_a("IfcMaterialProfileSet"):
            return [profile.Material for profile in (relating.MaterialProfiles or []) if profile.Material]
        if relating.is_a("IfcMaterialConstituentSet"):
            return [constituent.Material for constituent in (relating.MaterialConstituents or []) if constituent.Material]
        if relating.is_a("IfcMaterialList"):
            return [material for material in (relating.Materials or []) if material]
        raise ValueError(f"The material association {relating.is_a()} is not an IfcMaterial or a material set.")

    @staticmethod
    def _fold(text: str) -> str:
        """The text stripped, in lower case and without accents, so that ``Aço`` and ``aco`` are one name."""
        decomposed: str = unicodedata.normalize("NFD", text.strip().casefold())
        return "".join(character for character in decomposed if not unicodedata.combining(character))

    @staticmethod
    def _property_text(value: Any) -> str:
        """The property value as text. A missing value is empty. An integral number is written without a decimal part."""
        if value is None:
            return ""
        if isinstance(value, str):
            return value.strip()
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        if isinstance(value, int):
            return str(value)
        return str(value).strip()

    @staticmethod
    def _matches(scoped_args: List[str]) -> bool:
        """
        Report whether these scoped args are --list, with --kind and a value, and optionally --global-id with a value, in any
        order and none repeated.
        """
        remaining: List[str] = list(scoped_args)
        if remaining.count(ProjectKindListCommand.LIST_FLAG) != 1:
            return False
        remaining.remove(ProjectKindListCommand.LIST_FLAG)

        if len(remaining) % 2 != 0:
            return False
        flags: List[str] = remaining[0::2]
        values: List[str] = remaining[1::2]
        if len(set(flags)) != len(flags) or ProjectKindListCommand.KIND_FLAG not in flags:
            return False
        if any(flag not in (ProjectKindListCommand.SELECTOR_FLAG, ProjectKindListCommand.KIND_FLAG) for flag in flags):
            return False

        return all(value.strip() and not value.startswith("--") for value in values)
