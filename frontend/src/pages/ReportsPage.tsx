import { useState } from "react";
import { downloadReportFile, useReports, useGenerateReport } from "@/api";
import type { ReportMeta, ReportRequest } from "@/api";
import {
  PageHeader,
  DataTable,
  Pagination,
  PageLoader,
  ErrorState,
  EmptyState,
} from "@/components";
import { formatDate } from "@/lib/utils";

const REPORT_TYPES = ["daily", "weekly", "monthly", "custom"] as const;
const REPORT_SECTION_OPTIONS = [
  {
    key: "overview",
    label: "Executive Summary",
    description: "High-level KPIs and report metadata.",
  },
  {
    key: "sources",
    label: "Source Intelligence",
    description: "Top IPs, countries, and services.",
  },
  {
    key: "threats",
    label: "Threat Analysis",
    description: "Risk distribution, categories, and anomalies.",
  },
  {
    key: "activity",
    label: "Activity Timeline",
    description: "Timeline and recent attack activity.",
  },
] as const;

const REPORT_SECTION_DEFAULTS: Record<ReportRequest["report_type"], string[]> = {
  daily: ["overview", "sources", "activity"],
  weekly: ["overview", "sources", "threats", "activity"],
  monthly: ["overview", "sources", "threats", "activity"],
  custom: ["overview", "sources", "threats", "activity"],
};

