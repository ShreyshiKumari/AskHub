import { Fragment } from "react";

function renderInlineCode(text) {
  const parts = text.split(/(`[^`]+`)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      return (
        <code key={idx} className="inline-code">
          {part.slice(1, -1)}
        </code>
      );
    }
    return <Fragment key={idx}>{part}</Fragment>;
  });
}

export default function RichText({ content }) {
  if (!content) return null;
  const blocks = content.split(/(```[\s\S]*?```)/g);

  return (
    <div className="rich-text">
      {blocks.map((block, idx) => {
        if (block.startsWith("```") && block.endsWith("```")) {
          const code = block.replace(/^```[^\n]*\n?/, "").replace(/```$/, "");
          return (
            <pre key={idx} className="code-block">
              <code>{code}</code>
            </pre>
          );
        }

        return block
          .split(/\n{2,}/)
          .filter((p) => p.trim().length > 0)
          .map((paragraph, pIdx) => (
            <p key={`${idx}-${pIdx}`} className="rich-paragraph">
              {paragraph.split("\n").map((line, lIdx, arr) => (
                <Fragment key={lIdx}>
                  {renderInlineCode(line)}
                  {lIdx < arr.length - 1 && <br />}
                </Fragment>
              ))}
            </p>
          ));
      })}
    </div>
  );
}
