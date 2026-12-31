type Props = { texte: string; ecrire: (texte: string) => void; valider: () => void };

/** La recherche par nom. Dans la liste, elle répond à chaque lettre ; ailleurs, avec Entrée. */
export function Recherche({ texte, ecrire, valider }: Props) {
  return (
    <label className="recherche">
      <svg
        aria-hidden="true"
        width="18"
        height="18"
        viewBox="0 0 18 18"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
      >
        <circle cx="8" cy="8" r="5" />
        <path d="m11.8 11.8 3.7 3.7" />
      </svg>
      <input
        id="recherche"
        type="search"
        aria-label="Chercher une entreprise"
        placeholder="Chercher une entreprise"
        autoComplete="off"
        spellCheck={false}
        value={texte}
        onChange={(saisie) => ecrire(saisie.target.value)}
        onKeyDown={(touche) => touche.key === "Enter" && valider()}
      />
    </label>
  );
}
