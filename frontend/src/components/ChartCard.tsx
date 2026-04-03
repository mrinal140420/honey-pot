import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

interface Props {
  title: string;
  children: ReactNode;
  action?: ReactNode;
  className?: string;
}

export default function ChartCard({ title, children, action, className }: Props) {
  return (
    <div className={cn("card", className)}>
      <div className="mb-4 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-surface-700">{title}</h3>
        {action}
      </div>
      {children}
    </div>
  );
}
