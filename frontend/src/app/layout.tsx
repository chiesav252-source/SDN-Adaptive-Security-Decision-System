import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SDN Adaptive Security DSS | Real-Time Analytics & RL",
  description:
    "An Intelligent Decision Support System for Adaptive Security in Software-Defined Networks Using Real-Time Network Analytics and Reinforcement Learning",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen antialiased selection:bg-cyan-500/30">{children}</body>
    </html>
  );
}
