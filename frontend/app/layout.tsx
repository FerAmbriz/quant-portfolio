import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "Sistema Cuantitativo de Portafolios — investigación educativa",
  description:
    "Pipeline cuantitativo reproducible de optimización de portafolios: perfiles, riesgo, Monte Carlo, validación walk-forward y score de timing. Contenido educativo y de investigación; no es asesoría financiera personalizada.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="es-419">
      <body>{children}</body>
    </html>
  );
}
