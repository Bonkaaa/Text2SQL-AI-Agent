import React from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

/** Render formatted answers without raw HTML or remote images. */
export function InlineAnswer({ text }: { text: string }) {
  return (
    <div className="answer-markdown break-words space-y-2">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        skipHtml
        components={{
          p: ({ children }) => <p className="m-0">{children}</p>,
          ul: ({ children }) => <ul className="list-disc space-y-1 pl-5">{children}</ul>,
          ol: ({ children }) => <ol className="list-decimal space-y-1 pl-5">{children}</ol>,
          table: ({ children }) => <div className="overflow-x-auto"><table className="w-full text-left">{children}</table></div>,
          th: ({ children }) => <th className="border-b border-line p-2">{children}</th>,
          td: ({ children }) => <td className="border-b border-line p-2">{children}</td>,
          img: () => null,
          a: ({ href, children }) => <a href={href} rel="noreferrer" className="text-primary underline">{children}</a>,
          pre: ({ children }) => <pre className="overflow-x-auto rounded bg-surface p-2">{children}</pre>,
        }}
      >
        {text}
      </ReactMarkdown>
    </div>
  );
}
