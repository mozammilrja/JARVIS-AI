import { Link, useParams } from "react-router";
import { Page } from "../../app/shell/Page";
import { RunDetail } from "./RunsPage";
import { link } from "./shared";

export default function RecoveryPage() {
  const { runId } = useParams();
  return (
    <Page
      title="Retry & recovery"
      subtitle="SCR-042 · Inspect the checkpoint before resuming"
      actions={
        <Link className={link} to="/automation/runs">
          Run history
        </Link>
      }
    >
      {runId && <RunDetail key={runId} id={runId} recovery />}
    </Page>
  );
}
