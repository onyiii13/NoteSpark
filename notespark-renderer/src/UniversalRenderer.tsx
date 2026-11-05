import React, { useMemo } from "react";
import assetManifest from "../public/assets/manifest.json";
import {
  AbsoluteFill,
  interpolate,
  Sequence,
  useCurrentFrame,
  useVideoConfig,
  Audio, 
  Img,
  staticFile
} from "remotion";

import katex from "katex";
import "katex/dist/katex.min.css";

import type { VideoData } from "./sceneSchema";

// ==========================================
// TYPE DEFINITIONS
// ==========================================

type AnimationType =
  | "none"
  | "fade_in"
  | "slide_up"
  | "slide_left"
  | "zoom_in"
  | "draw"
  | "pulse"
  | "highlight"
  | "flow";

type SVGPath = {
  d: string;
  stroke?: string;
  strokeWidth?: number;
  fill?: string;
};

type SVGLine = {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  stroke?: string;
  strokeWidth?: number;
};

type SVGCircle = {
  cx: number;
  cy: number;
  r: number;
  stroke?: string;
  strokeWidth?: number;
  fill?: string;
};

type SVGText = {
  x: number;
  y: number;
  text: string;
  fontSize?: number;
  fill?: string;
  textAnchor?: "start" | "middle" | "end";
};

type GraphPoint = {
  x: number;
  y: number;
};

type ElementData = {
  type: string;
  content?: string;
    // Image identifier from NoteSpark's approved asset library
  asset_id?: string;

  x: number;
  y: number;

  width?: number;
  height?: number;

  fontSize?: number;
  color?: string;
  strokeWidth?: number;

  animation?: AnimationType;
  delay?: number;

  // SVG properties
  viewBox?: string;
  paths?: SVGPath[];
  lines?: SVGLine[];
  circles?: SVGCircle[];
  texts?: SVGText[];
  flowPoints?: GraphPoint[];
  flowDuration?: number;
  flowRadius?: number;
  arrows?: {
    x1: number;
    y1: number;
    x2: number;
    y2: number;
    stroke?: string;
    strokeWidth?: number;
    headSize?: number;
  }[];
  // Graph properties
  points?: GraphPoint[];
  xMin?: number;
  xMax?: number;
  yMin?: number;
  yMax?: number;
  xLabel?: string;
  yLabel?: string;
};

type SceneData = {
  id: string;
  duration: number;
  background: string;
  narration?: string;
  audioSrc?: string;
  elements: ElementData[];
};

// ==========================================
// GRAPH RENDERER
// ==========================================

