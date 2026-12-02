import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";

export function HomePage() {
  const [health, setHealth] = useState<{ ok: boolean; project?: string } | null>(null);

  useEffect(() => {
    api
      .health()
      .then(setHealth)
      .catch(() => setHealth({ ok: false }));
  }, []);

  return (
    <section className="dot-grid">
      <div className="page-shell py-20">
        <p className="mb-3 text-[12px] font-medium uppercase tracking-[0.14em] text-muted-foreground">V1 空壳</p>
        <h1 className="font-display text-5xl font-semibold tracking-[-0.04em]">来料快检</h1>
        <p className="mt-4 max-w-xl text-[17px] text-muted-foreground">拍一张，留下判定</p>
        <p className="mt-6 max-w-xl text-sm text-muted-foreground">
          主路径在 <code className="font-mono text-[13px]">/task</code>
          （信息结构占位）。按 <code className="font-mono text-[13px]">docs/spec.md</code> 接上业务。
        </p>
        <div className="mt-8">
          <Button asChild>
            <Link to="/task">打开主路径</Link>
          </Button>
          <Button asChild variant="outline">
            <Link to="/agent">打开 Agent</Link>
          </Button>
        </div>
        <p className="mt-6 text-sm text-muted-foreground">
          后端：{health == null ? "检查中…" : health.ok ? "已连接" : "未连接（先启动 backend）"}
        </p>
      </div>
    </section>
  );
}
