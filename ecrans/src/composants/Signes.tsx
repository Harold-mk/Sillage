/** Les petits signes posés dans un bouton. Le mot à côté dit toujours la même chose. */
const TRACES = {
  filtrer: {
    large: 18,
    haut: 18,
    trait:
      "M2.5 5.5h5M12 5.5h3.5M2.5 12.5H6M10.5 12.5h5M11.9 5.5a2.1 2.1 0 1 1-4.2 0 2.1 2.1 0 0 1 4.2 0M10.3 12.5a2.1 2.1 0 1 1-4.2 0 2.1 2.1 0 0 1 4.2 0",
  },
  retour: { large: 14, haut: 12, trait: "M13 6H1.5M6 1.5 1.5 6 6 10.5" },
  suite: { large: 14, haut: 12, trait: "M1 6h11.5M8 1.5 12.5 6 8 10.5" },
  ouvrir: { large: 8, haut: 14, trait: "m1 1 6 6-6 6" },
  bas: { large: 12, haut: 8, trait: "m1.5 1.5 4.5 4.5 4.5-4.5" },
  haut: { large: 12, haut: 8, trait: "M1.5 6 6 1.5 10.5 6" },
  coche: { large: 12, haut: 10, trait: "m1.5 5.3 3 3 6-6.8" },
  croix: { large: 12, haut: 12, trait: "m2.5 2.5 7 7M9.5 2.5l-7 7" },
};

export function Signe({ nom }: { nom: keyof typeof TRACES }) {
  const { large, haut, trait } = TRACES[nom];
  return (
    <svg
      aria-hidden="true"
      className="signe"
      width={large}
      height={haut}
      viewBox={`0 0 ${large} ${haut}`}
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={trait} />
    </svg>
  );
}
