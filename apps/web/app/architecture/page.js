import Blocks from "../../components/Blocks";
import PanelHead from "../../components/PanelHead";
import { load } from "../../lib/api";

export default async function ArchitecturePage() {
  const page = await load("/architecture");
  return (
    <article className="content-page">
      <PanelHead crumb="Projects / DP-7 / Data" title="Data" text={page.lead} />
      <Blocks blocks={page.blocks} />
    </article>
  );
}
