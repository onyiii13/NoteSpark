import * as nodeConsole from "node:console";


import sceneData from "./sceneData.json";
import { validateVideoData } from "./sceneSchema";

nodeConsole.log("NoteSpark validation test started.");

const result = validateVideoData(sceneData);

if (result.success) {
  nodeConsole.log("Scene JSON is valid.");
  nodeConsole.log("Title:", result.data.title);
  nodeConsole.log("FPS:", result.data.fps);
  nodeConsole.log(
    "Number of scenes:",
    result.data.scenes.length
  );
} else {
  nodeConsole.error("Scene JSON validation failed.");

  nodeConsole.error(
    JSON.stringify(result.error.issues, null, 2)
  );

  throw new Error("Scene schema validation failed.");
}

nodeConsole.log("NoteSpark validation test finished.");
