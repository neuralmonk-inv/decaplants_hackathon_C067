import Blocks from "../../components/Blocks";
import { load } from "../../lib/api";

export default async function InsightPage() {
  const page = await load("/insight");
  return (
    <article>
      <p className="kicker">{page.kicker}</p>
      <h1>{page.title}</h1>
      <p className="lead">{page.lead}</p>
      <Blocks blocks={page.blocks} />
    </article>
  );
}
