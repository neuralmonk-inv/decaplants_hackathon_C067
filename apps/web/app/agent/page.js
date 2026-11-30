import Blocks from "../../components/Blocks";
import PanelHead from "../../components/PanelHead";
import { load } from "../../lib/api";

export default async function AgentPage() {
  const page = await load("/agent");
  return (
    <article className="content-page">
      <PanelHead crumb="Projects / DP-7 / Experiments" title="Experiments" text={page.lead} />
      <Blocks blocks={page.blocks} />
    </article>
  );
}
