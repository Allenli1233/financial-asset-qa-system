"use client";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { User, Bot, AlertCircle } from "lucide-react";
import { QueryTypeBadge } from "./QueryTypeBadge";
import { ContextChunks } from "./ContextChunks";
import type { Message } from "@/lib/api";
import clsx from "clsx";

export function MessageBubble({ msg }: { msg: Message }) {
  const isUser = msg.role === "user";

  if (isUser) {
    return (
      <div className="flex justify-end gap-2.5">
        <div className="max-w-[75%] bg-brand-600 text-white rounded-2xl rounded-tr-sm px-4 py-3 shadow-sm">
          <p className="text-sm leading-relaxed">{msg.content}</p>
        </div>
        <div className="flex-shrink-0 w-8 h-8 rounded-full bg-brand-600 flex items-center justify-center">
          <User size={15} className="text-white" />
        </div>
      </div>
    );
  }

  return (
    <div className="flex gap-2.5">
      <div className="flex-shrink-0 w-8 h-8 rounded-full bg-slate-700 flex items-center justify-center">
        <Bot size={15} className="text-white" />
      </div>
      <div className="max-w-[80%] flex flex-col gap-2">
        {/* Meta bar */}
        <div className="flex items-center gap-2 flex-wrap">
          {msg.query_type && <QueryTypeBadge type={msg.query_type} />}
          {msg.ticker && (
            <span className="text-xs font-mono bg-slate-100 text-slate-700 px-2 py-0.5 rounded border border-slate-200">
              {msg.ticker}
            </span>
          )}
          <span className="text-xs text-slate-400">
            {msg.timestamp.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" })}
          </span>
        </div>

        {/* Answer content */}
        <div
          className={clsx(
            "rounded-2xl rounded-tl-sm px-4 py-3 shadow-sm prose prose-sm max-w-none",
            msg.error
              ? "bg-red-50 border border-red-200"
              : "bg-white border border-slate-200"
          )}
        >
          {msg.error && (
            <div className="flex items-center gap-1.5 text-red-600 mb-2 text-xs font-medium">
              <AlertCircle size={13} />
              请求出错
            </div>
          )}
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
        </div>

        {/* RAG context */}
        {msg.context_chunks && msg.context_chunks.length > 0 && (
          <ContextChunks chunks={msg.context_chunks} />
        )}
      </div>
    </div>
  );
}
