import { Inter, Newsreader } from "next/font/google";
import "./globals.css";
import Shell from "../components/Shell";

const sans = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

const serif = Newsreader({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-newsreader",
  display: "swap",
});

export const metadata = {
  title: "DecaOS · Platform",
  description: "DP-7 process scale-up: the problem, the solution, and the story of the platform.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" className={`${sans.variable} ${serif.variable}`}>
      <body>
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
