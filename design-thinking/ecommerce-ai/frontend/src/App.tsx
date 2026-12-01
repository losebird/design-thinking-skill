import { Route, Routes } from "react-router-dom";

import { AppShell } from "@/components/app-shell";
import { AgentPage } from "@/pages/agent-page";
import { HomePage } from "@/pages/home-page";

export default function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<HomePage />} />
        <Route path="agent" element={<AgentPage />} />
      </Route>
    </Routes>
  );
}
