import { Box, Cog, Combine, Cpu, Disc3, Link2, PanelTop, CornerDownRight, type LucideProps } from "lucide-react";

const MAP: Record<string, React.ComponentType<LucideProps>> = {
  wheel: Disc3, bracket: CornerDownRight, enclosure: Cpu, spur_gear: Cog, shaft_coupler: Link2,
  mounting_plate: PanelTop, gear_pair: Combine, custom: Box,
};

export function TemplateIcon({ id, ...p }: { id: string } & LucideProps) {
  const I = MAP[id] || Box;
  return <I {...p} />;
}
