import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
  Spinner,
  StatePanel,
} from "@jarvis/ui";
import { useMutation, useQuery } from "@tanstack/react-query";
import type { KnowledgeDocument, KnowledgeSearchResult } from "@jarvis/shared-types";
import { FileSearch, FileText, FolderSearch } from "lucide-react";
import { useId, useState } from "react";
import { Link } from "react-router";
import { api } from "../../lib/api-client";
import { errorText } from "../../lib/errors";
import { formatRelative } from "../../lib/format";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { KnowledgeResults } from "../memory/KnowledgePage";

const DOC_TYPES = new Set(["pdf", "markdown", "text"]);

export default function DocumentsPage() {
  const id = useId();
  const [question, setQuestion] = useState("");
  const docs = useQuery({
    queryKey: keys.knowledgeDocs,
    queryFn: () => api<{ documents: KnowledgeDocument[] }>("/knowledge/documents"),
  });
  const find = useMutation({
    mutationFn: (query: string) =>
      api<{ results: KnowledgeSearchResult[] }>("/knowledge/search", {
        method: "POST",
        json: { query, k: 8 },
      }),
  });
  const documents = (docs.data?.documents ?? []).filter((d) => DOC_TYPES.has(d.doc_type));

  return (
    <Page
      title="Documents"
      subtitle="SCR-074 · PDFs, Markdown and text from your approved folders, searchable with citations"
      actions={
        <Button asChild variant="outline" size="sm">
          <Link to="/memory/knowledge">
            <FolderSearch /> Index a folder
          </Link>
        </Button>
      }
    >
      <Card>
        <CardHeader>
          <CardTitle>Find in documents</CardTitle>
          <span className="text-xs text-muted">Retrieval only — passages are quoted with their source</span>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          <form
            role="search"
            className="flex gap-2"
            onSubmit={(e) => {
              e.preventDefault();
              if (question.trim()) find.mutate(question.trim());
            }}
          >
            <label htmlFor={`${id}-q`} className="sr-only">
              Question or keywords
            </label>
            <Input
              id={`${id}-q`}
              value={question}
              maxLength={1000}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="e.g. What is the notice period in my contract?"
            />
            <Button type="submit" variant="primary" disabled={!question.trim() || find.isPending}>
              {find.isPending ? <Spinner /> : <FileSearch />} Find
            </Button>
          </form>
          {find.isError ? (
            <StatePanel tone="danger" title="Search failed" description={errorText(find.error)} />
          ) : null}
          {find.data ? <KnowledgeResults results={find.data.results} /> : null}
        </CardContent>
      </Card>
      <Card className="overflow-hidden">
        <CardHeader>
          <CardTitle>Your documents</CardTitle>
          {docs.data ? <span className="text-xs text-muted">{documents.length} documents</span> : null}
        </CardHeader>
        <QueryState query={docs} rows={4}>
          {() =>
            documents.length === 0 ? (
              <StatePanel
                className="m-4"
                icon={<FileText />}
                title="Select a local PDF or document"
                description="Index a folder that contains PDFs, Markdown or text files to search them here."
                action={
                  <Button asChild size="sm">
                    <Link to="/memory/knowledge">Open knowledge base</Link>
                  </Button>
                }
              />
            ) : (
              <ul className="max-h-[420px] divide-y divide-line/50 overflow-y-auto">
                {documents.map((d) => (
                  <li key={d.id} className="flex items-center gap-3 px-4 py-2">
                    <FileText className="size-4 shrink-0 text-muted" />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm">{d.title}</p>
                      <p className="truncate font-mono text-[10px] text-muted">{d.source_path}</p>
                    </div>
                    <Badge>{d.doc_type}</Badge>
                    <span className="font-mono text-xs text-muted">{d.chunk_count} chunks</span>
                    <span className="w-20 text-right text-xs text-muted">
                      {formatRelative(d.last_indexed_at)}
                    </span>
                  </li>
                ))}
              </ul>
            )
          }
        </QueryState>
      </Card>
    </Page>
  );
}
