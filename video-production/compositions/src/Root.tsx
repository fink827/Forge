import React from "react";
import { Composition } from "remotion";
import { ForgeDemo, FPS, totalFrames } from "./Forge";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition id="ForgeDemo" component={ForgeDemo} durationInFrames={totalFrames()} fps={FPS} width={1920} height={1080} />
  );
};
