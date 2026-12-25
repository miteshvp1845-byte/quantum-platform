import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  title: "Quantum Algorithm Studio",
  description: "Interactive quantum circuit simulator and AI tutor",
};
export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
