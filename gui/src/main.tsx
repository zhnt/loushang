import { AccessGate } from "./access/AccessGate";
import { foregroundPage } from "./access/session";
import React from "react";
import ReactDOM from "react-dom/client";
import { initializeI18n } from "./i18n";
import LocalHostGate from "./LocalHostGate";

void initializeI18n().then(() => ReactDOM.createRoot(document.getElementById("root") as HTMLElement).render(
  <React.StrictMode>
    {foregroundPage() ? <AccessGate><LocalHostGate /></AccessGate> : <LocalHostGate />}
  </React.StrictMode>,
));
