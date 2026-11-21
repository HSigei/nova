import React, { memo, useMemo } from "react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";

interface Props {
  children: string;
}

function InlineCode({ children, ...props }: React.HTMLAttributes<HTMLElement>) {
  return (
    <code
      className="rounded bg-white/5 px-1.5 py-0.5 font-mono text-xs text-accent"
      {...props}
    >
      {children}
    </code>
  );
}

function Pre({ children, ...props }: React.HTMLAttributes<HTMLPreElement>) {
  return (
    <pre
      className="rounded-lg border border-border bg-surface p-3 overflow-x-auto text-sm"
      {...props}
    >
      {children}
    </pre>
  );
}

const REMARK_PLUGINS = [remarkGfm];

export const MarkdownRenderer = memo(function MarkdownRenderer({ children }: Props) {
  const components = useMemo(
    () => ({
      code: InlineCode,
      pre: Pre,
      p: ({ children, ...props }: React.HTMLAttributes<HTMLParagraphElement>) => (
        <p className="my-2 leading-relaxed" {...props}>
          {children}
        </p>
      ),
      h1: ({ children, ...props }: React.HTMLAttributes<HTMLHeadingElement>) => (
        <h1 className="mt-4 mb-2 text-base font-semibold" {...props}>
          {children}
        </h1>
      ),
      h2: ({ children, ...props }: React.HTMLAttributes<HTMLHeadingElement>) => (
        <h2 className="mt-3 mb-1.5 text-sm font-semibold" {...props}>
          {children}
        </h2>
      ),
      h3: ({ children, ...props }: React.HTMLAttributes<HTMLHeadingElement>) => (
        <h3 className="mt-3 mb-1.5 text-sm font-semibold" {...props}>
          {children}
        </h3>
      ),
      ul: ({ children, ...props }: React.HTMLAttributes<HTMLUListElement>) => (
        <ul className="ml-4 my-2 list-disc space-y-1" {...props}>
          {children}
        </ul>
      ),
      ol: ({ children, ...props }: React.HTMLAttributes<HTMLOListElement>) => (
        <ol className="ml-4 my-2 list-decimal space-y-1" {...props}>
          {children}
        </ol>
      ),
      li: ({ children, ...props }: React.HTMLAttributes<HTMLLIElement>) => (
        <li className="leading-relaxed" {...props}>
          {children}
        </li>
      ),
      blockquote: ({ children, ...props }: React.HTMLAttributes<HTMLQuoteElement>) => (
        <blockquote className="border-l-2 border-accent/50 pl-3 my-2 italic text-muted" {...props}>
          {children}
        </blockquote>
      ),
      a: ({ children, href, ...props }: React.AnchorHTMLAttributes<HTMLAnchorElement>) => (
        <a
          href={href}
          target="_blank"
          rel="noopener noreferrer"
          className="text-accent underline-offset-2 hover:underline"
          {...props}
        >
          {children}
        </a>
      ),
      strong: ({ children, ...props }: React.HTMLAttributes<HTMLElement>) => (
        <strong className="font-semibold" {...props}>
          {children}
        </strong>
      ),
      em: ({ children, ...props }: React.HTMLAttributes<HTMLElement>) => (
        <em className="italic" {...props}>
          {children}
        </em>
      ),
      hr: ({ ...props }: React.HTMLAttributes<HTMLHRElement>) => (
        <hr className="my-4 border-border" {...props} />
      ),
      table: ({ children, ...props }: React.HTMLAttributes<HTMLTableElement>) => (
        <div className="overflow-x-auto my-3">
          <table className="w-full border-collapse text-sm" {...props}>
            {children}
          </table>
        </div>
      ),
      th: ({ children, ...props }: React.HTMLAttributes<HTMLTableCellElement>) => (
        <th className="border border-border px-2 py-1 font-semibold text-left bg-white/5" {...props}>
          {children}
        </th>
      ),
      td: ({ children, ...props }: React.HTMLAttributes<HTMLTableCellElement>) => (
        <td className="border border-border px-2 py-1" {...props}>
          {children}
        </td>
      ),
    }),
    []
  );

  return (
    <div className="prose">
      <Markdown components={components} remarkPlugins={REMARK_PLUGINS}>
        {children}
      </Markdown>
    </div>
  );
});
