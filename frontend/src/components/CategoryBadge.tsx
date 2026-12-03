import React from "react";

interface CategoryBadgeProps {
  name: string;
  color: string;
  size?: "sm" | "md";
}

export const CategoryBadge: React.FC<CategoryBadgeProps> = ({
  name,
  color,
  size = "sm",
}) => {
  const padding = size === "sm" ? "px-2 py-0.5 text-xs" : "px-2.5 py-1 text-sm";
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full font-medium border border-slate-200 bg-white text-slate-700 ${padding}`}
    >
      <span
        className="h-2 w-2 rounded-full shrink-0"
        style={{ backgroundColor: color }}
        aria-hidden="true"
      />
      <span>{name}</span>
    </span>
  );
};

