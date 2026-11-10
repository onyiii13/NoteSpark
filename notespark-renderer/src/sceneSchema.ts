import { z } from "zod";

const animationSchema = z.enum([
  "none", "fade_in", "slide_up", "slide_left", "zoom_in", "draw",
  "pulse", "highlight", "flow",
]);

const svgPathSchema = z.object({
  d: z.string().min(1).max(10000),
  stroke: z.string().optional(),
  strokeWidth: z.number().positive().optional(),
  fill: z.string().optional(),
});
const svgLineSchema = z.object({
  x1: z.number().finite(), y1: z.number().finite(),
  x2: z.number().finite(), y2: z.number().finite(),
  stroke: z.string().optional(),
  strokeWidth: z.number().positive().optional(),
});
const svgArrowSchema = z.object({
  x1: z.number().finite(),
  y1: z.number().finite(),
  x2: z.number().finite(),
  y2: z.number().finite(),
  stroke: z.string().optional(),
  strokeWidth: z.number().positive().optional(),
  headSize: z.number().positive().optional(),
}).refine(
  (arrow) => arrow.x1 !== arrow.x2 || arrow.y1 !== arrow.y2,
  { message: "Arrow start and end must differ" }
);
const svgCircleSchema = z.object({
  cx: z.number().finite(), cy: z.number().finite(),
  r: z.number().positive(),
  stroke: z.string().optional(),
  strokeWidth: z.number().positive().optional(),
  fill: z.string().optional(),
});
const svgTextSchema = z.object({
  x: z.number().finite(),
  y: z.number().finite(),
  text: z.string().min(1).max(500),
  fontSize: z.number().positive().max(200).optional(),
  fill: z.string().max(100).optional(),
  textAnchor: z.enum(["start", "middle", "end"]).optional(),
});
const graphPointSchema = z.object({
  x: z.number().finite(), y: z.number().finite(),
});

export const elementSchema = z.object({
  type: z.enum(["text", "rectangle", "circle", "line", "arrow", "svg", "equation", "graph", "image"]),
  content: z.string().max(5000).optional(),
  // Identifier for an approved image in NoteSpark's asset library.
  asset_id: z.string()
    .regex(/^[a-zA-Z0-9_-]+$/)
    .max(100)
    .optional(),
  x: z.number().min(0).max(100),
  y: z.number().min(0).max(100),
  width: z.number().positive().max(100).optional(),
  height: z.number().positive().max(100).optional(),
  fontSize: z.number().positive().max(200).optional(),
  color: z.string().optional(),
  strokeWidth: z.number().positive().max(30).optional(),
  animation: animationSchema.optional(),
  delay: z.number().min(0).max(120).optional(),
  viewBox: z.string().optional(),
  paths: z.array(svgPathSchema).max(100).optional(),
  lines: z.array(svgLineSchema).max(100).optional(),
  circles: z.array(svgCircleSchema).max(100).optional(),
  arrows: z.array(svgArrowSchema).max(100).optional(),
  texts: z.array(svgTextSchema).max(100).optional(),
  points: z.array(graphPointSchema).max(1000).optional(),
  // Flow coordinates use the SVG viewBox coordinate system.
  flowPoints: z.array(graphPointSchema).min(2).max(100).optional(),
  flowDuration: z.number().positive().max(120).optional(),
  flowRadius: z.number().positive().max(30).optional(),
  xMin: z.number().finite().optional(),
  xMax: z.number().finite().optional(),
  yMin: z.number().finite().optional(),
  yMax: z.number().finite().optional(),
  xLabel: z.string().max(100).optional(),
  yLabel: z.string().max(100).optional(),
}).superRefine((element, ctx) => {
  if (["text", "equation"].includes(element.type) && !element.content) {
    ctx.addIssue({code: "custom", message: "Text and equation elements require content.", path: ["content"]});
  }
  if (element.type === "graph" && (!element.points || element.points.length < 2)) {
    ctx.addIssue({code: "custom", message: "Graphs require at least two points.", path: ["points"]});
  }
  if (element.type === "graph" && (
    element.xMin === undefined || element.xMax === undefined ||
    element.yMin === undefined || element.yMax === undefined ||
    element.xMax <= element.xMin || element.yMax <= element.yMin
  )) {
    ctx.addIssue({code: "custom", message: "Graphs require valid axis ranges."});
  }
  if (element.animation === "flow" && (element.type !== "svg" || !element.flowPoints || element.flowPoints.length < 2)) {
    ctx.addIssue({code: "custom", message: "Flow requires an SVG element with at least two flowPoints.", path: ["flowPoints"]});
  }
  if (element.type === "image") {
  if (!element.asset_id) {
    ctx.addIssue({
      code: "custom",
      message: "Image elements require an asset_id.",
      path: ["asset_id"],
    });
  }

  if (!element.width || !element.height) {
    ctx.addIssue({
      code: "custom",
      message: "Image elements require width and height.",
    });
  }
}
  if (
  element.type === "svg" &&
  !(
    element.paths?.length ||
    element.lines?.length ||
    element.circles?.length ||
    element.arrows?.length ||
    element.flowPoints?.length
  )
) {
  ctx.addIssue({
    code: "custom",
    message: "SVG elements require drawing primitives.",
  });
}
  });

export const sceneSchema = z.object({
  id: z.string().min(1),
  duration: z.number().positive().max(120),
  background: z.string(),
  narration: z.string().max(3000).optional(),
  audioSrc: z.string().optional(),
  elements: z.array(elementSchema).max(100),
}).superRefine((scene, ctx) => {
  scene.elements.forEach((element, index) => {
    if ((element.delay ?? 0) >= scene.duration) {
      ctx.addIssue({code: "custom", message: "Element delay must be shorter than scene duration.", path: ["elements", index, "delay"]});
    }
  });
});

export const videoSchema = z.object({
  title: z.string().min(1).max(200),
  fps: z.number().int().min(1).max(60),
  scenes: z.array(sceneSchema).min(1).max(50),
});

export type VideoData = z.infer<typeof videoSchema>;
export type SceneData = z.infer<typeof sceneSchema>;
export type ElementData = z.infer<typeof elementSchema>;
export function validateVideoData(data: unknown) {
  return videoSchema.safeParse(data);
}
