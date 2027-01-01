import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Newsreader, Inter, IBM_Plex_Mono } from "next/font/google";
import "katex/dist/katex.min.css";
import "./globals.css";

// Fuentes auto-hospedadas en build (static export): cero llamadas en
// runtime, compatibles con basePath. display swap para evitar CLS.
const serif = Newsreader({
  subsets: ["latin"], weight: ["400", "500", "600"],
  style: ["normal", "italic"], display: "swap", variable: "--font-serif",
});
const sans = Inter({ subsets: ["latin"], display: "swap", variable: "--font-sans" });
const mono = IBM_Plex_Mono({
  subsets: ["latin"], weight: ["400", "500"],
  display: "swap", variable: "--font-mono",
});

export const metadata: Metadata = {
  title: "Sistema Cuantitativo de Portafolios — investigación educativa",
  description:
    "Publicación interactiva de investigación cuantitativa: optimización de portafolios, ablación v2, riesgo EVT/factores, Monte Carlo FHS, walk-forward y regímenes HMM. Contenido educativo; no es asesoría financiera personalizada.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="es-419" className={`${serif.variable} ${sans.variable} ${mono.variable}`}>
      <body>{children}</body>
    </html>
  );
}
