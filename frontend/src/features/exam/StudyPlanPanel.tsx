import { Link } from "react-router";
import type { PlanItem, StudyPlan } from "../../shared/api";

export function StudyPlanPanel({
  plan,
  budget,
  onBudget,
  onGenerate,
  onStatus,
  busy,
}: {
  plan: StudyPlan | null;
  budget: number;
  onBudget: (minutes: number) => void;
  onGenerate: () => Promise<void>;
  onStatus: (item: PlanItem, status: PlanItem["status"]) => Promise<void>;
  busy: boolean;
}) {
  return (
    <section className="panel exam-plan">
      <div className="exam-plan-head">
        <h3>Study plan</h3>
        <button onClick={() => void onGenerate()} disabled={busy}>
          {busy ? "Planning…" : plan ? "Regenerate" : "Generate plan"}
        </button>
      </div>
      <div className="exam-budget">
        <label htmlFor="exam-budget">Available time</label>
        <div className="exam-budget-value">
          <strong>
            {Math.floor(budget / 60)} h {budget % 60 || ""}
          </strong>
          <input
            aria-label="Available minutes"
            type="number"
            min="60"
            max="600"
            step="15"
            value={budget}
            onChange={(event) => {
              const minutes = Number(event.target.value);
              if (minutes >= 60 && minutes <= 600) onBudget(minutes);
            }}
          />
          <span>min</span>
        </div>
      </div>
      <input
        id="exam-budget"
        type="range"
        min="60"
        max="600"
        step="15"
        value={budget}
        onChange={(event) => onBudget(Number(event.target.value))}
      />
      <div className="exam-budget-scale">
        <span>1 hour</span>
        <span>10 hours</span>
      </div>
      {plan?.items.length ? (
        <ol className="exam-plan-items">
          {plan.items.map((item) => (
            <li key={item.id} className={item.status}>
              <div className="exam-plan-item-top">
                <strong>{item.title}</strong>
                <span>{item.estimated_minutes} min</span>
              </div>
              <p>
                {item.task_kind === "confirm_scope"
                  ? "Confirm scope"
                  : "Diagnostic"}{" "}
                · {item.reason}
              </p>
              <div className="exam-actions">
                <Link
                  to={
                    item.task_kind === "confirm_scope"
                      ? `/exam?assessment=${plan.assessment_id}&concept=${item.concept_id}`
                      : `/study?concept=${item.concept_id}`
                  }
                >
                  {item.task_kind === "confirm_scope" ? "Check scope" : "Start"}{" "}
                  →
                </Link>
                <button
                  disabled={busy}
                  onClick={() =>
                    void onStatus(
                      item,
                      item.status === "completed" ? "pending" : "completed",
                    )
                  }
                >
                  {item.status === "completed" ? "Undo complete" : "Complete"}
                </button>
                <button
                  disabled={busy}
                  onClick={() =>
                    void onStatus(
                      item,
                      item.status === "skipped" ? "pending" : "skipped",
                    )
                  }
                >
                  {item.status === "skipped" ? "Undo skip" : "Skip"}
                </button>
              </div>
            </li>
          ))}
        </ol>
      ) : (
        <p className="source-note">
          {plan
            ? "No eligible tasks fit this budget or all matching tasks are completed. Review scope decisions or adjust the budget."
            : "Generate a plan from the current scope decisions."}
        </p>
      )}
      {plan && (
        <p className="source-note">
          Scheduled {plan.scheduled_minutes} of {plan.budget_minutes} minutes ·{" "}
          {plan.remaining_minutes} minutes remain. Completed items remain in
          history and do not change mastery. Unallocated time may reflect
          unknown exam scope or a lack of eligible topics.
        </p>
      )}
    </section>
  );
}
