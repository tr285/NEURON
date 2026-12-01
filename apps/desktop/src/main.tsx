import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { installGlobalDiagnostics } from "./lib/runtime/diagnostics";
import "./index.css";

installGlobalDiagnostics();

const rootEl = document.getElementById("root");
if (!rootEl) {
  throw new Error("NEURON root element '#root' was not found in index.html.");
}

ReactDOM.createRoot(rootEl).render(
  <React.StrictMode>
    <ErrorBoundary title="NEURON Root Recovery">
      <App />
    </ErrorBoundary>
  </React.StrictMode>
);
