import WorkflowRun from "../../components/WorkflowRun";
import PanelHead from "../../components/PanelHead";
import { load } from "../../lib/api";

export default async function PlatformPage() {
  const platform = await load("/platform");
  return (
    <article className="content-page">
      <PanelHead
        crumb="Projects / DP-7 / Workflows"
        title="Workflows"
        text="Five steps on this record: clean the file, fit the lab, check the plan, freeze one recipe, write the memo. Run again does that once more. It does not call the experiment API, and it does not send a setpoint to R-401."
      />
      <WorkflowRun initial={platform.last_run} />
    </article>
  );
}