const GraphRenderer: React.FC<{
  element: ElementData;
  progress: number;
}> = ({ element, progress }) => {
  const points = element.points ?? [];

  const xMin = element.xMin ?? 0;
  const xMax = element.xMax ?? 10;
  const yMin = element.yMin ?? 0;
  const yMax = element.yMax ?? 5;

  const graphWidth = 700;
  const graphHeight = 400;

  const left = 85;
  const right = 35;
  const top = 35;
  const bottom = 65;

  const plotWidth = graphWidth - left - right;
  const plotHeight = graphHeight - top - bottom;

  const scaleX = (x: number) =>
    left +
    ((x - xMin) / (xMax - xMin)) * plotWidth;

  const scaleY = (y: number) =>
    top +
    plotHeight -
    ((y - yMin) / (yMax - yMin)) * plotHeight;

  const validRange =
    xMax > xMin && yMax > yMin;

  if (!validRange) {
    return null;
  }

  const pathData = points
    .filter(
      (point) =>
        Number.isFinite(point.x) &&
        Number.isFinite(point.y)
    )
    .map((point, index) => {
      const command = index === 0 ? "M" : "L";

      return `${command} ${scaleX(point.x)} ${scaleY(point.y)}`;
    })
    .join(" ");

  const ticks = 5;

  return (
    <svg
      viewBox={`0 0 ${graphWidth} ${graphHeight}`}
      width="100%"
      height="100%"
      style={{
        overflow: "visible",
        fontFamily: "Arial, sans-serif",
      }}
    >
      {/* Horizontal grid lines */}
      {Array.from({ length: ticks + 1 }).map(
        (_, index) => {
          const value =
            yMin + ((yMax - yMin) * index) / ticks;

          const y = scaleY(value);

          return (
            <g key={`y-${index}`}>
              <line
                x1={left}
                y1={y}
                x2={left + plotWidth}
                y2={y}
                stroke="#e2e8f0"
                strokeWidth={1.5}
              />

              <text
                x={left - 12}
                y={y + 5}
                textAnchor="end"
                fontSize={17}
                fill="#475569"
              >
                {Number(value.toFixed(2))}
              </text>
            </g>
          );
        }
      )}

      {/* Vertical grid lines */}
      {Array.from({ length: ticks + 1 }).map(
        (_, index) => {
          const value =
            xMin + ((xMax - xMin) * index) / ticks;

          const x = scaleX(value);

          return (
            <g key={`x-${index}`}>
              <line
                x1={x}
                y1={top}
                x2={x}
                y2={top + plotHeight}
                stroke="#e2e8f0"
                strokeWidth={1.5}
              />

              <text
                x={x}
                y={top + plotHeight + 25}
                textAnchor="middle"
                fontSize={17}
                fill="#475569"
              >
                {Number(value.toFixed(2))}
              </text>
            </g>
          );
        }
      )}

      {/* Axes */}
      <path
        d={`
          M ${left} ${top}
          V ${top + plotHeight}
          H ${left + plotWidth}
        `}
        stroke="#334155"
        strokeWidth={3}
        fill="none"
      />

      {/* Animated curve */}
      <path
        d={pathData}
        stroke={element.color ?? "#2563eb"}
        strokeWidth={element.strokeWidth ?? 5}
        strokeLinecap="round"
        strokeLinejoin="round"
        fill="none"
        pathLength={1}
        strokeDasharray={1}
        strokeDashoffset={1 - progress}
      />

      {/* Axis labels */}
      <text
        x={left + plotWidth / 2}
        y={graphHeight - 8}
        textAnchor="middle"
        fontSize={21}
        fill="#172554"
      >
        {element.xLabel ?? "X"}
      </text>

      <text
        transform={`
          translate(22 ${top + plotHeight / 2})
          rotate(-90)
        `}
        textAnchor="middle"
        fontSize={21}
        fill="#172554"
      >
        {element.yLabel ?? "Y"}
      </text>
    </svg>
  );
};

// ==========================================
// ANIMATED ELEMENT
// ==========================================
const IMAGE_ASSETS: Record<string, string> =
  Object.fromEntries(
    Object.entries(assetManifest).map(([assetId, asset]) => [
      assetId,
      `assets/${asset.file}`,
    ])
  );
const AnimatedElement: React.FC<{
  element: ElementData;
}> = ({ element }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const delayFrames = (element.delay ?? 0) * fps;

  const animation = element.animation ?? "none";

  // Standard entrance animations: 20 frames
  const progress = interpolate(
    frame,
    [delayFrames, delayFrames + 20],
    [0, 1],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }
  );

  // Drawing animations: 2 seconds
  const drawProgress = interpolate(
    frame,
    [delayFrames, delayFrames + fps * 2],
    [0, 1],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }
  );

  const isEmphasis = animation === "pulse" || animation === "highlight" || animation === "flow";
  const active = frame >= delayFrames;
  const elapsedSeconds = Math.max(0, frame - delayFrames) / fps;
  const pulseScale = active ? 1 + 0.055 * Math.sin(elapsedSeconds * Math.PI * 2) : 1;
  const glowStrength = active ? 0.5 + 0.5 * Math.sin(elapsedSeconds * Math.PI * 2) : 0;

  const opacity =
    isEmphasis
      ? Number(active)
      : animation === "draw"
        ? Number(active)
        : animation === "none"
          ? 1
          : progress;

  const translateY =
    animation === "slide_up"
      ? (1 - progress) * 60
      : 0;

  const translateX =
    animation === "slide_left"
      ? (1 - progress) * 80
      : 0;

  const scale =
    animation === "zoom_in"
      ? 0.5 + progress * 0.5
      : 1;

  const baseStyle: React.CSSProperties = {
    position: "absolute",
    left: `${element.x}%`,
    top: `${element.y}%`,
    opacity,
    transform: `
      translate(${translateX}px, ${translateY}px)
      scale(${scale * (animation === "pulse" ? pulseScale : 1)})
    `,
    transformOrigin: "center center",
    filter: animation === "highlight" && active
      ? `drop-shadow(0 0 ${6 + 12 * glowStrength}px ${element.color ?? "#ba9eff"}) brightness(${1.1 + 0.3 * glowStrength})`
      : undefined,
  };
  // ========================================
