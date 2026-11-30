import Blocks from "../../components/Blocks";
import PanelHead from "../../components/PanelHead";
import { load } from "../../lib/api";

export default async function OverviewPage() {
  const page = await load("/overview");
  return (
    <article className="content-page">
      <PanelHead crumb="Projects / DP-7 / Knowledge" title="Knowledge" text={page.lead} />
      <Blocks blocks={page.blocks} />
    </article>
  );
}
