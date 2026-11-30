import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { load } from "../../lib/api";

export default async function StoryPage() {
  const story = await load("/story");
  return (
    <article className="read">
      <p className="crumb">Projects / DP-7 / Story</p>
      <header className="read-hero">
        <p className="kicker">{story.kicker}</p>
        <h1>{story.title}</h1>
        <p className="read-lead">{story.lead}</p>
        <div className="read-sign">
          <span>Signed for R-401</span>
          <strong>{story.sign}</strong>
          <em>{story.sign_note}</em>
        </div>
      </header>

      <nav className="read-map" aria-label="The platform, in reading order">
        {story.chapters.map((chapter) => (
          <a key={chapter.id} href={`#${chapter.id}`}>
            <span>{chapter.index}</span>
            {chapter.kicker}
          </a>
        ))}
      </nav>

      <ol className="chapters">
        {story.chapters.map((chapter) => (
          <li key={chapter.id} id={chapter.id} className="chapter">
            <span>{chapter.index}</span>
            <div>
              <p className="kicker">{chapter.kicker}</p>
              <h2>{chapter.title}</h2>
              {chapter.paragraphs.map((paragraph) => (
                <p key={paragraph.slice(0, 48)}>{paragraph}</p>
              ))}
              <Link href={chapter.href}>
                {chapter.link} <ArrowUpRight size={14} />
              </Link>
            </div>
          </li>
        ))}
      </ol>

      <p className="read-close">{story.close}</p>
    </article>
  );
}
