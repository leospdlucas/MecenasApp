import React from 'react';

// Renderizador de markdown mínimo e seguro: constrói elementos React (nunca
// injeta HTML), cobrindo o subconjunto usado nas descrições de campanha —
// títulos (##, ###), listas (-), citações (>), negrito (**), itálico (*).
// Evita a dependência react-markdown (ESM puro, incompatível com o CRA 5).

/** Aplica **negrito** e *itálico* numa linha, devolvendo nós React. */
function renderInline(text, keyPrefix) {
  const tokens = text.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g).filter(Boolean);
  return tokens.map((tok, i) => {
    const key = `${keyPrefix}-${i}`;
    if (tok.startsWith('**') && tok.endsWith('**')) {
      return <strong key={key} className="font-semibold text-gray-800 dark:text-gray-100">{tok.slice(2, -2)}</strong>;
    }
    if (tok.startsWith('*') && tok.endsWith('*')) {
      return <em key={key}>{tok.slice(1, -1)}</em>;
    }
    return <React.Fragment key={key}>{tok}</React.Fragment>;
  });
}

export default function Markdown({ children, className = '' }) {
  const source = String(children || '');
  const lines = source.split('\n');
  const blocks = [];
  let list = null; // acumula itens de lista consecutivos
  let para = null; // acumula linhas de um parágrafo

  const flushList = () => {
    if (list) { blocks.push({ type: 'ul', items: list }); list = null; }
  };
  const flushPara = () => {
    if (para) { blocks.push({ type: 'p', text: para.join(' ') }); para = null; }
  };

  lines.forEach((raw) => {
    const line = raw.trim();
    if (!line) { flushList(); flushPara(); return; }
    if (line.startsWith('### ')) { flushList(); flushPara(); blocks.push({ type: 'h3', text: line.slice(4) }); return; }
    if (line.startsWith('## ')) { flushList(); flushPara(); blocks.push({ type: 'h2', text: line.slice(3) }); return; }
    if (line.startsWith('> ')) { flushList(); flushPara(); blocks.push({ type: 'quote', text: line.slice(2) }); return; }
    if (line.startsWith('- ')) { flushPara(); (list = list || []).push(line.slice(2)); return; }
    flushList(); (para = para || []).push(line);
  });
  flushList(); flushPara();

  return (
    <div className={className}>
      {blocks.map((b, i) => {
        switch (b.type) {
          case 'h2':
            return <h2 key={i} className="text-xl font-semibold mt-4 mb-2 text-gray-900 dark:text-gray-100">{renderInline(b.text, `h2${i}`)}</h2>;
          case 'h3':
            return <h3 key={i} className="text-lg font-semibold mt-3 mb-2 text-gray-800 dark:text-gray-100">{renderInline(b.text, `h3${i}`)}</h3>;
          case 'quote':
            return <blockquote key={i} className="border-l-4 border-verde-400 dark:border-verde-600 pl-4 italic text-gray-600 dark:text-gray-300 my-3">{renderInline(b.text, `q${i}`)}</blockquote>;
          case 'ul':
            return (
              <ul key={i} className="list-disc list-inside space-y-1 text-gray-600 dark:text-gray-300 mb-3">
                {b.items.map((it, j) => <li key={j}>{renderInline(it, `li${i}-${j}`)}</li>)}
              </ul>
            );
          default:
            return <p key={i} className="text-gray-600 dark:text-gray-300 leading-relaxed mb-3">{renderInline(b.text, `p${i}`)}</p>;
        }
      })}
    </div>
  );
}