// IMAGE
// ========================================

  if (element.type === "image") {
    const assetPath = element.asset_id
      ? IMAGE_ASSETS[element.asset_id]
      : undefined;

    if (!assetPath) {
      console.warn(
        `[NoteSpark] Unknown image asset: ${element.asset_id}`
      );
      return null;
    }

    return (
      <div
        style={{
          ...baseStyle,
          width: `${element.width ?? 40}%`,
          height: `${element.height ?? 40}%`,
          overflow: "hidden",
          borderRadius: 20,
        }}
      >
        <Img
          src={staticFile(assetPath)}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "contain",
          }}
        />
      </div>
    );
  }
  // ========================================
  // TEXT
  // ========================================

  if (element.type === "text") {
    return (
      <div
        style={{
          ...baseStyle,
          // Coordinates represent the top-left of the text box.
          // Keep the entire box within the composition.
          width: `${Math.max(5, Math.min(element.width ?? 85, 100 - element.x - 2))}%`,
          maxHeight: `${Math.max(5, 100 - element.y - 2)}%`,
          overflow: "hidden",
          overflowWrap: "anywhere",
          lineHeight: 1.2,
          fontFamily: "Arial, sans-serif",
          fontSize: element.fontSize ?? 36,
          color: element.color ?? "#172554",
          fontWeight: 600,
          textAlign: "left",
        }}
      >
        {element.content}
      </div>
    );
  }

  // ========================================
  // RECTANGLE
  // ========================================

  if (element.type === "rectangle") {
    return (
      <div
        style={{
          ...baseStyle,
          width: `${Math.max(0, Math.min(element.width ?? 25, 100 - element.x))}%`,
          height: `${Math.max(0, Math.min(element.height ?? 15, 100 - element.y))}%`,
          backgroundColor: element.color ?? "#dbeafe",
          borderRadius: 18,
        }}
      />
    );
  }

  // ========================================
  // CIRCLE
  // ========================================

  if (element.type === "circle") {
    return (
      <div
        style={{
          ...baseStyle,
          width: `${Math.max(0, Math.min(element.width ?? 10, 100 - element.x))}%`,
          aspectRatio: "1",
          borderRadius: "50%",
          backgroundColor: element.color ?? "#93c5fd",
        }}
      />
    );
  }

  // ========================================
  // LINE AND ARROW
  // ========================================

  if (
    element.type === "line" ||
    element.type === "arrow"
  ) {
    const lineProgress =
      animation === "draw" ? drawProgress : 1;

    const strokeColor = element.color ?? "#2563eb";

    return (
      <svg
        style={{
          ...baseStyle,
          width: `${Math.max(0, Math.min(element.width ?? 20, 100 - element.x))}%`,
          height: 40,
          overflow: "visible",
        }}
        viewBox="0 0 100 40"
        preserveAspectRatio="none"
      >
        <line
          x1={0}
          y1={20}
          x2={85 * lineProgress}
          y2={20}
          stroke={strokeColor}
          strokeWidth={element.strokeWidth ?? 5}
          strokeLinecap="round"
        />

        {element.type === "arrow" &&
          lineProgress > 0 && (
            <polygon
              points={`
                ${85 * lineProgress},10
                ${100 * lineProgress},20
                ${85 * lineProgress},30
              `}
              fill={strokeColor}
            />
          )}
      </svg>
    );
  }

  // ========================================
  // SVG DIAGRAM
  // ========================================

  if (element.type === "svg") {
    const isDrawing = animation === "draw";
    // Compute a deterministic position at each video frame. This works in
    // headless Remotion rendering without browser-dependent SVG measurement.
    const flowPoints = element.flowPoints ?? [];
    const segments = flowPoints.slice(1).map((point, index) => {
      const previous = flowPoints[index];
      return {
        from: previous,
        to: point,
        length: Math.hypot(point.x - previous.x, point.y - previous.y),
      };
    });
    const totalLength = segments.reduce((sum, segment) => sum + segment.length, 0);
    const flowSeconds = element.flowDuration ?? 2;
    const phase = ((elapsedSeconds / flowSeconds) % 1 + 1) % 1;
    let distance = phase * totalLength;
    let flowPosition = flowPoints[0];
    for (const segment of segments) {
      if (distance <= segment.length) {
        const ratio = segment.length > 0 ? distance / segment.length : 0;
        flowPosition = {
          x: segment.from.x + (segment.to.x - segment.from.x) * ratio,
          y: segment.from.y + (segment.to.y - segment.from.y) * ratio,
        };
        break;
      }
      distance -= segment.length;
    }

    return (
      <svg
        viewBox={element.viewBox ?? "0 0 500 300"}
        preserveAspectRatio="xMidYMid meet"
        style={{
          ...baseStyle,
          width: `${Math.max(0, Math.min(element.width ?? 50, 100 - element.x))}%`,
          height: `${Math.max(0, Math.min(element.height ?? 40, 100 - element.y))}%`,
          overflow: "hidden",
        }}
      >
        {(element.paths ?? []).map((path, index) => (
          <path
            key={`path-${index}`}
            d={path.d}
            fill={path.fill ?? "none"}
            stroke={path.stroke ?? "#1e40af"}
            strokeWidth={path.strokeWidth ?? 3}
            pathLength={1}
            strokeDasharray={isDrawing ? 1 : undefined}
            strokeDashoffset={
              isDrawing ? 1 - drawProgress : undefined
            }
          />
        ))}

        {(element.lines ?? []).map((line, index) => (
          <line
            key={`line-${index}`}
            x1={line.x1}
            y1={line.y1}
            x2={line.x2}
            y2={line.y2}
            stroke={line.stroke ?? "#1e40af"}
            strokeWidth={line.strokeWidth ?? 3}
            pathLength={1}
            strokeDasharray={isDrawing ? 1 : undefined}
            strokeDashoffset={
              isDrawing ? 1 - drawProgress : undefined
            }
          />
        ))}

        {(element.circles ?? []).map((circle, index) => (
          <circle
            key={`circle-${index}`}
            cx={circle.cx}
            cy={circle.cy}
            r={circle.r}
            fill={circle.fill ?? "none"}
            stroke={circle.stroke ?? "#1e40af"}
            strokeWidth={circle.strokeWidth ?? 3}
            pathLength={1}
            strokeDasharray={isDrawing ? 1 : undefined}
            strokeDashoffset={
              isDrawing ? 1 - drawProgress : undefined
            }
        
          />
        ))}
        {element.arrows?.map((arrow, index) => {
            const dx = arrow.x2 - arrow.x1;
            const dy = arrow.y2 - arrow.y1;
            const length = Math.hypot(dx, dy);

            if (length === 0) return null;

            const ux = dx / length;
            const uy = dy / length;

            const headSize = Math.min(
              arrow.headSize ?? 12,
              length * 0.4
            );

            const wing = headSize * 0.55;

            const baseX = arrow.x2 - ux * headSize;
            const baseY = arrow.y2 - uy * headSize;

            const leftX = baseX - uy * wing;
            const leftY = baseY + ux * wing;

            const rightX = baseX + uy * wing;
            const rightY = baseY - ux * wing;

            const color = arrow.stroke ?? "#facc15";

            return (
              <g key={`arrow-${index}`}>
                <line
                  x1={arrow.x1}
                  y1={arrow.y1}
                  x2={arrow.x2}
                  y2={arrow.y2}
                  stroke={color}
                  strokeWidth={arrow.strokeWidth ?? 3}
                  strokeLinecap="round"
                />
                <polygon
                  points={`
                    ${arrow.x2},${arrow.y2}
                    ${leftX},${leftY}
                    ${rightX},${rightY}
                  `}
                  fill={color}
                />
              </g>
            );
          })}
        {(element.texts ?? []).map((text, index) => (
          <text
            key={`text-${index}`}
            x={text.x}
            y={text.y}
            fill={text.fill ?? "#ffffff"}
            fontSize={text.fontSize ?? 24}
            fontFamily="Arial, sans-serif"
            textAnchor={text.textAnchor ?? "middle"}
            dominantBaseline="middle"
          >
            {text.text}
          </text>
        ))}
        {animation === "flow" && active && flowPosition && totalLength > 0 && (
          <circle
            cx={flowPosition.x}
            cy={flowPosition.y}
            r={element.flowRadius ?? 7}
            fill={element.color ?? "#38bdf8"}
            stroke="#ffffff"
            strokeWidth={1.5}
          />
        )}
      </svg>
    );
  }

  // ========================================
  // MATHEMATICAL EQUATION
  // ========================================

  if (element.type === "equation") {
    return (
      <EquationElement
        element={element}
        style={baseStyle}
      />
    );
  }

  // ========================================
  // GRAPH
  // ========================================

  if (element.type === "graph") {
    return (
      <div
        style={{
          ...baseStyle,
          width: `${Math.max(0, Math.min(element.width ?? 60, 100 - element.x))}%`,
          height: `${Math.max(0, Math.min(element.height ?? 45, 100 - element.y))}%`,
        }}
      >
        <GraphRenderer
          element={element}
          progress={
            animation === "draw" ? drawProgress : 1
          }
        />
      </div>
    );
  }

  return null;
};

