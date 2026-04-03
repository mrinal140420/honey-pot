import { ChevronLeft, ChevronRight } from "lucide-react";
import { cn } from "@/lib/utils";

interface Props {
  page: number;
  pages: number;
  onPageChange: (page: number) => void;
  className?: string;
}

export default function Pagination({ page, pages, onPageChange, className }: Props) {
  if (pages <= 1) return null;
  return (
    <div className={cn("flex items-center justify-between", className)}>
      <p className="text-xs text-surface-500">
        Page {page} of {pages}
      </p>
      <div className="flex items-center gap-1">
        <button
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
          className="inline-flex items-center rounded-md border px-2 py-1.5 text-xs font-medium text-surface-700 transition hover:bg-surface-100 disabled:opacity-40"
        >
          <ChevronLeft className="h-4 w-4" />
        </button>
        <button
          disabled={page >= pages}
          onClick={() => onPageChange(page + 1)}
          className="inline-flex items-center rounded-md border px-2 py-1.5 text-xs font-medium text-surface-700 transition hover:bg-surface-100 disabled:opacity-40"
        >
          <ChevronRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}
