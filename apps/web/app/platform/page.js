import PlatformConsole from "../../components/PlatformConsole";
import PanelHead from "../../components/PanelHead";
import { load } from "../../lib/api";

export default async function PlatformPage() {
  const platform = await load("/platform");
  return (
    <article className="platform-page">
      <PanelHead
        crumb="Projects / DP-7 / Workflows"
        title="Workflows"
        text="Run the plant decision on this record. Five steps refit the sheet, check the R-401 jacket, and write the recipe. The run does not spend experiment budget."
      />
      <PlatformConsole platform={platform} />
    </article>
  );
}
