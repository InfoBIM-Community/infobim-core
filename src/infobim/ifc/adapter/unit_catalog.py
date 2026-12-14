from typing import Any, ClassVar, Dict, List, NamedTuple, Optional, Tuple

from infobim.project.adapter.units import ProjectUnits


class ConversionUnit(NamedTuple):
    """A unit that is a multiple of the unit of its type: the word IFC calls it by, how it is written, and what one of it is worth."""

    name: str
    symbol: str
    factor: float


class UnitKind(NamedTuple):
    """
    A type of unit of IFC (``IfcUnitEnum``): how it is called in each language, the SI units a project can have of it, with the
    prefix each takes (the empty word for none), the SI unit its conversion based units are multiples of, and those units.
    """

    unit_type: str
    labels: Dict[str, str]
    si: Tuple[Tuple[str, str], ...]
    reference: Tuple[str, str]
    conversions: Tuple[ConversionUnit, ...] = ()


def _si(name: str, *prefixes: str) -> Tuple[Tuple[str, str], ...]:
    """The SI unit of the name with each of the prefixes, the empty word being no prefix."""
    return tuple((prefix, name) for prefix in prefixes)


class UnitCatalog:
    """
    The units an IfcProject can have, by unit type: every unit type of IFC (``IfcUnitEnum``, but ``USERDEFINED``), each with the units a
    project can be given for it. A unit is chosen by its symbol (``mm``, ``ft``, ``m²``), which no language changes: the SI units of the
    type, with the prefixes in use, and the conversion based units of the imperial and customary systems, each with the factor that
    defines it, so the unit is made with everything it holds and nothing is rounded.
    """

    #: How an SI unit is written, by its name in IFC (``IfcSIUnitName``).
    SI_SYMBOLS: ClassVar[Dict[str, str]] = {
        "AMPERE": "A", "BECQUEREL": "Bq", "CANDELA": "cd", "COULOMB": "C", "CUBIC_METRE": "m³", "DEGREE_CELSIUS": "°C",
        "FARAD": "F", "GRAM": "g", "GRAY": "Gy", "HENRY": "H", "HERTZ": "Hz", "JOULE": "J", "KELVIN": "K", "LUMEN": "lm",
        "LUX": "lx", "METRE": "m", "MOLE": "mol", "NEWTON": "N", "OHM": "Ω", "PASCAL": "Pa", "RADIAN": "rad", "SECOND": "s",
        "SIEMENS": "S", "SIEVERT": "Sv", "SQUARE_METRE": "m²", "STERADIAN": "sr", "TESLA": "T", "VOLT": "V", "WATT": "W",
        "WEBER": "Wb",
    }
    #: How a prefix is written, by its name in IFC (``IfcSIPrefix``).
    PREFIX_SYMBOLS: ClassVar[Dict[str, str]] = {
        "EXA": "E", "PETA": "P", "TERA": "T", "GIGA": "G", "MEGA": "M", "KILO": "k", "HECTO": "h", "DECA": "da", "DECI": "d",
        "CENTI": "c", "MILLI": "m", "MICRO": "µ", "NANO": "n", "PICO": "p", "FEMTO": "f", "ATTO": "a",
    }
    #: The SI units that are a power of the metre: a prefix says what multiplies the square or the cube, not the metre, so it is not written as a symbol.
    POWERS: ClassVar[Tuple[str, ...]] = ("SQUARE_METRE", "CUBIC_METRE")

    KINDS: ClassVar[Tuple[UnitKind, ...]] = (
        UnitKind("LENGTHUNIT", {"en": "Length", "pt-br": "Comprimento", "es-es": "Longitud"}, _si("METRE", "MILLI", "CENTI", "", "KILO"), ("", "METRE"), (
            ConversionUnit("inch", "in", 0.0254),
            ConversionUnit("foot", "ft", 0.3048),
            ConversionUnit("yard", "yd", 0.9144),
            ConversionUnit("mile", "mi", 1609.344),
        )),
        UnitKind("AREAUNIT", {"en": "Area", "pt-br": "Área", "es-es": "Área"}, _si("SQUARE_METRE", ""), ("", "SQUARE_METRE"), (
            ConversionUnit("square inch", "in²", 0.00064516),
            ConversionUnit("square foot", "ft²", 0.09290304),
            ConversionUnit("square yard", "yd²", 0.83612736),
            ConversionUnit("acre", "ac", 4046.8564224),
            ConversionUnit("square mile", "mi²", 2589988.110336),
        )),
        UnitKind("VOLUMEUNIT", {"en": "Volume", "pt-br": "Volume", "es-es": "Volumen"}, _si("CUBIC_METRE", ""), ("", "CUBIC_METRE"), (
            ConversionUnit("litre", "L", 0.001),
            ConversionUnit("cubic inch", "in³", 1.6387064e-05),
            ConversionUnit("cubic foot", "ft³", 0.028316846592),
            ConversionUnit("cubic yard", "yd³", 0.764554857984),
            ConversionUnit("gallon US", "gal US", 0.003785411784),
            ConversionUnit("gallon UK", "gal UK", 0.00454609),
        )),
        UnitKind("PLANEANGLEUNIT", {"en": "Plane angle", "pt-br": "Ângulo plano", "es-es": "Ángulo plano"}, _si("RADIAN", ""), ("", "RADIAN"), (
            ConversionUnit("degree", "°", 0.017453292519943295),
        )),
        UnitKind("SOLIDANGLEUNIT", {"en": "Solid angle", "pt-br": "Ângulo sólido", "es-es": "Ángulo sólido"}, _si("STERADIAN", ""), ("", "STERADIAN")),
        UnitKind("MASSUNIT", {"en": "Mass", "pt-br": "Massa", "es-es": "Masa"}, _si("GRAM", "", "KILO"), ("KILO", "GRAM"), (
            ConversionUnit("tonne", "t", 1000.0),
            ConversionUnit("pound", "lb", 0.45359237),
            ConversionUnit("ounce", "oz", 0.028349523125),
        )),
        UnitKind("TIMEUNIT", {"en": "Time", "pt-br": "Tempo", "es-es": "Tiempo"}, _si("SECOND", ""), ("", "SECOND"), (
            ConversionUnit("minute", "min", 60.0),
            ConversionUnit("hour", "h", 3600.0),
            ConversionUnit("day", "d", 86400.0),
        )),
        UnitKind(
            "THERMODYNAMICTEMPERATUREUNIT",
            {"en": "Thermodynamic temperature", "pt-br": "Temperatura termodinâmica", "es-es": "Temperatura termodinámica"},
            _si("KELVIN", "") + _si("DEGREE_CELSIUS", ""),
            ("", "KELVIN"),
        ),
        UnitKind("FORCEUNIT", {"en": "Force", "pt-br": "Força", "es-es": "Fuerza"}, _si("NEWTON", "", "KILO"), ("", "NEWTON"), (
            ConversionUnit("lbf", "lbf", 4.4482216152605),
            ConversionUnit("kip", "kip", 4448.2216152605),
        )),
        UnitKind("PRESSUREUNIT", {"en": "Pressure", "pt-br": "Pressão", "es-es": "Presión"}, _si("PASCAL", "", "KILO", "MEGA", "GIGA"), ("", "PASCAL"), (
            ConversionUnit("psi", "psi", 6894.757293168361),
            ConversionUnit("ksi", "ksi", 6894757.293168361),
        )),
        UnitKind("ENERGYUNIT", {"en": "Energy", "pt-br": "Energia", "es-es": "Energía"}, _si("JOULE", "", "KILO", "MEGA"), ("", "JOULE"), (
            ConversionUnit("btu", "BTU", 1055.05585262),
        )),
        UnitKind("POWERUNIT", {"en": "Power", "pt-br": "Potência", "es-es": "Potencia"}, _si("WATT", "", "KILO", "MEGA"), ("", "WATT")),
        UnitKind("FREQUENCYUNIT", {"en": "Frequency", "pt-br": "Frequência", "es-es": "Frecuencia"}, _si("HERTZ", "", "KILO", "MEGA"), ("", "HERTZ")),
        UnitKind("ELECTRICCURRENTUNIT", {"en": "Electric current", "pt-br": "Corrente elétrica", "es-es": "Corriente eléctrica"}, _si("AMPERE", "MILLI", ""), ("", "AMPERE")),
        UnitKind("ELECTRICVOLTAGEUNIT", {"en": "Electric voltage", "pt-br": "Tensão elétrica", "es-es": "Tensión eléctrica"}, _si("VOLT", "MILLI", "", "KILO"), ("", "VOLT")),
        UnitKind("ELECTRICRESISTANCEUNIT", {"en": "Electric resistance", "pt-br": "Resistência elétrica", "es-es": "Resistencia eléctrica"}, _si("OHM", "", "KILO", "MEGA"), ("", "OHM")),
        UnitKind("ELECTRICCAPACITANCEUNIT", {"en": "Electric capacitance", "pt-br": "Capacitância elétrica", "es-es": "Capacidad eléctrica"}, _si("FARAD", "MICRO", "MILLI", ""), ("", "FARAD")),
        UnitKind("ELECTRICCONDUCTANCEUNIT", {"en": "Electric conductance", "pt-br": "Condutância elétrica", "es-es": "Conductancia eléctrica"}, _si("SIEMENS", "MILLI", ""), ("", "SIEMENS")),
        UnitKind("ELECTRICCHARGEUNIT", {"en": "Electric charge", "pt-br": "Carga elétrica", "es-es": "Carga eléctrica"}, _si("COULOMB", ""), ("", "COULOMB")),
        UnitKind("INDUCTANCEUNIT", {"en": "Inductance", "pt-br": "Indutância", "es-es": "Inductancia"}, _si("HENRY", "MILLI", ""), ("", "HENRY")),
        UnitKind("MAGNETICFLUXUNIT", {"en": "Magnetic flux", "pt-br": "Fluxo magnético", "es-es": "Flujo magnético"}, _si("WEBER", ""), ("", "WEBER")),
        UnitKind("MAGNETICFLUXDENSITYUNIT", {"en": "Magnetic flux density", "pt-br": "Densidade de fluxo magnético", "es-es": "Densidad de flujo magnético"}, _si("TESLA", "MILLI", ""), ("", "TESLA")),
        UnitKind("ILLUMINANCEUNIT", {"en": "Illuminance", "pt-br": "Iluminância", "es-es": "Iluminancia"}, _si("LUX", ""), ("", "LUX")),
        UnitKind("LUMINOUSFLUXUNIT", {"en": "Luminous flux", "pt-br": "Fluxo luminoso", "es-es": "Flujo luminoso"}, _si("LUMEN", ""), ("", "LUMEN")),
        UnitKind("LUMINOUSINTENSITYUNIT", {"en": "Luminous intensity", "pt-br": "Intensidade luminosa", "es-es": "Intensidad luminosa"}, _si("CANDELA", ""), ("", "CANDELA")),
        UnitKind("RADIOACTIVITYUNIT", {"en": "Radioactivity", "pt-br": "Radioatividade", "es-es": "Radiactividad"}, _si("BECQUEREL", ""), ("", "BECQUEREL")),
        UnitKind("ABSORBEDDOSEUNIT", {"en": "Absorbed dose", "pt-br": "Dose absorvida", "es-es": "Dosis absorbida"}, _si("GRAY", ""), ("", "GRAY")),
        UnitKind("DOSEEQUIVALENTUNIT", {"en": "Dose equivalent", "pt-br": "Dose equivalente", "es-es": "Dosis equivalente"}, _si("SIEVERT", ""), ("", "SIEVERT")),
        UnitKind("AMOUNTOFSUBSTANCEUNIT", {"en": "Amount of substance", "pt-br": "Quantidade de substância", "es-es": "Cantidad de sustancia"}, _si("MOLE", ""), ("", "MOLE")),
    )

    @classmethod
    def types(cls) -> List[str]:
        """The unit types, in the order a project lists them: the ones used most first."""
        return [kind.unit_type for kind in cls.KINDS]

    @classmethod
    def kind(cls, unit_type: str) -> UnitKind:
        """
        Raises:
            ValueError: the unit type is not one a project has a unit of.
        """
        for kind in cls.KINDS:
            if kind.unit_type == unit_type:
                return kind

        raise ValueError(f"{unit_type} is not a type of unit an IfcProject takes; it takes {', '.join(cls.types())}.")

    @classmethod
    def si_symbol(cls, name: str, prefix: Optional[str]) -> str:
        """How the SI unit is written with the prefix: ``mm`` for the metre with the prefix milli. A power of the metre with a prefix is written out."""
        if not prefix:
            return cls.SI_SYMBOLS[name]
        if name in cls.POWERS:
            return f"{prefix} {name}"

        return f"{cls.PREFIX_SYMBOLS[prefix]}{cls.SI_SYMBOLS[name]}"

    @classmethod
    def options(cls, unit_type: str) -> List[str]:
        """The units a project can be given of the type, by their symbols: the SI units first, then the conversion based ones."""
        kind: UnitKind = cls.kind(unit_type)
        return [cls.si_symbol(name, prefix) for prefix, name in kind.si] + [unit.symbol for unit in kind.conversions]

    @classmethod
    def option_of(cls, unit: Any) -> str:
        """
        How a unit of an IFC model is written: its symbol when it is one the catalog has, else what the model calls it (a conversion
        based unit by its name, an SI unit by its prefix and its name), so a project's unit is always shown the way it is.

        Raises:
            ValueError: the unit is neither an SI unit nor a conversion based one.
        """
        if unit.is_a("IfcSIUnit"):
            return cls.si_symbol(str(unit.Name), unit.Prefix)
        if unit.is_a("IfcConversionBasedUnit"):
            name: str = str(unit.Name)
            for kind in cls.KINDS:
                if kind.unit_type == str(unit.UnitType):
                    for conversion in kind.conversions:
                        if conversion.name.lower() == name.lower():
                            return conversion.symbol
            return name

        raise ValueError(f"The unit {unit.is_a()} is neither an SI unit nor a conversion based one.")

    @classmethod
    def unit(cls, model: Any, unit_type: str, option: str) -> Any:
        """
        The unit of the type that the symbol names, made in the IFC model with everything it holds, ready to be written to the descriptor.

        Raises:
            ValueError: the unit type is not one a project has a unit of, or the symbol is not the one of a unit of the type.
        """
        kind: UnitKind = cls.kind(unit_type)
        for prefix, name in kind.si:
            if cls.si_symbol(name, prefix) == option:
                return cls._si(model, unit_type, prefix, name)
        for conversion in kind.conversions:
            if conversion.symbol == option:
                return cls._conversion(model, kind, conversion)

        raise ValueError(f"{option!r} is not a unit of {unit_type}; it is one of {', '.join(cls.options(unit_type))}.")

    @staticmethod
    def _si(model: Any, unit_type: str, prefix: str, name: str) -> Any:
        attributes: Dict[str, Any] = {"UnitType": unit_type, "Name": name}
        if prefix:
            attributes["Prefix"] = prefix

        return model.create_entity("IfcSIUnit", **attributes)

    @classmethod
    def _conversion(cls, model: Any, kind: UnitKind, conversion: ConversionUnit) -> Any:
        import ifcopenshell.util.unit

        exponents: Any = model.create_entity("IfcDimensionalExponents", **dict(zip(
            ProjectUnits.EXPONENTS,
            ifcopenshell.util.unit.named_dimensions[kind.unit_type],
        )))
        factor: Any = model.create_entity(
            "IfcMeasureWithUnit",
            ValueComponent=model.create_entity("IfcReal", wrappedValue=conversion.factor),
            UnitComponent=cls._si(model, kind.unit_type, kind.reference[0], kind.reference[1]),
        )

        return model.create_entity(
            "IfcConversionBasedUnit",
            Dimensions=exponents,
            UnitType=kind.unit_type,
            Name=conversion.name,
            ConversionFactor=factor,
        )