export default function ReportsPage() {
  const [page, setPage] = useState(1);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState<ReportRequest>({
    title: "",
    report_type: "daily",
    sections: REPORT_SECTION_DEFAULTS.daily,
  });
  const [downloadError, setDownloadError] = useState<string | null>(null);

  const reports = useReports({ page, page_size: 20 });
  const generate = useGenerateReport();
  const selectedSections = form.sections ?? [];

  function updateReportType(reportType: ReportRequest["report_type"]) {
    setForm((current) => ({
      ...current,
      report_type: reportType,
      sections: REPORT_SECTION_DEFAULTS[reportType],
    }));
  }

  function toggleSection(sectionKey: string) {
    setForm((current) => {
      const sections = current.sections ?? [];
      const nextSections = sections.includes(sectionKey)
        ? sections.filter((section) => section !== sectionKey)
        : [...sections, sectionKey];
      return {
        ...current,
        sections: nextSections,
      };
    });
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    generate.mutate(form, {
      onSuccess: () => {
        setPage(1);
        setShowForm(false);
        setForm({ title: "", report_type: "daily", sections: REPORT_SECTION_DEFAULTS.daily });
      },
    });
  }

  async function handleDownload(reportId: string) {
    setDownloadError(null);
    try {
      await downloadReportFile(reportId, "html");
    } catch (err) {
      setDownloadError(err instanceof Error ? err.message : "Download failed");
    }
  }

  async function handleDownloadPdf(reportId: string) {
    setDownloadError(null);
    try {
      await downloadReportFile(reportId, "pdf");
    } catch (err) {
      setDownloadError(err instanceof Error ? err.message : "Download failed");
    }
  }

  const columns = [
    { key: "title", header: "Title", render: (r: ReportMeta) => <span className="font-medium">{r.title}</span> },
    { key: "report_type", header: "Type", render: (r: ReportMeta) => <span className="badge bg-brand-50 text-brand-700">{r.report_type}</span> },
    {
      key: "status",
      header: "Status",
      render: (r: ReportMeta) => {
        const color =
          r.status === "completed" ? "bg-green-100 text-green-800" :
          r.status === "failed" ? "bg-red-100 text-red-800" :
          r.status === "ready" ? "bg-blue-100 text-blue-800" :
          "bg-amber-100 text-amber-800";
        return <span className={`badge ${color}`}>{r.status}</span>;
      },
    },
    { key: "created_at", header: "Created", render: (r: ReportMeta) => <span className="text-xs">{formatDate(r.created_at)}</span> },
    { key: "completed_at", header: "Completed", render: (r: ReportMeta) => <span className="text-xs">{formatDate(r.completed_at)}</span> },
    {
      key: "actions",
      header: "Actions",
      render: (r: ReportMeta) => (
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => handleDownload(r.report_id)}
            disabled={r.status === "failed"}
            className="rounded-md border border-surface-200 px-3 py-1.5 text-xs font-medium text-surface-700 transition hover:bg-surface-50 disabled:cursor-not-allowed disabled:opacity-50"
            title={r.status === "failed" ? "Report generation failed" : "Generate and download branded report (HTML)"}
          >
            HTML
          </button>
          <button
            type="button"
            onClick={() => handleDownloadPdf(r.report_id)}
            disabled={r.status === "failed"}
            className="rounded-md bg-brand-600 px-3 py-1.5 text-xs font-medium text-white transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
            title={r.status === "failed" ? "Report generation failed" : "Generate and download branded report (PDF)"}
          >
            PDF
          </button>
        </div>
      ),
    },
  ];

  return (
    <>
      <PageHeader
        title="Reports"
        subtitle="Generate reports and download directly (no server file storage)"
        action={
          <button
            onClick={() => setShowForm(!showForm)}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-brand-700"
          >
            {showForm ? "Cancel" : "Generate Report"}
          </button>
        }
      />

      {/* Generate form */}
      {showForm && (
        <form onSubmit={handleSubmit} className="card mb-8 space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="text-xs font-medium text-surface-500">Title</label>
              <input
                type="text"
                required
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                className="mt-1 block w-full rounded-lg border px-3 py-2 text-sm focus:border-brand-500 focus:ring-1 focus:ring-brand-500"
                placeholder="Weekly Security Summary"
              />
            </div>
            <div>
              <label className="text-xs font-medium text-surface-500">Type</label>
              <select
                value={form.report_type}
                onChange={(e) => updateReportType(e.target.value as ReportRequest["report_type"])}
                className="mt-1 block w-full rounded-lg border px-3 py-2 text-sm focus:border-brand-500 focus:ring-1 focus:ring-brand-500"
              >
                {REPORT_TYPES.map((t) => (
                  <option key={t} value={t}>{t.charAt(0).toUpperCase() + t.slice(1)}</option>
                ))}
              </select>
            </div>
          </div>
          <div className="rounded-xl border border-surface-200 bg-surface-50/80 p-4">
            <div className="flex items-center justify-between gap-4">
              <div>
                <p className="text-sm font-semibold text-surface-900">Report sections</p>
                <p className="text-xs text-surface-500">Select only the sections you want generated in HTML and PDF.</p>
              </div>
              <button
                type="button"
                onClick={() => setForm((current) => ({ ...current, sections: REPORT_SECTION_DEFAULTS[current.report_type] }))}
                className="rounded-lg border border-brand-200 bg-white px-3 py-2 text-xs font-medium text-brand-700 transition hover:bg-brand-50"
              >
                Restore defaults
              </button>
            </div>
            <div className="mt-4 grid gap-3 md:grid-cols-2">
              {REPORT_SECTION_OPTIONS.map((section) => {
                const checked = selectedSections.includes(section.key);
                return (
                  <label
                    key={section.key}
                    className={`flex cursor-pointer items-start gap-3 rounded-xl border p-3 transition ${checked ? "border-brand-300 bg-brand-50/70" : "border-surface-200 bg-white hover:border-brand-200 hover:bg-surface-50"}`}
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleSection(section.key)}
                      className="mt-1 h-4 w-4 rounded border-surface-300 text-brand-600 focus:ring-brand-500"
                    />
                    <span>
                      <span className="block text-sm font-semibold text-surface-900">{section.label}</span>
                      <span className="block text-xs text-surface-500">{section.description}</span>
                    </span>
                  </label>
                );
              })}
            </div>
          </div>
          {form.report_type === "custom" && (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="text-xs font-medium text-surface-500">Start Date</label>
                <input
                  type="datetime-local"
                  onChange={(e) => setForm({ ...form, start: e.target.value ? new Date(e.target.value).toISOString() : undefined })}
                  className="mt-1 block w-full rounded-lg border px-3 py-2 text-sm focus:border-brand-500 focus:ring-1 focus:ring-brand-500"
                />
              </div>
              <div>
                <label className="text-xs font-medium text-surface-500">End Date</label>
                <input
                  type="datetime-local"
                  onChange={(e) => setForm({ ...form, end: e.target.value ? new Date(e.target.value).toISOString() : undefined })}
                  className="mt-1 block w-full rounded-lg border px-3 py-2 text-sm focus:border-brand-500 focus:ring-1 focus:ring-brand-500"
                />
              </div>
            </div>
          )}
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={generate.isPending}
              className="rounded-lg bg-brand-600 px-6 py-2 text-sm font-medium text-white transition hover:bg-brand-700 disabled:opacity-50"
            >
              {generate.isPending ? "Generating…" : "Generate"}
            </button>
          </div>
        </form>
      )}

      {generate.isError && (
        <div className="mb-4">
          <ErrorState message={generate.error.message} />
        </div>
      )}

      {downloadError && (
        <div className="mb-4">
          <ErrorState message={downloadError} />
        </div>
      )}

      {/* Reports list */}
      {reports.isLoading ? (
        <PageLoader />
      ) : reports.isError ? (
        <ErrorState message={reports.error.message} />
      ) : !reports.data?.items.length ? (
        <EmptyState message="No reports generated yet" />
      ) : (
        <div className="card p-0 overflow-hidden">
          <DataTable
            columns={columns}
            data={reports.data.items}
            keyFn={(r) => r.report_id}
          />
          <div className="border-t px-4 py-3">
            <Pagination page={page} pages={reports.data.pages} onPageChange={setPage} />
          </div>
        </div>
      )}
    </>
  );
}
