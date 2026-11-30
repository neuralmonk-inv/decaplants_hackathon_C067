import Blocks from "../../components/Blocks";
import PanelHead from "../../components/PanelHead";
import { load } from "../../lib/api";

export default async function InsightPage() {
  const page = await load("/insight");
  return (
    <article className="content-page" id="decision">
      <PanelHead crumb="Projects / DP-7 / Models" title="Models" text={page.lead} />
      <Blocks blocks={page.blocks} />
    </article>
  );
}
