import { workspaceApi } from "./workspace";
import { learningApi } from "./learning";
import { knowledgeApi } from "./knowledge";
import { lensApi } from "./lens";
import { candidatesApi } from "./candidates";
import { liveApi } from "./live";
import { canvasApi } from "./canvas";
import { categoryApi } from "./categories";
import { examApi } from "./exam";
import { practiceApi } from "./practice";
import { studyApi } from "./study";
import { mockExamApi } from "./mock_exam";

export * from "./types";

export const api = {
  ...workspaceApi,
  ...learningApi,
  ...knowledgeApi,
  ...lensApi,
  ...candidatesApi,
  ...liveApi,
  ...canvasApi,
  ...examApi,
  ...categoryApi,
  ...practiceApi,
  ...studyApi,
  ...mockExamApi,
};
