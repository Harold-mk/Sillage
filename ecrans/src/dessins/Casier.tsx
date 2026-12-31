/** Le casier de l'import, où deux feuilles tombent l'une après l'autre. */
export function Casier() {
  return (
    <svg
      aria-hidden="true"
      className="dessin"
      viewBox="0 0 420 205"
      fill="none"
      stroke="var(--dessin-trait)"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <clipPath id="fente">
        <path d="M0-60h420v226H0Z" />
      </clipPath>
      <path d="M176 166v-10h148v10" fill="var(--dessin-ombre)" />
      <g clipPath="url(#fente)">
        <Feuille />
        <Feuille suivante />
      </g>
      <path d="M160 166h180v32H160Z" fill="var(--dessin-plein)" />
      <path d="M224 180h52" strokeWidth="2.2" />
      <g className="branche" style={{ transformOrigin: "30.48% 92.68%" }}>
        <path d="M128 192V152.6" />
        <path
          d="M128 166.6c-13.3 0 -13.3 -26.6 0 -26.6s13.3 26.6 0 26.6Z"
          fill="var(--dessin-plein)"
        />
        <path d="M128 166.6v-13.3m0 6.3 3.78 -3.78" className="fin" />
      </g>
      <g className="branche b" style={{ transformOrigin: "89.52% 92.68%" }}>
        <path d="M376 192V159.9" />
        <path
          d="M376 170.9c-10.45 0 -10.45 -20.9 0 -20.9s10.45 20.9 0 20.9Z"
          fill="var(--dessin-plein)"
        />
        <path d="M376 170.9v-10.45m0 4.95 2.97 -2.97" className="fin" />
      </g>
    </svg>
  );
}

function Feuille({ suivante }: { suivante?: true }) {
  return (
    <g className={suivante ? "feuille b" : "feuille"}>
      <g transform="translate(206 76)">
        <rect width="88" height="104" rx="5" fill="var(--dessin-plein)" />
        <path d="M12 16h32" stroke="var(--accent)" strokeWidth="2.4" />
        <path d="M12 29h64M12 39h52M12 49h60M12 59h38M12 69h64" className="fin" />
      </g>
    </g>
  );
}
