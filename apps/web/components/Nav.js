"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { buttonVariants } from "@/components/ui/button";
import { cn } from "cn";

const LINKS = [
  ["/overview", "Overview"],
  ["/architecture", "Medallion"],
  ["/insight", "Insight"],
  ["/agent", "Agent"],
];

export default function Nav() {
  const pathname = usePathname();
  return (
    <nav>
      {LINKS.map(([href, label]) => {
        const current = pathname === href || pathname.startsWith(`${href}/`);
        return (
          <Link
            key={href}
            href={href}
            aria-current={current ? "page" : undefined}
            className={cn(
              buttonVariants({ variant: current ? "secondary" : "ghost", size: "sm" }),
              "tracking-[0.12em] uppercase"
            )}
          >
            {label}
          </Link>
        );
      })}
    </nav>
  );
}
