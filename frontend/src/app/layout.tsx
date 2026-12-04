import type { Metadata } from "next";
import { Libre_Franklin, Source_Code_Pro } from "next/font/google";
import "./globals.css";

// Libre Franklin for the interface and Source Code Pro for figures: both descend from the American
// gothics of workshop manuals and tool catalogues, both are under the SIL Open Font License.
// next/font downloads them at build time and serves them from the app itself, so the desktop app
// shows them offline.
const sans = Libre_Franklin({ subsets: ["latin"], variable: "--font-sans" });
const mono = Source_Code_Pro({ subsets: ["latin"], variable: "--font-mono" });

export const metadata: Metadata = {
  title: "FORGE — AI Engineering Design Studio",
  description: "Natural language to real, editable, manufacturable parametric CAD.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className={`${sans.variable} ${mono.variable} font-sans antialiased`}>{children}</body>
    </html>
  );
}
