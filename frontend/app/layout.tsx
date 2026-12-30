import type { Metadata } from "next";
import "./globals.css";
import Chrome from "@/components/Chrome";
import Providers from "@/components/Providers";

export const metadata: Metadata = {
  title: "EEFA — Energy Economy & Financial Analysis",
  description:
    "Modular techno-economic platform: LCOE/VALCOE, project finance, ICVCM carbon & CBDC settlement, Monte Carlo, real options, pro-forma, dispatch, climate resilience and reporting.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <a className="skip" href="#main">
          Skip to main content
        </a>
        <Providers>
          <Chrome>{children}</Chrome>
        </Providers>
      </body>
    </html>
  );
}
