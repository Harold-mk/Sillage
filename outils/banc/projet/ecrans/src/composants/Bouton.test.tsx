import { expect, test } from "vitest";
import { Bouton } from "./Bouton";

test("le bouton garde l'action reçue", () => {
  const action = () => {};
  expect(Bouton({ children: "Enregistrer", action }).props.onClick).toBe(action);
});
