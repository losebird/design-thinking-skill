import { FormEvent, useState } from "react";

import { Button } from "@/components/ui/button";
import { api, type ChatMessage } from "@/lib/api";

export function AgentPage() {
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      content: "我是 __PROJECT_NAME__ 助手。按 docs/draft-edited.md 接上领域工具之前，我只能做通用对话或提示如何配置模型。",
    },
  ]);

  async function send(e: FormEvent) {
    e.preventDefault();
    const text = input.trim();
    if (!text || busy) return;
    const next = messages.concat({ role: "user", content: text });
    setMessages(next);
    setInput("");
    setBusy(true);
    try {
      const data = await api.chat(next);
      const reply = data.message || { role: "assistant" as const, content: "（空回复）" };
      setMessages(next.concat(reply));
    } catch (err) {
      setMessages(
        next.concat({
          role: "assistant",
          content: "请求失败：" + (err instanceof Error ? err.message : String(err)),
        }),
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="page-shell py-10">
      <h1 className="font-display text-3xl font-semibold">Agent</h1>
      <p className="mt-2 text-sm text-muted-foreground">
        对话打到后端 <code className="font-mono">POST /api/agent/chat</code>，由服务端调模型与工具。
      </p>
      <ol className="mt-8 space-y-4">
        {messages.map((m, i) => (
          <li key={i} className="rounded-lg border border-border bg-card p-4">
            <b className="text-[12px] uppercase tracking-wide text-muted-foreground">
              {m.role === "user" ? "你" : "助手"}
            </b>
            <div className="mt-1 whitespace-pre-wrap text-sm">{m.content}</div>
          </li>
        ))}
      </ol>
      <form onSubmit={send} className="mt-6 flex gap-2">
        <input
          className="h-[38px] flex-1 rounded-sm border border-input bg-card px-3.5 text-sm outline-none focus:border-primary focus:shadow-focus"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={busy ? "等待回复…" : "描述你要完成的事"}
          disabled={busy}
        />
        <Button type="submit" disabled={busy || !input.trim()}>
          发送
        </Button>
      </form>
    </div>
  );
}
