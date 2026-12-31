/** L'immeuble de la saisie, avec sa porte allumée. */
export function Immeuble() {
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
      <g className="nuage">
        <path
          d="M150 70h58a9 9 0 0 0 -3 -17.5a15 15 0 0 0 -28 -5a11.5 11.5 0 0 0 -17 8a7.5 7.5 0 0 0 -10 14.5Z"
          fill="var(--dessin-plein)"
          className="fin"
        />
      </g>
      <g className="nuage b">
        <path
          d="M348 96h46.4a7.2 7.2 0 0 0 -2.4 -14a12 12 0 0 0 -22.4 -4a9.2 9.2 0 0 0 -13.6 6.4a6 6 0 0 0 -8 11.6Z"
          fill="var(--dessin-plein)"
          className="fin"
        />
      </g>
      <rect x="284" y="116" width="66" height="82" rx="2" fill="var(--dessin-ombre)" />
      <rect x="296" y="128" width="8" height="8" rx="1" className="fin" />
      <rect x="312" y="128" width="8" height="8" rx="1" className="fin" />
      <rect x="328" y="128" width="8" height="8" rx="1" className="fin" />
      <rect x="296" y="143" width="8" height="8" rx="1" className="fin" />
      <rect
        x="312"
        y="143"
        width="8"
        height="8"
        rx="1"
        className="feu"
        style={{ animationDelay: "-1.9s" }}
      />
      <rect x="328" y="143" width="8" height="8" rx="1" className="fin" />
      <rect x="296" y="158" width="8" height="8" rx="1" className="fin" />
      <rect x="312" y="158" width="8" height="8" rx="1" className="fin" />
      <rect x="328" y="158" width="8" height="8" rx="1" className="fin" />
      <rect x="296" y="173" width="8" height="8" rx="1" className="fin" />
      <rect x="312" y="173" width="8" height="8" rx="1" className="fin" />
      <rect x="328" y="173" width="8" height="8" rx="1" className="fin" />
      <rect x="196" y="48" width="96" height="150" rx="3" fill="var(--dessin-plein)" />
      <path d="M196 66h96" className="fin" />
      <rect x="209" y="78" width="10" height="10" rx="1" className="fin" />
      <rect
        x="229"
        y="78"
        width="10"
        height="10"
        rx="1"
        className="feu"
        style={{ animationDelay: "-4.7s" }}
      />
      <rect x="249" y="78" width="10" height="10" rx="1" className="fin" />
      <rect x="269" y="78" width="10" height="10" rx="1" className="fin" />
      <rect x="209" y="96" width="10" height="10" rx="1" className="fin" />
      <rect x="229" y="96" width="10" height="10" rx="1" className="fin" />
      <rect x="249" y="96" width="10" height="10" rx="1" className="fin" />
      <rect x="269" y="96" width="10" height="10" rx="1" className="fin" />
      <rect x="209" y="114" width="10" height="10" rx="1" className="fin" />
      <rect x="229" y="114" width="10" height="10" rx="1" className="fin" />
      <rect x="249" y="114" width="10" height="10" rx="1" className="fin" />
      <rect
        x="269"
        y="114"
        width="10"
        height="10"
        rx="1"
        className="feu"
        style={{ animationDelay: "-8.7s" }}
      />
      <rect
        x="209"
        y="132"
        width="10"
        height="10"
        rx="1"
        className="feu"
        style={{ animationDelay: "-8.6s" }}
      />
      <rect x="229" y="132" width="10" height="10" rx="1" className="fin" />
      <rect x="249" y="132" width="10" height="10" rx="1" className="fin" />
      <rect x="269" y="132" width="10" height="10" rx="1" className="fin" />
      <path className="d-pas" d="M234 192v-32h20v32Z" fill="var(--accent)" stroke="var(--accent)" />
      <path d="M226 154h36" strokeWidth="2.2" />
      <g className="branche" style={{ transformOrigin: "40.48% 92.68%" }}>
        <path d="M170 192V141.3" />
        <path
          d="M170 158.3c-16.15 0 -16.15 -32.3 0 -32.3s16.15 32.3 0 32.3Z"
          fill="var(--dessin-plein)"
        />
        <path d="M170 158.3v-16.15m0 7.65 4.59 -4.59" className="fin" />
      </g>
      <g className="branche b" style={{ transformOrigin: "33.33% 92.68%" }}>
        <path d="M140 192V157.9" />
        <path
          d="M140 168.9c-10.45 0 -10.45 -20.9 0 -20.9s10.45 20.9 0 20.9Z"
          fill="var(--dessin-plein)"
        />
        <path d="M140 168.9v-10.45m0 4.95 2.97 -2.97" className="fin" />
      </g>
      <g className="branche b" style={{ transformOrigin: "89.05% 92.68%" }}>
        <path d="M374 192V147.5" />
        <path
          d="M374 162.5c-14.25 0 -14.25 -28.5 0 -28.5s14.25 28.5 0 28.5Z"
          fill="var(--dessin-plein)"
        />
        <path d="M374 162.5v-14.25m0 6.75 4.05 -4.05" className="fin" />
      </g>
    </svg>
  );
}
