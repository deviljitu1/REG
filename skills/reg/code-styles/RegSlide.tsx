import React from "react";
import { Composition } from "remotion";
import { RegSlideProps } from "./types";
import { MinimalCreatorEditorial } from "./styles/MinimalCreatorEditorial";
import { JumboType } from "./styles/JumboType";

/*
 * Claude's code library (REG code route). One still composition renders any coded style.
 * To add a style: write styles/<Name>.tsx, add it to TEMPLATES and to registry.json.
 */
export const TEMPLATES: Record<string, React.FC<RegSlideProps>> = {
  "minimal-creator-editorial": MinimalCreatorEditorial,
  "jumbo-type": JumboType,
};

const RegSlide: React.FC<RegSlideProps> = (props) => {
  const Template = TEMPLATES[props.styleId];
  if (!Template) throw new Error(`No code template for style "${props.styleId}". See skills/reg/code-styles/registry.json.`);
  return <Template {...props} />;
};

const defaults: RegSlideProps = {
  styleId: "minimal-creator-editorial",
  width: 1080,
  height: 1350,
  index: 1,
  total: 1,
  slide: { role: "cover", headline: "Preview headline", body: "", background: "#FAF6EF" },
};

export const RegSlideComposition: React.FC = () => (
  <Composition
    id="RegSlide"
    component={RegSlide}
    durationInFrames={1}
    fps={30}
    width={1080}
    height={1350}
    defaultProps={defaults}
    calculateMetadata={({ props }) => ({ width: props.width, height: props.height })}
  />
);
