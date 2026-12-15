// Renders the model's text: Markdown (CommonMark + tables, read by `marked`) with KaTeX math — $…$ and \(…\) inline,
// $$…$$ and \[…\] display, also inside lists, bold text and tables. Everything is built as React elements from the
// parsed tokens (raw HTML in the text is shown as text) — only KaTeX's own output goes in as HTML — so model text can
// never inject markup.
import katex from "katex";
import { Lexer, Marked, type Token, type Tokens, type TokenizerAndRendererExtension } from "marked";
import { Fragment, type ReactNode } from "react";

interface Props {
  text: string | null | undefined;
  /** render inline only (no paragraph wrappers), e.g. inside a <strong> or a button label */
  inline?: boolean;
  className?: string;
}

export function RichText({ text, inline = false, className }: Props) {
  if (!text) return null;
  if (inline) return <>{renderInline(text)}</>;
  return <div className={className}>{renderBlocks(text)}</div>;
}

// textgreek's \textgamma …: models write them for Greek letters (also inside \text{…}), KaTeX does not know them and
// showed them in red. The letter itself reads in text and in math alike.
const GREEK: [string, string, string][] = [["alpha", "α", "Α"], ["beta", "β", "Β"], ["gamma", "γ", "Γ"], ["delta", "δ", "Δ"],
  ["epsilon", "ε", "Ε"], ["zeta", "ζ", "Ζ"], ["eta", "η", "Η"], ["theta", "θ", "Θ"], ["iota", "ι", "Ι"], ["kappa", "κ", "Κ"],
  ["lambda", "λ", "Λ"], ["mu", "μ", "Μ"], ["nu", "ν", "Ν"], ["xi", "ξ", "Ξ"], ["omicron", "ο", "Ο"], ["pi", "π", "Π"],
  ["rho", "ρ", "Ρ"], ["sigma", "σ", "Σ"], ["tau", "τ", "Τ"], ["upsilon", "υ", "Υ"], ["phi", "φ", "Φ"], ["chi", "χ", "Χ"],
  ["psi", "ψ", "Ψ"], ["omega", "ω", "Ω"]];
const MACROS: Record<string, string> = Object.fromEntries(
  GREEK.flatMap(([g, lo, up]) => [[`\\text${g}`, lo], [`\\text${g[0].toUpperCase()}${g.slice(1)}`, up]]),
);
const KATEX = { throwOnError: false, strict: "ignore", output: "htmlAndMathml", macros: MACROS } as const;

// -- parsing ------------------------------------------------------------------------------------------------------
interface MathToken { type: "blockMath" | "inlineMath"; raw: string; text: string; display: boolean }

// a display on its own lines (up to three spaces in, as Markdown allows a paragraph; deeper inside a list item)
const BLOCK_MATH_RE = /^ {0,3}(?:\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\]) *(?:\n+|$)/;
// inline, as Pandoc reads it: no space just inside the dollars and no digit right after the closing one ("$10 and $2"
// are amounts); a formula may run over a line break of its paragraph
const INLINE_DOLLAR_RE = /^\$(?!\s)((?:\\.|[^$\\])+?)(?<!\s)\$(?!\d)/;

