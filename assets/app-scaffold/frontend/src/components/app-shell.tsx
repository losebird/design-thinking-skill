import { Link, NavLink, Outlet } from "react-router-dom";

import { cn } from "@/lib/utils";

function navClass({ isActive }: { isActive: boolean }) {
  return cn(
    "rounded-sm px-3 py-1.5 text-[13px] font-medium transition-colors",
    isActive ? "bg-secondary text-foreground" : "text-muted-foreground hover:bg-secondary hover:text-foreground",
  );
}

export function AppShell() {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-40 border-b border-border bg-background/85 backdrop-blur-xl">
        <div className="page-shell flex h-14 items-center justify-between gap-6">
          <Link to="/" className="font-display text-[18px] font-semibold tracking-[-0.045em]">
            __PROJECT_NAME__
          </Link>
          <nav className="flex items-center gap-1" aria-label="主导航">
            <NavLink to="/" end className={navClass}>
              首页
            </NavLink>
            <NavLink to="/task" className={navClass}>
              主路径
            </NavLink>
            <NavLink to="/agent" className={navClass}>
              Agent
            </NavLink>
          </nav>
        </div>
      </header>
      <main className="flex-1">
        <Outlet />
      </main>
    </div>
  );
}
