import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "MyVoice MyCyberSecurity — Officer Voice Console",
  description: "Your Voice. Your Cybersecurity. Your Control. Voice-first multi-agent AI assistant for government cybersecurity, audit & compliance.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-slate-100 text-slate-900 antialiased">{children}</body>
    </html>
  );
}
