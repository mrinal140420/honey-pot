import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { cn } from "@/lib/utils";

interface Props {
  title: string;
  value: string | number;
  subtitle?: string;
  icon?: ReactNode;
  trend?: { value: number; label: string };
  className?: string;
  to?: string;
}

export default function KpiCard({ title, value, subtitle, icon, trend, className, to }: Props) {
  const baseClassName = cn(
    "card flex items-start gap-4 transition",
    to && "cursor-pointer hover:-translate-y-0.5 hover:border-brand-300 hover:shadow-md",
    className
  );

  const content = (
    <>
      {icon && (
        <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
          {icon}
        </div>
      )}
      <div className="min-w-0 flex-1">
        <p className="text-sm font-medium text-surface-500">{title}</p>
        <p className="mt-1 text-2xl font-bold tabular-nums">{value}</p>
        {subtitle && <p className="mt-0.5 text-xs text-surface-400">{subtitle}</p>}
        {trend && (
          <p
            className={cn(
              "mt-1 text-xs font-medium",
              trend.value >= 0 ? "text-red-600" : "text-green-600"
            )}
          >
            {trend.value >= 0 ? "▲" : "▼"} {Math.abs(trend.value)}% {trend.label}
          </p>
        )}
      </div>
    </>
  );

  if (to) {
    return (
      <Link to={to} className={baseClassName} aria-label={title}>
        {content}
      </Link>
    );
  }

  return <div className={baseClassName}>{content}</div>;
}
