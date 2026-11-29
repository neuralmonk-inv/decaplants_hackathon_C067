import Link from "next/link";
import Nav from "./Nav";

export default function Shell({ children }) {
  return (
    <>
      <header className="bar">
        <div className="frame bar-inner">
          <Link href="/" className="brand">
            <i className="mark" aria-hidden="true" />
            DecaOS
            <em>DP-7</em>
          </Link>
          <Nav />
        </div>
      </header>
      <main className="frame">{children}</main>
      <footer>
        <div className="frame foot">
          <span>DecaOS · DP-7</span>
          <span>Candidate C067</span>
          <span>A recommendation. Nothing is written to R-401.</span>
        </div>
      </footer>
    </>
  );
}
