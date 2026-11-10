import { Aperture, Bolt, Box, Boxes, Infinity as InfinityIcon, CircleDot, Cog, Combine, Cpu, Disc3, Link2, PanelTop, CornerDownRight, type LucideProps } from "lucide-react";

const MAP: Record<string, React.ComponentType<LucideProps>> = {
  wheel: Disc3, bracket: CornerDownRight, enclosure: Cpu, spur_gear: Cog, shaft_coupler: Link2,
  mounting_plate: PanelTop, gear_pair: Combine, timing_pulley: Aperture, bearing_housing: CircleDot, threaded_fastener: Bolt, belt_drive: InfinityIcon, motor_mount: Boxes, custom: Box,
};

export function TemplateIcon({ id, ...p }: { id: string } & LucideProps) {
  const I = MAP[id] || Box;
  return <I {...p} />;
}
