import { ReactNode } from "react";
import { PublicShell } from "@/components/layout/PublicShell";
export default function JobsLayout({ children }: { children: ReactNode }) {
  return <PublicShell>{children}</PublicShell>;
}
