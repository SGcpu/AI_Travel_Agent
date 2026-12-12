import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "TrackMind | Rail & Air Travel Agent",
  description: "Your AI travel companion for Indian Railways, live flight status, airport codes, and Air India policies",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className={`${inter.className} antialiased text-slate-900 dark:text-slate-100 bg-slate-50 dark:bg-slate-950`}>
        {children}
      </body>
    </html>
  );
}
