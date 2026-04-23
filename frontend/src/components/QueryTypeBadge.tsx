import clsx from "clsx";

const TYPE_CONFIG: Record<string, { label: string; color: string }> = {
  market_price: { label: "实时行情", color: "bg-emerald-100 text-emerald-800 border-emerald-200" },
  market_history: { label: "历史走势", color: "bg-blue-100 text-blue-800 border-blue-200" },
  market_analysis: { label: "原因分析", color: "bg-amber-100 text-amber-800 border-amber-200" },
  knowledge: { label: "知识检索", color: "bg-purple-100 text-purple-800 border-purple-200" },
  unknown: { label: "通用回答", color: "bg-slate-100 text-slate-600 border-slate-200" },
};

export function QueryTypeBadge({ type }: { type: string }) {
  const config = TYPE_CONFIG[type] || TYPE_CONFIG.unknown;
  return (
    <span
      className={clsx(
        "inline-flex items-center text-xs font-medium px-2 py-0.5 rounded-full border",
        config.color
      )}
    >
      {config.label}
    </span>
  );
}