const mathExtensions: TokenizerAndRendererExtension[] = [
  {
    name: "blockMath",
    level: "block",
    start: (src: string) => src.match(/\$\$|\\\[/)?.index,
    tokenizer(src: string) {
      const m = BLOCK_MATH_RE.exec(src);
      if (m) return { type: "blockMath", raw: m[0], text: (m[1] ?? m[2]).trim(), display: true };
    },
    renderer: () => "",
  },
  {
    name: "inlineMath",
    level: "inline",
    start: (src: string) => src.match(/\$|\\[([]/)?.index,
    tokenizer(src: string) {
      let m = /^\$\$([\s\S]+?)\$\$/.exec(src) ?? /^\\\[([\s\S]+?)\\\]/.exec(src);
      if (m) return { type: "inlineMath", raw: m[0], text: m[1].trim(), display: true };
      m = /^\\\(([\s\S]+?)\\\)/.exec(src) ?? INLINE_DOLLAR_RE.exec(src);
      if (m) return { type: "inlineMath", raw: m[0], text: m[1].trim(), display: false };
    },
    renderer: () => "",
  },
];

const md = new Marked({ gfm: true });
// **bold** as Chinese writes it: CommonMark lets a closing "**" right after punctuation close only before a space or
// punctuation — a rule made for languages that space their words — so "**代理（agent）**與**環境**" paired the wrong
// markers and bolded "與". Here a "**" pair holds any text without a space just inside its markers (as Markdown
// itself asks), whatever stands outside them; "** x **" stays plain text, as in Markdown.
const STRONG_RE = /^\*\*(?![\s*])((?:\\.|[^*\\]|\*(?!\*))+?)(?<!\s)\*\*/;
const strongExtension: TokenizerAndRendererExtension = {
  name: "cjkStrong",
  level: "inline",
  start: (src: string) => src.indexOf("**") === -1 ? undefined : src.indexOf("**"),
  tokenizer(src: string) {
    const m = STRONG_RE.exec(src);
    if (m) return { type: "strong", raw: m[0], text: m[1], tokens: this.lexer.inlineTokens(m[1]) };
  },
  renderer: () => "",
};

md.use({ extensions: [...mathExtensions, strongExtension] });

function blockTokens(text: string): Token[] {
  return md.lexer(text.replace(/\r\n/g, "\n"));
}

function inlineTokens(text: string): Token[] {
  return Lexer.lexInline(text.replace(/\r\n/g, "\n"), md.defaults);
}

// a fenced block labelled Markdown holds Markdown for the reader (a model wraps a table in ```markdown), not code
const MARKDOWN_FENCE = /^(markdown|md)$/i;

// -- rendering ----------------------------------------------------------------------------------------------------
function math(src: string, display: boolean, inParagraph: boolean): ReactNode {
  let html: string;
  try {
    html = katex.renderToString(src, { ...KATEX, macros: { ...MACROS }, displayMode: display });
  } catch {
    return <code>{src}</code>;
  }
  if (!display) return <span dangerouslySetInnerHTML={{ __html: html }} />;
  // a display written inside a line of text ("… given by $$…$$ where …"): its own line, without leaving the paragraph
  return inParagraph ? <span className="math-display math-in-line" dangerouslySetInnerHTML={{ __html: html }} />
    : <div className="math-display" dangerouslySetInnerHTML={{ __html: html }} />;
}

function safeHref(href: string): string | undefined {
  return /^(https?:|mailto:)/i.test(href) ? href : undefined;
}

function renderInlineTokens(tokens: Token[] | undefined): ReactNode[] {
  return (tokens ?? []).map((t, k) => {
    switch (t.type) {
      case "inlineMath": {
        const m = t as unknown as MathToken;
        return <Fragment key={k}>{math(m.text, m.display, true)}</Fragment>;
      }
      case "strong":
        return <strong key={k}>{renderInlineTokens((t as Tokens.Strong).tokens)}</strong>;
      case "em":
        return <em key={k}>{renderInlineTokens((t as Tokens.Em).tokens)}</em>;
      case "del":
        return <del key={k}>{renderInlineTokens((t as Tokens.Del).tokens)}</del>;
      case "codespan":
        return <code key={k}>{decode((t as Tokens.Codespan).text)}</code>;
      case "br":
        return <br key={k} />;
      case "link": {
        const l = t as Tokens.Link;
        const href = safeHref(l.href);
        return href ? <a key={k} href={href} target="_blank" rel="noreferrer noopener">{renderInlineTokens(l.tokens)}</a>
          : <Fragment key={k}>{renderInlineTokens(l.tokens)}</Fragment>;
      }
      case "image":
        return <Fragment key={k}>{(t as Tokens.Image).text}</Fragment>;
      case "text": {
        const x = t as Tokens.Text;
        return x.tokens ? <Fragment key={k}>{renderInlineTokens(x.tokens)}</Fragment> : <Fragment key={k}>{decode(x.text)}</Fragment>;
      }
      default:   // escape, html (shown as text) and anything new
        return <Fragment key={k}>{decode((t as { text?: string; raw: string }).text ?? t.raw)}</Fragment>;
    }
  });
}

export function renderInline(text: string): ReactNode[] {
  return renderInlineTokens(inlineTokens(text));
}

function renderBlockTokens(tokens: Token[]): ReactNode[] {
  return tokens.map((t, k) => {
    switch (t.type) {
      case "space":
      case "hr":
        return t.type === "hr" ? <hr key={k} /> : null;
      case "blockMath":
        return <Fragment key={k}>{math((t as unknown as MathToken).text, true, false)}</Fragment>;
      case "paragraph":
        return <p key={k}>{renderInlineTokens((t as Tokens.Paragraph).tokens)}</p>;
      case "heading": {
        const h = t as Tokens.Heading;
        const Tag = (`h${Math.min(6, h.depth + 2)}` as unknown) as "h3";
        return <Tag key={k}>{renderInlineTokens(h.tokens)}</Tag>;
      }
      case "list": {
        const l = t as Tokens.List;
        const items = l.items.map((it, j) => <li key={j}>{renderItem(it)}</li>);
        return l.ordered ? <ol key={k} start={typeof l.start === "number" && l.start !== 1 ? l.start : undefined}>{items}</ol>
          : <ul key={k}>{items}</ul>;
      }
      case "blockquote":
        return <blockquote key={k}>{renderBlockTokens((t as Tokens.Blockquote).tokens)}</blockquote>;
      case "code": {
        const c = t as Tokens.Code;
        if (MARKDOWN_FENCE.test(c.lang ?? "")) return <Fragment key={k}>{renderBlockTokens(blockTokens(c.text))}</Fragment>;
        return <pre key={k}><code>{c.text}</code></pre>;
      }
      case "table": {
        const tb = t as Tokens.Table;
        return (
          <div className="table-wrap" key={k}>
            <table>
              <thead>
                <tr>{tb.header.map((c, j) => <th key={j}>{renderInlineTokens(c.tokens)}</th>)}</tr>
              </thead>
              <tbody>
                {tb.rows.map((r, ri) => (
                  <tr key={ri}>{r.map((c, j) => <td key={j}>{renderInlineTokens(c.tokens)}</td>)}</tr>
                ))}
              </tbody>
            </table>
          </div>
        );
      }
      case "text": {   // loose text at block level (inside a tight list item)
        const x = t as Tokens.Text;
        return <Fragment key={k}>{x.tokens ? renderInlineTokens(x.tokens) : decode(x.text)}</Fragment>;
      }
      default:   // html and anything new: shown as text
        return <p key={k}>{t.raw}</p>;
    }
  });
}

function renderItem(it: Tokens.ListItem): ReactNode[] {
  return renderBlockTokens(it.tokens);
}

function renderBlocks(text: string): ReactNode[] {
  return renderBlockTokens(blockTokens(text));
}

function decode(s: string): string {
  return s.replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
}

// -- what does not render -------------------------------------------------------------------------------------------
// a LaTeX command, or a sub- / superscript written with _ or ^ on a one-character symbol (G_t, γ^k, R_{t+1}, (1-γ)^2) —
// not inside a Latin or Greek word or a path (my_file, a/c_d); Chinese runs into a symbol (則G_T, 的γ^k)
const BARE_MATH_RE = /\\[A-Za-z]+|(?:(?<![A-Za-z\d\p{Script=Greek}/.:\-_])[A-Za-z\d\p{Script=Greek}]|[)\]}])[_^]\{?[A-Za-z\d\p{Script=Greek}+\-*]+\}?/u;

