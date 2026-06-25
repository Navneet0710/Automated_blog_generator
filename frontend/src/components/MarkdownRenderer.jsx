import React, { useState } from 'react';
import { Clipboard, Check } from 'lucide-react';

const CodeBlock = ({ language, code }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code.trim());
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy text: ', err);
    }
  };

  return (
    <div className="code-block-wrapper">
      <div className="code-header">
        <span>{language.toUpperCase() || 'CODE'}</span>
        <button onClick={handleCopy} className="copy-btn">
          {copied ? (
            <>
              <Check size={12} />
              <span>Copied!</span>
            </>
          ) : (
            <>
              <Clipboard size={12} />
              <span>Copy</span>
            </>
          )}
        </button>
      </div>
      <pre>
        <code>{code.trim()}</code>
      </pre>
    </div>
  );
};

export default function MarkdownRenderer({ content }) {
  if (!content) return null;

  const lines = content.split('\n');
  const elements = [];
  let currentBlock = null;
  let codeBuffer = [];
  let codeLanguage = '';
  let inCodeBlock = false;
  let inList = false;
  let listItems = [];
  let listType = 'ul'; // ul or ol
  
  let inTable = false;
  let tableHeaders = [];
  let tableRows = [];

  const flushList = (key) => {
    if (listItems.length > 0) {
      const ListTag = listType === 'ol' ? 'ol' : 'ul';
      elements.push(
        <ListTag key={`list-${key}`}>
          {listItems.map((item, idx) => (
            <li key={`li-${key}-${idx}`}>{parseInline(item)}</li>
          ))}
        </ListTag>
      );
      listItems = [];
      inList = false;
    }
  };

  const flushTable = (key) => {
    if (inTable) {
      elements.push(
        <div className="table-responsive" key={`table-container-${key}`}>
          <table>
            <thead>
              <tr>
                {tableHeaders.map((h, idx) => (
                  <th key={`th-${key}-${idx}`}>{parseInline(h)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {tableRows.map((row, rIdx) => (
                <tr key={`tr-${key}-${rIdx}`}>
                  {row.map((cell, cIdx) => (
                    <td key={`td-${key}-${rIdx}-${cIdx}`}>{parseInline(cell)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
      tableHeaders = [];
      tableRows = [];
      inTable = false;
    }
  };

  // Helper to parse inline markdown (bold, code, links)
  const parseInline = (text) => {
    if (!text) return '';
    
    // Quick regex inline formatting
    let parts = [text];
    
    // Bold: **text**
    const boldRegex = /\*\*(.*?)\*\*/g;
    // Inline Code: `code`
    const inlineCodeRegex = /`(.*?)`/g;
    // Math: $math$
    const mathRegex = /\$(.*?)\$/g;
    
    // For simplicity, we convert markdown bold, code, and links in sequence
    // A simplified HTML parser for this:
    let htmlText = text
      .replace(boldRegex, '<strong>$1</strong>')
      .replace(inlineCodeRegex, '<code>$1</code>')
      .replace(mathRegex, '<em class="math-expression">$1</em>');
      
    return <span dangerouslySetInnerHTML={{ __html: htmlText }} />;
  };

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];

    // 1. Code Blocks
    if (line.trim().startsWith('```')) {
      if (inCodeBlock) {
        // End of code block
        elements.push(
          <CodeBlock 
            key={`code-${i}`} 
            language={codeLanguage} 
            code={codeBuffer.join('\n')} 
          />
        );
        codeBuffer = [];
        inCodeBlock = false;
      } else {
        // Start of code block
        flushList(i);
        flushTable(i);
        inCodeBlock = true;
        codeLanguage = line.trim().replace('```', '') || 'code';
      }
      continue;
    }

    if (inCodeBlock) {
      codeBuffer.push(line);
      continue;
    }

    // 2. Tables
    if (line.trim().startsWith('|')) {
      flushList(i);
      const cells = line.split('|').map(c => c.trim()).filter((_, idx, arr) => idx > 0 && idx < arr.length - 1);
      
      // Check if it is a separator line like |---|---|
      const isSeparator = cells.every(c => c.startsWith('-') || c.startsWith(':'));
      
      if (isSeparator) {
        // Just a separator, ignore
        continue;
      }
      
      if (!inTable) {
        inTable = true;
        tableHeaders = cells;
      } else {
        tableRows.push(cells);
      }
      continue;
    } else {
      flushTable(i);
    }

    // 3. Lists
    const listMatch = line.match(/^(\s*)([-*+]|\d+\.)\s+(.*)/);
    if (listMatch) {
      const type = line.trim().match(/^\d+/) ? 'ol' : 'ul';
      const content = listMatch[3];
      
      if (inList && listType !== type) {
        flushList(i);
      }
      
      inList = true;
      listType = type;
      listItems.push(content);
      continue;
    } else {
      flushList(i);
    }

    // 4. Headers
    if (line.startsWith('## ')) {
      elements.push(<h2 key={`h2-${i}`}>{parseInline(line.substring(3))}</h2>);
    } else if (line.startsWith('### ')) {
      elements.push(<h3 key={`h3-${i}`}>{parseInline(line.substring(4))}</h3>);
    } else if (line.startsWith('# ')) {
      elements.push(<h1 key={`h1-${i}`}>{parseInline(line.substring(2))}</h1>);
    } 
    // 5. Blockquotes
    else if (line.startsWith('> ')) {
      elements.push(<blockquote key={`quote-${i}`}>{parseInline(line.substring(2))}</blockquote>);
    } 
    // 6. Empty Line
    else if (line.trim() === '') {
      // Ignore
    } 
    // 7. Standard Paragraph
    else {
      elements.push(<p key={`p-${i}`}>{parseInline(line)}</p>);
    }
  }

  // Final flushes
  flushList(lines.length);
  flushTable(lines.length);

  return <div className="markdown-body">{elements}</div>;
}
