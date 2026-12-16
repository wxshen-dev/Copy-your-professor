// Synthetic Canvas snapshots. Run with node --experimental-strip-types qa/check_weekly_actions.mjs
import assert from "node:assert/strict";
import { weeklyAction } from "../frontend/src/features/learning/weeklyAction.ts";

const discussion = {
  activity_kind: "discussion",
  submission_types: ["discussion_topic"],
  submission_state: "unsubmitted",
};
const assignment = {
  activity_kind: "assignment",
  submission_types: ["online_text_entry"],
  submission_state: "unsubmitted",
};
const cases = [
  [discussion, "Post on Canvas"],
  [{ ...discussion, submission_state: "graded" }, "Canvas post"],
  [{ ...discussion, related_locked: true }, "Canvas post"],
  [{ ...discussion, submission_locked: true }, "Canvas post"],
  [{ ...discussion, submission_state: "no_online" }, "Discussion"],
  [{ ...discussion, submission_state: "excused" }, "Activity"],
  [{ ...discussion, submission_rule: "review" }, "Check instructions"],
  [assignment, "Submit"],
  [{ ...assignment, submission_state: "submitted" }, "Submission"],
  [{ ...assignment, submission_state: "optional" }, "Submission"],
  [{ ...assignment, submission_state: "graded_only" }, "Check instructions"],
  [{ ...assignment, submission_state: "check" }, "Check instructions"],
  [
    {
      ...assignment,
      submission_types: ["online_upload"],
      submission_state: "missing",
    },
    "Submit",
  ],
  [
    {
      ...assignment,
      submission_state: "no_online",
      activity_kind: "appointment",
      submission_types: ["online_upload"],
      submission_rule: "no_upload",
    },
    "Arrange meeting",
  ],
  [{ activity_kind: "reading", submission_state: "no_online" }, "Read"],
  [{ activity_kind: "class", submission_state: "no_online" }, "In class"],
  [{ activity_kind: "preparation", submission_state: "no_online" }, "Prepare"],
  [{ resource_type: "quizzes" }, "Quiz"],
  [{ family: "assignments", resource_type: "files" }, "Related material"],
];
for (const [item, label] of cases) {
  assert.equal(weeklyAction(item).label, label);
}
console.log(cases.length, "weekly action cases passed");
