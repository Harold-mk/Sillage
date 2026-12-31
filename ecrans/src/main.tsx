import { createRoot } from "react-dom/client";
import { App } from "./App";
import "./styles/valeurs.css";
import "./styles/sillage.css";

const racine = document.getElementById("racine");
if (racine) createRoot(racine).render(<App />);
