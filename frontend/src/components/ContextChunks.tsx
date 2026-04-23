"use client";
import { useState } from "react";
import { ChevronDown, ChevronUp, BookOpen } from "lucide-react";

interface Chunk {
  text: string;
  source: string;
  score: number | null;
}

export function ContextChunks({ chunks }: { chunks: Chunk[] }) {
  const [open, setOpen] = useState(false);
  if (!chunks || chunks.length === 0) return null;

  return (
    <div className="mt-3 border border-purple-200 rounded-lg overflow-hidden">
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center justify-between px-3 py-2 bg-purple-50 text-purple-800 text-xs font-medium hover:bg-purple-100 transition-colors"
      >
        <span className="flex items-center gap-1.5">
          <BookOpen size={13} />
          检索依据（{chunks.length} 个知识片段）
        </span>
        {open ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
      </button>
      {open && (
        <div className="divide-y divide-purple-100">
          {chunks.map((chunk, i) => (
            <div key={i} className="px-3 py-2 bg-white">
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-medium text-slate-500">{chunk.source}</span>
                {chunk.score != null && (
                  <span className="text-xs text-slate-400">
                    相似度 {(chunk.score * 100).toFixed(1)}%
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-600 leading-relaxed line-clamp-3">{chunk.text}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
