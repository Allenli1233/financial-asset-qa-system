import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "金融资产问答系统 | Financial Asset QA",
  description: "基于大模型的金融资产问答系统，提供实时行情、趋势分析与金融知识解答",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body className="min-h-screen bg-slate-50">{children}</body>
    </html>
  );
}
