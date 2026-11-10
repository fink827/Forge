from .base import Template
from .bearing_housing import BearingHousingTemplate
from .belt_drive import BeltDriveTemplate
from .bracket import BracketTemplate
from .coupler import ShaftCouplerTemplate
from .custom import CustomPartTemplate
from .enclosure import EnclosureTemplate
from .fastener import ThreadedFastenerTemplate
from .gear import SpurGearTemplate
from .gear_pair import GearPairTemplate
from .motor_mount import MotorMountAssemblyTemplate
from .plate import MountingPlateTemplate
from .pulley import TimingPulleyTemplate
from .wheel import WheelTemplate

TEMPLATES: dict[str, Template] = {
    t.id: t
    for t in (WheelTemplate(), BracketTemplate(), EnclosureTemplate(), SpurGearTemplate(),
              ShaftCouplerTemplate(), MountingPlateTemplate(), GearPairTemplate(), TimingPulleyTemplate(), BeltDriveTemplate(),
              BearingHousingTemplate(), ThreadedFastenerTemplate(), MotorMountAssemblyTemplate(), CustomPartTemplate())
}


def get_template(tid: str) -> Template:
    if tid not in TEMPLATES:
        raise KeyError(f"Unknown template '{tid}'. Supported: {', '.join(TEMPLATES)}")
    return TEMPLATES[tid]
