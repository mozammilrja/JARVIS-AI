import { Badge, Button, cn, Input, Spinner, StatePanel, Textarea } from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { Conversation, ConversationDetail, Memory, SendMessageResponse } from "@jarvis/shared-types";
import {
  BookmarkPlus,
  Bot,
  Lightbulb,
  MessageSquarePlus,
  Pin,
  Search,
  Send,
  Square,
  Trash2,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { api, ApiRequestError } from "../../lib/api-client";
import { formatRelative } from "../../lib/format";
import { keys } from "../../lib/query";
import { eventSocket } from "../../lib/ws-client";
import { useLive } from "../../stores/live";
import { QueryState } from "../../app/shell/QueryState";
import { Markdown } from "./Markdown";
import { MessageView } from "./MessageView";

function ConversationList({ activeId }: { activeId?: string }) {
  const [q, setQ] = useState("");
  const navigate = useNavigate();
  const qc = useQueryClient();
  const list = useQuery({
    queryKey: keys.conversations(q),
    queryFn: () =>
      api<{ conversations: Conversation[] }>(`/conversations${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  });
  const create = useMutation({
    mutationFn: () => api<Conversation>("/conversations", { method: "POST", json: {} }),
    onSuccess: (c) => {
      void qc.invalidateQueries({ queryKey: ["conversations"] });
      navigate(`/chat/${c.id}`);
    },
  });
  return (
    <aside className="flex w-72 shrink-0 flex-col border-r border-line bg-surface">
      <div className="flex gap-2 p-3">
        <div className="relative flex-1">
          <Search className="absolute top-2.5 left-2.5 size-4 text-muted" />
          <Input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search history"
            className="pl-8"
            aria-label="Search conversations"
          />
        </div>
        <Button
          size="icon"
          variant="primary"
          aria-label="New conversation"
          onClick={() => create.mutate()}
          disabled={create.isPending}
        >
          <MessageSquarePlus />
        </Button>
      </div>
      <div className="flex-1 overflow-y-auto px-2 pb-2">
        <QueryState query={list} rows={5}>
          {(d) =>
            d.conversations.length === 0 ? (
              <p className="p-4 text-center text-sm text-muted">
                {q ? "No matches." : "No conversations yet."}
              </p>
            ) : (
              <ul className="flex flex-col gap-0.5">
                {d.conversations.map((c) => (
                  <li key={c.id}>
                    <button
                      onClick={() => navigate(`/chat/${c.id}`)}
                      className={cn(
                        "flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left text-sm",
                        c.id === activeId
                          ? "bg-cyan/10 text-fg"
                          : "text-muted hover:bg-elevated hover:text-fg",
                      )}
                    >
                      {c.is_pinned ? <Pin className="size-3 shrink-0 text-cyan" /> : null}
                      <span className="flex-1 truncate">{c.title}</span>
                      <span className="shrink-0 font-mono text-[10px]">{formatRelative(c.updated_at)}</span>
                    </button>
                  </li>
                ))}
              </ul>
            )
          }
        </QueryState>
      </div>
    </aside>
  );
}

function Composer({ conversationId, generating }: { conversationId: string; generating: boolean }) {
  const [text, setText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const qc = useQueryClient();
  const estopped = useLive((s) => s.estop?.engaged ?? false);
  const send = useMutation({
    mutationFn: (content: string) =>
      api<SendMessageResponse>(`/conversations/${conversationId}/messages`, {
        method: "POST",
        json: { content },
      }),
    onSuccess: () => {
      setText("");
      setError(null);
      void qc.invalidateQueries({ queryKey: keys.conversation(conversationId) });
    },
    onError: (e) => setError(e instanceof ApiRequestError ? `${e.code}: ${e.message}` : String(e)),
  });
  function submit() {
    const content = text.trim();
    if (content && !generating) send.mutate(content);
  }
  function cancel() {
    if (!eventSocket.send({ type: "chat.cancel", conversation_id: conversationId })) {
      void api(`/conversations/${conversationId}/cancel`, { method: "POST" });
    }
  }
  return (
    <div className="border-t border-line bg-surface p-3">
      {error ? (
        <p role="alert" className="mb-2 font-mono text-xs text-danger">
          {error}
        </p>
      ) : null}
      {estopped ? (
        <p className="mb-2 text-xs text-danger">
          Emergency Stop is active — clear it in Security → Emergency Stop to chat.
        </p>
      ) : null}
      <div className="flex items-end gap-2">
        <Textarea
          rows={2}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              submit();
            }
          }}
          placeholder="Ask JARVIS… (Enter to send, Shift+Enter for newline)"
          aria-label="Message"
          className="max-h-48 min-h-11 resize-y"
          disabled={estopped}
        />
        {generating ? (
          <Button variant="outline" size="icon" aria-label="Stop generating" onClick={cancel}>
            <Square />
          </Button>
        ) : (
          <Button
            variant="primary"
            size="icon"
            aria-label="Send"
            onClick={submit}
            disabled={!text.trim() || send.isPending || estopped}
          >
            {send.isPending ? <Spinner /> : <Send />}
          </Button>
        )}
      </div>
    </div>
  );
}

/** Memory actions for the open conversation (MEMORY-002, MEMORY-010). */
function MemoryActions({ conversationId, disabled }: { conversationId: string; disabled: boolean }) {
  const qc = useQueryClient();
  const toast = useLive((s) => s.pushToast);
  const fail = (title: string) => (e: unknown) =>
    toast({
      title,
      body: e instanceof ApiRequestError ? `${e.code}: ${e.message}` : String(e),
      tone: "danger",
    });
  const extract = useMutation({
    mutationFn: () =>
      api<{ proposals: Memory[] }>(`/conversations/${conversationId}/memory/extract`, { method: "POST" }),
    onSuccess: (r) => {
      void qc.invalidateQueries({ queryKey: ["memories"] });
      toast(
        r.proposals.length
          ? {
              title: `${r.proposals.length} memory proposal${r.proposals.length === 1 ? "" : "s"}`,
              body: "Review them in Memory → Proposals.",
              tone: "info",
            }
          : {
              title: "No new memories found",
              body: "Nothing in this conversation looked worth keeping.",
              tone: "info",
            },
      );
    },
    onError: fail("Could not suggest memories"),
  });
  const summarize = useMutation({
    mutationFn: () => api<Memory>(`/conversations/${conversationId}/memory/summarize`, { method: "POST" }),
    onSuccess: (m) => {
      void qc.invalidateQueries({ queryKey: ["memories"] });
      toast({ title: "Summary saved to episodic memory", body: m.summary ?? m.content, tone: "info" });
    },
    onError: fail("Could not save summary"),
  });
  return (
    <>
      <Button
        size="sm"
        variant="ghost"
        onClick={() => extract.mutate()}
        disabled={disabled || extract.isPending}
        title="Propose facts from this conversation for you to review"
      >
        {extract.isPending ? <Spinner /> : <Lightbulb />} Suggest memories
      </Button>
      <Button
        size="sm"
        variant="ghost"
        onClick={() => summarize.mutate()}
        disabled={disabled || summarize.isPending}
        title="Store a summary of this conversation as an episodic memory"
      >
        {summarize.isPending ? <Spinner /> : <BookmarkPlus />} Save summary
      </Button>
    </>
  );
}

function Thread({ id }: { id: string }) {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const conv = useQuery({
    queryKey: keys.conversation(id),
    queryFn: () => api<ConversationDetail>(`/conversations/${id}`),
  });
  const stream = useLive((s) => s.streams[id]);
  const bottom = useRef<HTMLDivElement>(null);
  const remove = useMutation({
    mutationFn: () => api(`/conversations/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["conversations"] });
      navigate("/chat");
    },
  });
  const pin = useMutation({
    mutationFn: (pinned: boolean) =>
      api(`/conversations/${id}`, { method: "PATCH", json: { is_pinned: pinned } }),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: keys.conversation(id) });
      void qc.invalidateQueries({ queryKey: ["conversations"] });
    },
  });
  const msgCount = conv.data?.messages.length ?? 0;
  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "end" });
  }, [msgCount, stream?.text]);

  return (
    <QueryState query={conv}>
      {(c) => {
        const generating = c.is_generating || Boolean(stream);
        const visible = c.messages.filter(
          (m) => m.role !== "system" && !(stream && m.id === stream.messageId),
        );
        return (
          <section className="flex min-w-0 flex-1 flex-col">
            <div className="flex items-center gap-3 border-b border-line px-5 py-3">
              <h1 className="flex-1 truncate text-sm font-semibold">{c.title}</h1>
              <Badge tone="cyan">{c.personality_preset}</Badge>
              <MemoryActions conversationId={id} disabled={visible.length === 0 || generating} />
              <Button
                size="icon"
                variant="ghost"
                aria-label={c.is_pinned ? "Unpin" : "Pin"}
                onClick={() => pin.mutate(!c.is_pinned)}
              >
                <Pin className={c.is_pinned ? "text-cyan" : undefined} />
              </Button>
              <Button
                size="icon"
                variant="ghost"
                aria-label="Delete conversation"
                onClick={() => remove.mutate()}
              >
                <Trash2 />
              </Button>
            </div>
            <div className="flex-1 overflow-y-auto px-5 py-4">
              <div className="mx-auto flex max-w-3xl flex-col gap-3">
                {visible.length === 0 && !stream ? (
                  <StatePanel
                    icon={<Bot />}
                    title="Start the conversation"
                    description="Ask anything, or try “How much RAM am I using?” — JARVIS answers with live data through permission-checked tools."
                  />
                ) : null}
                {visible.map((m) => (
                  <MessageView key={m.id} m={m} />
                ))}
                {stream ? (
                  <div className="max-w-[78%] rounded-xl border border-cyan/30 bg-surface px-4 py-2.5">
                    {stream.tools.map((t, i) => (
                      <p key={i} className="font-mono text-xs text-muted">
                        → {t.tool} {t.outcome ? `· ${t.outcome}` : "…"}
                      </p>
                    ))}
                    {stream.text ? <Markdown text={stream.text} /> : <Spinner />}
                  </div>
                ) : null}
                <div ref={bottom} />
              </div>
            </div>
            <Composer conversationId={id} generating={generating} />
          </section>
        );
      }}
    </QueryState>
  );
}

export default function ChatPage() {
  const { conversationId } = useParams();
  return (
    <div className="flex h-full">
      <ConversationList activeId={conversationId} />
      {conversationId ? (
        <Thread key={conversationId} id={conversationId} />
      ) : (
        <div className="flex flex-1 items-center justify-center p-8">
          <StatePanel
            icon={<Bot />}
            title="Select or start a conversation"
            description="Conversations are stored locally in SQLite and searchable."
          />
        </div>
      )}
    </div>
  );
}
