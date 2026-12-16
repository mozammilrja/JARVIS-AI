import { Button, Textarea } from "@jarvis/ui";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router";
import { Page } from "../../app/shell/Page";
import { api } from "../../lib/api-client";
import { ActionFeedback, UntrustedText } from "../developer/shared";
import { Graph } from "./Graph";
import { definitionSchema, type Validation } from "./model";
import { Panel, row, ValidationResult } from "./shared";

export default function GeneratePage() {
  const { register, setValue, handleSubmit } = useForm<{ prompt: string }>();
  const client = useQueryClient(),
    navigate = useNavigate();
  const generate = useMutation({
    mutationFn: (prompt: string) =>
      api<Validation & { name: string; description: string; dag: unknown; trigger: unknown }>(
        "/workflows/draft",
        { method: "POST", json: { prompt } },
      ),
  });
  const result = generate.data;
  const draft = result?.valid ? definitionSchema.safeParse(result).data : undefined;
  return (
    <Page title="Generate workflow" subtitle="SCR-039 · Describe an automation for the local model">
      <Panel>
        <form className="space-y-3" onSubmit={handleSubmit(({ prompt }) => generate.mutate(prompt.trim()))}>
          <label>
            Instructions
            <Textarea
              rows={4}
              required
              minLength={5}
              maxLength={2000}
              {...register("prompt")}
              aria-describedby="prompt-help"
            />
          </label>
          <p id="prompt-help" className="text-xs text-muted">
            Describe when to run, the steps to take and when to ask for approval. Edit your instructions to
            regenerate. Drafts stay unsaved until reviewed in the builder.
          </p>
          <div className={row}>
            <Button type="submit" variant="primary" disabled={generate.isPending}>
              {generate.isPending ? "Generating…" : result ? "Regenerate" : "Generate draft"}
            </Button>
            <Button
              type="button"
              onClick={() =>
                setValue(
                  "prompt",
                  "Every weekday at 8 AM, sync news sources and compile my technology briefing.",
                )
              }
            >
              Try morning briefing
            </Button>
          </div>
        </form>
        <ActionFeedback error={generate.error} />
      </Panel>
      {result && (
        <Panel>
          <h2 className="font-semibold">{result.name}</h2>
          <p>{result.description}</p>
          <ValidationResult result={result} />
          {draft && <Graph dag={draft.dag} />}
          <UntrustedText
            label="Generated definition"
            text={JSON.stringify({ trigger: result.trigger, dag: result.dag }, null, 2)}
          />
          {draft && (
            <Button
              className="self-start"
              variant="primary"
              onClick={() => {
                const key = crypto.randomUUID();
                client.setQueryData(["draft", key], draft);
                void navigate(`/automation/builder?draft=${key}`);
              }}
            >
              Open in builder
            </Button>
          )}
        </Panel>
      )}
    </Page>
  );
}
