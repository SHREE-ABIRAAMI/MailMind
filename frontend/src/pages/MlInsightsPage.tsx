import React, { useEffect, useState } from "react";
import { mailmindApi } from "../services/api";
import type { MlEvaluationReport } from "../types/email";

export const MlInsightsPage: React.FC = () => {
  const [report, setReport] = useState<MlEvaluationReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    mailmindApi
      .getMlEvaluation()
      .then(setReport)
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load ML evaluation report.")
      )
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="text-sm text-slate-500">Loading model evaluation metrics...</div>;
  }
  if (error) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        {error}
      </div>
    );
  }
  if (!report) return null;

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">
              Email Classifier Scientific Evaluation
            </h2>
            <p className="text-xs text-slate-500">
              Version: {report.model_version} • Active Model:{" "}
              <strong>{report.selected_model}</strong> • Split: {report.split_strategy}
            </p>
          </div>
          <span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700 border border-indigo-200">
            Train: {report.train_samples} / Held-out Test: {report.test_samples}
          </span>
        </div>

        <h3 className="mt-5 mb-2 text-sm font-semibold text-slate-800">
          Baseline Model Comparison (Held-Out Test Set)
        </h3>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 text-left text-slate-600">
              <tr>
                <th className="px-3 py-2 font-semibold">Model</th>
                <th className="px-3 py-2 font-semibold">Primary Acc</th>
                <th className="px-3 py-2 font-semibold">Macro Precision</th>
                <th className="px-3 py-2 font-semibold">Macro Recall</th>
                <th className="px-3 py-2 font-semibold">Macro F1</th>
                <th className="px-3 py-2 font-semibold">Multi-Label Micro F1</th>
                <th className="px-3 py-2 font-semibold">Hamming Loss</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {report.baseline_comparison.map((row) => (
                <tr
                  key={row.model_name}
                  className={
                    row.model_name === report.selected_model ? "bg-indigo-50/40 font-medium" : ""
                  }
                >
                  <td className="px-3 py-2 text-slate-900">{row.model_name}</td>
                  <td className="px-3 py-2">{(row.primary_accuracy * 100).toFixed(1)}%</td>
                  <td className="px-3 py-2">{(row.primary_macro_precision * 100).toFixed(1)}%</td>
                  <td className="px-3 py-2">{(row.primary_macro_recall * 100).toFixed(1)}%</td>
                  <td className="px-3 py-2">{(row.primary_macro_f1 * 100).toFixed(1)}%</td>
                  <td className="px-3 py-2">{(row.multilabel_micro_f1 * 100).toFixed(1)}%</td>
                  <td className="px-3 py-2">{row.multilabel_hamming_loss.toFixed(4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <h3 className="mb-3 text-sm font-semibold text-slate-800">
          Per-Category Held-Out Performance ({report.selected_model})
        </h3>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 text-left text-slate-600">
              <tr>
                <th className="px-3 py-2 font-semibold">Category</th>
                <th className="px-3 py-2 font-semibold">Precision</th>
                <th className="px-3 py-2 font-semibold">Recall</th>
                <th className="px-3 py-2 font-semibold">F1-Score</th>
                <th className="px-3 py-2 font-semibold">Support</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {Object.entries(report.selected_model_metrics.per_category_report).map(
                ([cat, vals]) => (
                  <tr key={cat}>
                    <td className="px-3 py-2 capitalize font-medium text-slate-900">{cat}</td>
                    <td className="px-3 py-2">{(vals.precision * 100).toFixed(1)}%</td>
                    <td className="px-3 py-2">{(vals.recall * 100).toFixed(1)}%</td>
                    <td className="px-3 py-2">{(vals.f1_score * 100).toFixed(1)}%</td>
                    <td className="px-3 py-2">{vals.support}</td>
                  </tr>
                )
              )}
            </tbody>
          </table>
        </div>
      </div>

      <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900 space-y-1">
        <p className="font-semibold">Documented Limitations</p>
        <ul className="list-disc pl-4 space-y-1">
          {report.limitations.map((lim, idx) => (
            <li key={idx}>{lim}</li>
          ))}
        </ul>
      </div>
    </div>
  );
};

