import type { Metadata } from "next";

// Self-hosted via @fontsource rather than next/font/google: both Martel
// (an inscriptional slab serif designed for Devanagari pairing) and Hind
// (its companion body face) ship as local static files, so there is no
// runtime or build-time dependency on fonts.googleapis.com — more robust
// in restricted-network CI/build environments and avoids a third-party
// font request from every visitor's browser.
import "@fontsource/martel/400.css";
import "@fontsource/martel/600.css";
import "@fontsource/martel/700.css";
import "@fontsource/martel/800.css";
import "@fontsource/martel/900.css";
import "@fontsource/martel/devanagari-700.css";
import "@fontsource/hind/300.css";
import "@fontsource/hind/400.css";
import "@fontsource/hind/500.css";
import "@fontsource/hind/600.css";
import "@fontsource/hind/700.css";
import "@fontsource/hind/devanagari-400.css";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "Sanatan Raksha — सनातन रक्षा",
    template: "%s · Sanatan Raksha",
  },
  description:
    "An AI-powered platform for Sanatan heritage documentation, temple intelligence, legal awareness and community support — evidence-based, transparent and privacy-conscious.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="font-body antialiased">{children}</body>
    </html>
  );
}
