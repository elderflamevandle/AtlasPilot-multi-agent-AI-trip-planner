import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AtlasPilot — AI Travel Planner",
  description:
    "Describe your trip and get a realistic, day-by-day itinerary with live research, weather, budget checks, and destination photos.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
