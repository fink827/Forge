from .base import Template
from .bracket import BracketTemplate
from .coupler import ShaftCouplerTemplate
from .custom import CustomPartTemplate
from .enclosure import EnclosureTemplate
from .gear import SpurGearTemplate
from .gear_pair import GearPairTemplate
from .plate import MountingPlateTemplate
from .wheel import WheelTemplate

TEMPLATES: dict[str, Template] = {
    t.id: t
    for t in (WheelTemplate(), BracketTemplate(), EnclosureTemplate(), SpurGearTemplate(),
              ShaftCouplerTemplate(), MountingPlateTemplate(), GearPairTemplate(), CustomPartTemplate())
}


def get_template(tid: str) -> Template:
    if tid not in TEMPLATES:
        raise KeyError(f"Unknown template '{tid}'. Supported: {', '.join(TEMPLATES)}")
    return TEMPLATES[tid]
