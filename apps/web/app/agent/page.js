import Ask from "../../components/Ask";
import WorkflowLab from "../../components/WorkflowLab";
import { load } from "../../lib/api";

export default async function AgentPage() {
  await load("/agent");
  return (
    <article className="agent-page">
      <WorkflowLab />
      <div className="ask-section" id="ask">
        <div className="section-heading">
          <h2>Ask the file</h2>
          <p>The answer is a sentence from this record, with the passage it came from.</p>
        </div>
        <Ask />
      </div>
    </article>
  );
}