// ==========================================
// EQUATION ELEMENT
// ==========================================

const EquationElement: React.FC<{
  element: ElementData;
  style: React.CSSProperties;
}> = ({ element, style }) => {
  const html = useMemo(() => {
    try {
      return katex.renderToString(
        element.content ?? "",
        {
          throwOnError: false,
          displayMode: true,
          trust: false,
          strict: "warn",
        }
      );
    } catch {
      return "";
    }
  }, [element.content]);

  return (
    <div
      style={{
        ...style,
        width: `${Math.max(5, Math.min(element.width ?? 75, 100 - element.x - 2))}%`,
        maxHeight: `${Math.max(5, 100 - element.y - 2)}%`,
        overflow: "hidden",
        fontSize: element.fontSize ?? 48,
        color: element.color ?? "#172554",
        textAlign: "left",
      }}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
};


// ==========================================
// SCENE RENDERER
// ==========================================

const Scene: React.FC<{
  scene: SceneData;
}> = ({ scene }) => {
  const audioSrc = scene.audioSrc?.trim();
  const isInvalidAudioPath = Boolean(
    audioSrc && (/^[A-Za-z]:[\\/]/.test(audioSrc) || audioSrc.startsWith("/"))
  );

  if (!audioSrc) {
    console.warn(`[NoteSpark] Scene "${scene.id}" has no audioSrc.`);
  } else if (isInvalidAudioPath) {
    console.error(
      `[NoteSpark] Scene "${scene.id}" has an invalid absolute audio path:`,
      audioSrc,
      "Place the WAV inside the Remotion public folder and use its relative path."
    );
  } else {
    console.log(`[NoteSpark] Scene "${scene.id}" audioSrc:`, audioSrc);
  }

  return (
    <AbsoluteFill
      style={{
        backgroundColor: scene.background,
      }}
    >
      {/* Play narration only when a valid relative audio path is supplied */}
      {audioSrc && !isInvalidAudioPath && (
        <Audio src={staticFile(audioSrc)} />
      )}

      {/* Render scene elements */}
      {scene.elements.map((element, index) => (
        <AnimatedElement
          key={index}
          element={element}
        />
      ))}
    </AbsoluteFill>
  );
};

// ==========================================
// MAIN UNIVERSAL RENDERER
// ==========================================

export const UniversalRenderer: React.FC<{
  sceneData: VideoData;
}> = ({ sceneData }) => {
  const { fps } = useVideoConfig();

  let startFrame = 0;

  return (
    <AbsoluteFill>
      {(sceneData.scenes as SceneData[]).map((scene) => {
        const durationInFrames = Math.max(
          1,
          Math.round(scene.duration * fps)
        );

        const from = startFrame;
        startFrame += durationInFrames;

        return (
          <Sequence
            key={scene.id}
            from={from}
            durationInFrames={durationInFrames}
          >
            <Scene scene={scene} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