export interface MathProblem {
  /** the formula as written (or the text around a "$" left as plain text) */
  src: string;
  /** KaTeX's message, or "stray" for a "$" no formula took */
  error: string;
}

/** The formulas of `text` that render in red (KaTeX cannot set them as written) and the "$" left over as plain text
 * ("$ s $", a "$" with no partner), found the way RichText renders: the same tokens, the same KaTeX options. The
 * handout check (backend gates.py, through scripts/katex-check.ts) asks to correct them. */
export function mathProblems(text: string): MathProblem[] {
  const out: MathProblem[] = [];
  const check = (src: string, display: boolean) => {
    let html: string;
    try {
      html = katex.renderToString(src, { ...KATEX, macros: { ...MACROS }, displayMode: display });
    } catch (e) {
      out.push({ src, error: String((e as Error).message ?? e) });
      return;
    }
    if (html.includes("katex-error") || html.includes("#cc0000")) {
      const title = /title="([^"]*)"/.exec(html)?.[1] ?? "";
      const msg = decode(title.replace(/&#x27;/g, "'"));
      // an undefined command is drawn in red with no message: name it
      const unknown = /mathcolor="#cc0000"><mtext>(\\[A-Za-z]+)/.exec(html)?.[1];
      out.push({ src, error: msg || (unknown ? `undefined command ${unknown}` : "a command KaTeX sets in red (a math command inside \\text{…})") });
    }
  };
  const stray = (s: string) => {
    if (/\$(?![\d\s]*\d)/.test(s)) out.push({ src: decode(s).trim(), error: "stray" });   // "$10" is an amount
    // LaTeX markup in plain text ("G_t = R_{t+1} + γG_{t+1}", "γ^k", "\gamma"): a formula not set as one, shown as typed
    const bare = BARE_MATH_RE.exec(s);
    if (bare) out.push({ src: decode(s).trim(), error: `bare: ${bare[0]}` });
    // "** episodic tasks **（…）和** continuing tasks **": bold markers that did not pair are shown as typed, and the
    // ones that did pair bolded the wrong words
    const marker = /\*\*|__/.exec(s);
    if (marker) out.push({ src: decode(s).trim(), error: `markup: ${marker[0]}` });
  };
  const walk = (tokens: Token[] | undefined) => {
    for (const t of tokens ?? []) {
      if (t.type === "blockMath" || t.type === "inlineMath") {
        const m = t as unknown as MathToken;
        check(m.text, m.display);
      } else if (t.type === "code") {
        const c = t as Tokens.Code;
        if (MARKDOWN_FENCE.test(c.lang ?? "")) walk(blockTokens(c.text));
      } else if (t.type === "codespan" || t.type === "link") {
        continue;
      } else if (t.type === "table") {
        const tb = t as Tokens.Table;
        for (const c of [...tb.header, ...tb.rows.flat()]) walk(c.tokens);
      } else if (t.type === "list") {
        for (const it of (t as Tokens.List).items) walk(it.tokens);
      } else if ("tokens" in t && t.tokens) {
        walk(t.tokens as Token[]);
      } else if (t.type === "text" || t.type === "html") {   // an escaped "\$" is a dollar sign on purpose
        stray((t as { text?: string; raw: string }).text ?? t.raw);
      }
    }
  };
  walk(blockTokens(text));
  const seen = new Set<string>();
  return out.filter((p) => {
    const key = `${p.error}\u0000${p.src}`;
    return seen.has(key) ? false : (seen.add(key), true);
  });
}
