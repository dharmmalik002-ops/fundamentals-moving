import type { Metadata } from "next";
import "./globals.css";
import Nav from "@/components/Nav";

export const metadata: Metadata = {
  title: "CatalystDesk — Indian Stock Catalyst Tracker",
  description:
    "Daily intelligence terminal for materially positive fundamental catalysts in NSE/BSE listed companies.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="flex min-h-screen">
          <Nav />
          <main className="min-w-0 flex-1">
            <div className="mx-auto max-w-6xl px-6 py-8 lg:px-10">{children}</div>
            <footer className="border-t border-ink-800 px-6 py-5 text-center text-xs text-ink-400">
              CatalystDesk is an information tool, not investment advice. Verify every
              catalyst against the original filing before trading.
            </footer>
          </main>
        </div>
      </body>
    </html>
  );
}
