import React from "react";
import ReactDOM from "react-dom/client";
import "./index.css";
import TspGen from "./AlgGen";

ReactDOM.createRoot(document.getElementById("root") as HTMLElement).render(
  <React.StrictMode>
    <TspGen />
  </React.StrictMode>
);
