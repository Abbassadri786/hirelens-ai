import type { Metadata } from "next";
import { AppThemeProvider } from "@/components/AppThemeProvider";
import AuthGate from "@/components/auth/AuthGate";
import { NotificationCenter } from "@/components/common/NotificationCenter";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "HireLens AI",
    template: "%s | HireLens AI",
  },
  description: "Explainable AI-powered recruitment screening workspace.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>
        <AppThemeProvider>
          <NotificationCenter />
          <AuthGate>{children}</AuthGate>
        </AppThemeProvider>
      </body>
    </html>
  );
}
