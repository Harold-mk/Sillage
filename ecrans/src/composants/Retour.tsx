import { Signe } from "./Signes";

export function Retour({ revenir }: { revenir: () => void }) {
  return (
    <button type="button" className="retour" onClick={revenir}>
      <Signe nom="retour" />
      Entreprises
    </button>
  );
}
