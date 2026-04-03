import { Link } from "react-router-dom";
import { Ban, ArrowLeft } from "lucide-react";

const BASE = "/projects/honeyshield";

export default function ForbiddenPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-surface-50 px-6 py-10">
      <div className="w-full max-w-xl rounded-2xl border border-surface-200 bg-white p-8 text-center shadow-sm">
        <div className="mx-auto mb-4 inline-flex rounded-full bg-red-100 p-3 text-red-600">
          <Ban className="h-6 w-6" />
        </div>
        <h1 className="text-2xl font-bold text-surface-900">Access denied</h1>
        <p className="mt-2 text-sm text-surface-600">
          Your account does not currently have permission to open this section.
        </p>
        <Link
          to={BASE}
          className="mt-6 inline-flex items-center gap-2 rounded-lg bg-surface-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-surface-800"
        >
          <ArrowLeft className="h-4 w-4" />
          Return to dashboard
        </Link>
      </div>
    </div>
  );
}
