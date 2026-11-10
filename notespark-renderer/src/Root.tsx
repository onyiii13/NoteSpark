import { Composition } from "remotion";
import { UniversalRenderer } from "./UniversalRenderer";
import defaultSceneData from "./sceneData.json";
import { validateVideoData, type VideoData } from "./sceneSchema";

type CompositionProps = {
  sceneData: VideoData;
};

const validatedDefault = validateVideoData(defaultSceneData);
if (!validatedDefault.success) {
  throw new Error(
    `Default sceneData.json is invalid: ${validatedDefault.error.message}`
  );
}

const defaultProps: CompositionProps = {
  sceneData: validatedDefault.data,
};

export const RemotionRoot = () => {
  return (
    <Composition
      id="NoteSparkUniversal"
      component={UniversalRenderer}
      defaultProps={defaultProps}
      calculateMetadata={({ props }) => {
        const result = validateVideoData(props.sceneData);
        if (!result.success) {
          throw new Error(`Invalid animation scene data: ${result.error.message}`);
        }
        const data = result.data;
        console.log(
  "REMOTION AUDIO SOURCES:",
  data.scenes.map((scene) => scene.audioSrc ?? null)
);
        const durationInFrames = data.scenes.reduce(
          (total, scene) => total + Math.max(1, Math.round(scene.duration * data.fps)),
          0
        );
        return {
          durationInFrames,
          fps: data.fps,
          width: 1920,
          height: 1080,
          props: { sceneData: data },
        };
      }}
      durationInFrames={Math.max(
        1,
        validatedDefault.data.scenes.reduce(
          (total, scene) => total + Math.max(1, Math.round(scene.duration * validatedDefault.data.fps)),
          0
        )
      )}
      fps={validatedDefault.data.fps}
      width={1920}
      height={1080}
    />
  );
};
