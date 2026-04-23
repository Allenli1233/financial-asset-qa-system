"use client";
import { TrendingUp, BookOpen, BarChart2 } from "lucide-react";

const SUGGESTIONS = [
  {
    icon: TrendingUp,
    category: "实时行情",
    questions: [
      "阿里巴巴当前股价是多少？",
      "特斯拉今日涨跌情况如何？",
      "苹果公司最新股价？",
    ],
  },
  {
    icon: BarChart2,
    category: "走势分析",
    questions: [
      "BABA 最近 7 天涨跌情况如何？",
      "特斯拉近 30 日走势如何？",
      "英伟达近期趋势是什么？",
    ],
  },
  {
    icon: BookOpen,
    category: "金融知识",
    questions: [
      "什么是市盈率（P/E）？",
      "收入和净利润有什么区别？",
      "什么是自由现金流？",
    ],
  },
];

interface Props {
  onSelect: (q: string) => void;
}

export function SuggestedQuestions({ onSelect }: Props) {
  return (
    <div className="py-8 px-4">
      <div className="text-center mb-8">
        <h2 className="text-2xl font-bold text-slate-800 mb-2">金融资产问答系统</h2>
        <p className="text-slate-500 text-sm">
          基于实时行情数据 + RAG 知识检索，提供结构化、数据驱动的金融分析
        </p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 max-w-3xl mx-auto">
        {SUGGESTIONS.map((group) => {
          const Icon = group.icon;
          return (
            <div key={group.category} className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <div className="flex items-center gap-2 mb-3">
                <div className="w-7 h-7 bg-brand-100 rounded-lg flex items-center justify-center">
                  <Icon size={14} className="text-brand-600" />
                </div>
                <span className="text-xs font-semibold text-slate-600 uppercase tracking-wide">
                  {group.category}
                </span>
              </div>
              <div className="flex flex-col gap-1.5">
                {group.questions.map((q) => (
                  <button
                    key={q}
                    onClick={() => onSelect(q)}
                    className="text-left text-sm text-slate-600 hover:text-brand-700 hover:bg-brand-50 rounded-lg px-2 py-1.5 transition-colors leading-snug"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
