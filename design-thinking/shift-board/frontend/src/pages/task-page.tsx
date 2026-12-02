import { Link } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { taskScreen } from "@/config/task-screen";

export function TaskPage() {
  const screens = taskScreen.screens ?? [];
  const fields = taskScreen.fields ?? [];
  const roles = taskScreen.roles ?? [];
  const states = taskScreen.states as {
    states?: readonly string[];
    transitions?: readonly string[];
    object?: string;
  };

  return (
    <section className="page-shell py-10">
      <p className="mb-2 text-[12px] font-medium uppercase tracking-[0.14em] text-muted-foreground">
        /task 信息结构占位{taskScreen.assumed ? " · 假设" : ""}
      </p>
      <h1 className="font-display text-4xl font-semibold tracking-[-0.04em]">{taskScreen.product}</h1>
      <p className="mt-3 max-w-2xl text-[15px] text-muted-foreground">
        对象 <code className="font-mono text-[13px]">{taskScreen.objectIdent}</code>
        （{taskScreen.objectLabel}）。本页只有分区和文案，没有业务逻辑。按{" "}
        <code className="font-mono text-[13px]">docs/spec.md</code> 和{" "}
        <code className="font-mono text-[13px]">docs/tasks.md</code> 把每屏接上 API。
      </p>

      <div className="mt-8 flex flex-wrap gap-2">
        {roles.map((r) => (
          <span
            key={r.id}
            className="rounded-full border border-border bg-secondary px-3 py-1 text-[13px]"
          >
            {r.name} · {r.can}
          </span>
        ))}
      </div>

      <div className="mt-6 rounded-xl border border-border p-4">
        <p className="text-[13px] font-medium text-muted-foreground">字段</p>
        <p className="mt-1 font-mono text-[13px]">{fields.join(" · ") || "id, status"}</p>
        <p className="mt-3 text-[13px] font-medium text-muted-foreground">状态机</p>
        <p className="mt-1 text-[13px]">{(states.states ?? []).join(" → ")}</p>
        <ul className="mt-2 list-disc pl-5 text-[13px] text-muted-foreground">
          {(states.transitions ?? []).map((t) => (
            <li key={t}>{t}</li>
          ))}
        </ul>
      </div>

      <div className="mt-8 grid gap-4">
        {screens.map((s) => (
          <article key={s.id} className="rounded-xl border border-border p-5">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <h2 className="font-display text-xl font-semibold">{s.name}</h2>
              <span className="text-[12px] text-muted-foreground">{s.role}</span>
            </div>
            <p className="mt-2 text-[14px]">{s.purpose}</p>
            <p className="mt-2 text-[13px] text-muted-foreground">主操作：{s.action}</p>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              <div className="rounded-lg bg-secondary p-3 text-[13px]">
                <p className="font-medium">空态</p>
                <p className="mt-1 text-muted-foreground">{s.empty}</p>
              </div>
              <div className="rounded-lg bg-secondary p-3 text-[13px]">
                <p className="font-medium">失败</p>
                <p className="mt-1 text-muted-foreground">{s.error}</p>
              </div>
            </div>
            <Button className="mt-4" type="button" disabled>
              {s.action.slice(0, 24) || "主按钮（待接）"}
            </Button>
          </article>
        ))}
      </div>

      <p className="mt-8 text-sm text-muted-foreground">
        <Link to="/agent" className="underline">
          打开 Agent
        </Link>
        （只读查询，不在本页提交写操作）
      </p>
    </section>
  );
}
