import { workspaceApi } from "./workspace";
import { learningApi } from "./learning";
import { knowledgeApi } from "./knowledge";
import { lensApi } from "./lens";
import { candidatesApi } from "./candidates";
import { liveApi } from "./live";
import { canvasApi } from "./canvas";

export * from "./types";

export const api = {
  ...workspaceApi,
  ...learningApi,
  ...knowledgeApi,
  ...lensApi,
  ...candidatesApi,
  ...liveApi,
  ...canvasApi,
};
