import React from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import type { Category, CategoryDistributionItem } from "../types/email";

interface CategoriesPageProps {
  categories: Category[];
  distribution: CategoryDistributionItem[];
}

export const CategoriesPage: React.FC<CategoriesPageProps> = ({
  categories,
  distribution,
}) => {
  const navigate = useNavigate();
  const distMap = new Map(distribution.map((item) => [item.slug, item]));

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-lg font-semibold text-slate-900">Email Categories</h2>
        <p className="text-sm text-slate-500">
          All 12 intelligent categories used for multi-label email segregation.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {categories.map((cat) => {
          const stats = distMap.get(cat.slug);
          return (
            <div
              key={cat.slug}
              className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-2xs"
            >
              <div>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span
                      className="h-3 w-3 rounded-full"
                      style={{ backgroundColor: cat.color }}
                    />
                    <h3 className="text-base font-semibold text-slate-900">{cat.name}</h3>
                  </div>
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
                    {stats?.count ?? 0} ({stats?.percentage ?? 0}%)
                  </span>
                </div>
                <p className="mt-2 text-xs leading-relaxed text-slate-600">{cat.description}</p>
              </div>

              <button
                type="button"
                onClick={() => navigate(`/inbox?category=${encodeURIComponent(cat.slug)}`)}
                className="mt-4 inline-flex items-center gap-1.5 text-xs font-semibold text-brand-600 hover:text-brand-700"
              >
                <span>Open {cat.name} emails</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
};

