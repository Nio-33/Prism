import type { Metadata } from "next";
import "../styles/globals.css";

export const metadata: Metadata = {
  title: "Prism — refract every URL into its full spectrum",
  description:
    "Open-source continuous web posture monitoring. Scan any URL across security, performance, SEO, accessibility, and infrastructure. Get a grade and a fix.",
  metadataBase: new URL(
    process.env.NEXT_PUBLIC_PRISM_URL ?? "https://prism.oriverse.world",
  ),
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen relative">{children}</body>
    </html>
  );
}
