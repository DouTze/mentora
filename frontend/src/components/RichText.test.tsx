import { afterEach, describe, expect, test } from "bun:test";
import { cleanup, render } from "@testing-library/react";
import { RichText, mathProblems } from "./RichText";

afterEach(cleanup);

describe("RichText", () => {
  test("renders inline and display KaTeX", () => {
    const { container } = render(<RichText text={"能量 $E = mc^2$ 守恆。\n\n$$\n\\int_0^1 x\\,dx = \\tfrac12\n$$"} />);
    const katex = container.querySelectorAll(".katex");
    expect(katex.length).toBe(2);
    expect(container.querySelector(".math-display")).toBeTruthy();
    expect(container.textContent).toContain("能量");
  });

  test("renders the markdown subset without letting HTML through", () => {
    const { container } = render(<RichText text={"**粗體** 與 `code` <b>x</b>\n\n- 一\n- 二\n\n1. 甲\n2. 乙\n\n| a | b |\n|---|---|\n| 1 | 2 |"} />);
    expect(container.querySelector("strong")?.textContent).toBe("粗體");
    expect(container.querySelector("code")?.textContent).toBe("code");
    expect(container.querySelector("b")).toBeNull(); // raw HTML stays text
    expect(container.textContent).toContain("<b>x</b>");
    expect(container.querySelectorAll("ul li").length).toBe(2);
    expect(container.querySelectorAll("ol li").length).toBe(2);
    expect(container.querySelectorAll("td").length).toBe(2);
  });

  test("reads standard Markdown and LaTeX the way models write it", () => {
    // math inside bold, a display and sub-items indented under a list item, \( \) delimiters, a fenced Markdown table
    const text = "**不要混淆 $v_*$ 和 $q_*$：** 好\n\n- **貝爾曼**：\n  $$\nv_*(h) = r_s\n$$\n  其中：\n  - $r_s$ 是報酬；\n  - $\\alpha$ 是機率。\n\n"
      + "集合\\( \\mathcal{S} \\)，花 $10 和 $20。\n\n```markdown\n| a | b |\n|---|---|\n| $x$ | 2 |\n```";
    const { container } = render(<RichText text={text} />);
    expect(container.querySelector("strong")?.querySelectorAll(".katex").length).toBe(2);
    expect(container.querySelectorAll("li li").length).toBe(2);
    expect(container.querySelector("li .math-display")).toBeTruthy();
    expect(container.querySelectorAll("td .katex").length).toBe(1);
    expect(container.textContent).toContain("花 $10 和 $20。");
    expect(mathProblems(text)).toEqual([]);
  });

  test("bolds what Chinese text marks, also when the bold ends in full-width punctuation", () => {
    // CommonMark alone bolded "與" here: a "**" after "）" closes only before a space or punctuation
    const { container } = render(<RichText text={"界定**代理（agent）**與**環境（environment）**的，**粗*斜*體**，`a**b**c`"} />);
    expect([...container.querySelectorAll("strong")].map((e) => e.textContent)).toEqual(["代理（agent）", "環境（environment）", "粗斜體"]);
    expect(container.querySelector("code")?.textContent).toBe("a**b**c");
  });

  test("leaves a lone dollar sign alone", () => {
    const { container } = render(<RichText text="價格是 $5 而已" />);
    expect(container.querySelector(".katex")).toBeNull();
    expect(container.textContent).toBe("價格是 $5 而已");
  });
});

describe("mathProblems", () => {
  test("finds what renders in red or as raw dollars, the way the page renders", () => {
    const found = mathProblems(
      "集合 $\\text{\\textit{\\mathscr{S}}}$ 與 $\\gamma$\n\n- 狀態 $ s $ 時\n\n$$x^{2$$\n\n| a | b |\n|---|---|\n| $\\text{\\mathscr{A}}$ | 1 |\n\n花 $10 元",
    );
    expect(found.map((p) => (p.error === "stray" ? `stray: ${p.src}` : p.src))).toEqual([
      "\\text{\\textit{\\mathscr{S}}}", "stray: 狀態 $ s $ 時", "x^{2", "\\text{\\mathscr{A}}",
    ]);
    expect(mathProblems("公式：G_t = R_{t+1} + γG_{t+1}。")).toEqual([{ src: "公式：G_t = R_{t+1} + γG_{t+1}。", error: "bare: G_t" }]);
    expect(mathProblems("檔名 my_file、https://a.b/c_d、`x_1`、$x_1$")).toEqual([]);
    expect(mathProblems("類型：** episodic tasks **（回合制任務）和** continuing tasks **。").map((p) => p.error)).toEqual(["markup: **", "markup: **"]);
    expect(mathProblems("政策 $\\backslashpi$")).toEqual([{ src: "\\backslashpi", error: "undefined command \\backslashpi" }]);
    expect(mathProblems("$\\textgamma$ 與 $$\\frac{1}{2}$$ 和 $s$，**粗體 $v_k$ 與 $v_{k+1}$** 和 *斜體 $x$*")).toEqual([]);
  });
});
