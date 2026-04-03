import { cn, riskColor } from "@/lib/utils";

interface Props {
  level?: string | null;
  className?: string;
}

export default function RiskBadge({ level, className }: Props) {
  if (!level) return <span className="text-surface-400 text-xs">—</span>;
  return (
    <span className={cn("badge", riskColor(level), className)}>
      {level}
    </span>
  );
}
