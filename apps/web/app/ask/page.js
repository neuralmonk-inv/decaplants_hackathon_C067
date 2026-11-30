import Ask from "../../components/Ask";
import PanelHead from "../../components/PanelHead";

export default function AskPage() {
  return (
    <article className="content-page">
      <PanelHead
        crumb="Projects / DP-7 / Agent"
        title="Agent"
        text="Ask this file a question. The answer is a sentence copied from the record, with the passage it came from. It does not change the signed recipe, and it does not spend a run."
      />
      <Ask />
    </article>
  );
}
