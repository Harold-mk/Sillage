import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

/** Python affiche la page depuis la mémoire : scripts, styles et police sont donc dedans. */
function uneSeulePage(): Plugin {
  return {
    name: "une-seule-page",
    enforce: "post",
    generateBundle(_, fichiers) {
      const page = fichiers["index.html"];
      if (page?.type !== "asset") throw new Error("index.html manque");
      let html = String(page.source);
      for (const [nom, fichier] of Object.entries(fichiers)) {
        if (nom === "index.html") continue;
        const lien = new RegExp(`<(script|link)[^>]*"[./]*${nom}"[^>]*>(</script>)?`);
        const dedans =
          fichier.type === "chunk"
            ? `<script type="module">${fichier.code.replaceAll("</script", "<\\/script")}</script>`
            : `<style>${fichier.source}</style>`;
        if (!lien.test(html)) throw new Error(`${nom} n'est pas dans la page`);
        html = html.replace(lien, () => dedans);
        delete fichiers[nom];
      }
      page.source = html;
    },
  };
}

export default defineConfig({
  plugins: [react(), uneSeulePage()],
  build: { assetsInlineLimit: 100_000, modulePreload: false },
});
