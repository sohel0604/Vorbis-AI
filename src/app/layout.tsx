import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Vorbis AI | Meeting to product",
  description: "Turn live product conversations into approved specifications and working software.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
