import Ask from "../../components/Ask";
import Blocks from "../../components/Blocks";
import PanelHead from "../../components/PanelHead";
import { load } from "../../lib/api";

export default async function AgentPage() {
  const page = await load("/agent");
  return (
    <article className="content-page">
      <PanelHead crumb="Projects / DP-7 / Experiments" title="Experiments" text={page.lead} />
      <Blocks blocks={page.blocks} />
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
