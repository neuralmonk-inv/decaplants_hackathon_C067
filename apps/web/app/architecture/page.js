import Blocks from "../../components/Blocks";
import { load } from "../../lib/api";

export default async function ArchitecturePage() {
  const page = await load("/architecture");
  return (
    <article>
      <p className="kicker">{page.kicker}</p>
      <h1>{page.title}</h1>
      <p className="lead">{page.lead}</p>
      <Blocks blocks={page.blocks} />
    </article>
  );
}
