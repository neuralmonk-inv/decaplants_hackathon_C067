import "./globals.css";
import Shell from "../components/Shell";

export const metadata = {
  title: "DecaOS · DP-7",
  description: "Unified DecaPlants platform for the DP-7 scale-up.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
