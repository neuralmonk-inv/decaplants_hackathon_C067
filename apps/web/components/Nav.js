"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Activity, BookOpen, Bot, Boxes, Database, FlaskConical, GitBranch, GraduationCap, LayoutGrid, ListChecks, SlidersHorizontal } from "lucide-react";

const GROUPS = [
  ["Read", [
    ["/story", "Story", BookOpen],
  ]],
  ["Workspace", [
    ["/", "Overview", LayoutGrid],
    ["/architecture", "Data", Database],
    ["/overview", "Knowledge", GraduationCap],
  ]],
  ["Science", [
    ["/insight", "Models", Boxes],
    ["/agent", "Experiments", FlaskConical],
    ["/insight#the-same-recipe-three-reactors", "Simulation", Activity],
    ["/insight#where-the-kg-comes-from", "Optimization", SlidersHorizontal],
  ]],
  ["Intelligence", [
    ["/platform", "Workflows", GitBranch],
    ["/agent#ask", "Agent", Bot],
    ["/insight#why-these-five-numbers", "Decisions", ListChecks],
  ]],
];

function active(href, pathname, hash) {
  const [path, frag = ""] = href.split("#");
  if (pathname !== path) return false;
  return frag === hash;
}

export default function Nav() {
  const pathname = usePathname();
  const [hash, setHash] = useState("");

  useEffect(() => {
    const read = () => setHash(window.location.hash.replace("#", ""));
    read();
    window.addEventListener("hashchange", read);
    return () => window.removeEventListener("hashchange", read);
  }, [pathname]);

  return (
    <aside className="ws-side">
      {GROUPS.map(([label, items]) => (
        <div className="ws-group" key={label}>
          <p>{label}</p>
          <nav aria-label={label}>
            {items.map(([href, name, Icon]) => {
              const current = active(href, pathname, hash);
              return (
                <Link key={href} href={href} aria-current={current ? "page" : undefined}>
                  <Icon size={15} strokeWidth={1.8} />
                  {name}
                </Link>
              );
            })}
          </nav>
        </div>
      ))}
    </aside>
  );
}
