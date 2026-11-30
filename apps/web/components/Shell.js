import Link from "next/link";
import { Hexagon } from "lucide-react";
import Nav from "./Nav";

export default function Shell({ children }) {
  return (
    <div className="ws">
      <header className="ws-top">
        <Link href="/" className="ws-brand" aria-label="DecaOS platform">
          <span className="ws-mark"><Hexagon size={15} strokeWidth={2.2} /></span>
          DecaOS
        </Link>
        <span className="ws-platform">Platform</span>
      </header>
      <div className="ws-body">
        <Nav />
        <main className="ws-main">{children}</main>
      </div>
    </div>
  );
}
