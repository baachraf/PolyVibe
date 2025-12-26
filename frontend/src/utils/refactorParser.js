// frontend/src/utils/refactorParser.js

/**
 * Parses a structured refactoring plan from raw text into a JavaScript object.
 * The expected format is:
 * File: path/to/file.ext
 * @@ACTION
 * ```language
 * code content
 * ```
 * @@ACTION
 * ...
 */
export function parseRefactorPlan(rawText) {
  if (!rawText || !rawText.startsWith('File:') || !rawText.includes('@@')) {
    return null;
  }

  const plan = [];
  const fileBlocks = rawText.trim().split(/\n(?=File:)/g);

  for (const fileBlock of fileBlocks) {
    const lines = fileBlock.split('\n');
    const filePath = lines[0].replace('File:', '').trim();
    if (!filePath) continue;

    const fileData = {
      filePath: filePath,
      actions: [],
    };

    const blockContent = lines.slice(1).join('\n');
    const actionBlocks = blockContent.split(/\n?(?=@@)/g).filter(b => b.trim());

    for (const actionBlock of actionBlocks) {
      const actionMatch = actionBlock.match(/@@(UPDATE|ADD|DELETE)\s*([\s\S]*)/);
      if (!actionMatch) continue;

      const type = actionMatch[1].trim();
      const codeBlockContent = actionMatch[2].trim();

      const codeMatch = codeBlockContent.match(/```(?:[a-z]+)?\n([\s\S]*?)\n```/);
      const code = codeMatch ? codeMatch[1] : codeBlockContent;

      fileData.actions.push({ type, code });
    }

    if (fileData.actions.length > 0) {
      plan.push(fileData);
    }
  }

  return plan.length > 0 ? plan : null;
}

/**
 * Extracts a representative name (e.g., function or class name) from a code block.
 * This is used for display purposes in the UI.
 */
export function extractEntityName(code) {
    if (!code) return 'code block';
    // Python def/class
    let match = code.match(/^(?:async\s+)?def\s+([a-zA-Z0-9_]+)/m) || code.match(/^class\s+([a-zA-Z0-9_]+)/m);
    if (match) return `\`${match[1]}\``;

    // JS function/class
    match = code.match(/^(?:async\s+)?function\s+([a-zA-Z0-9_]+)/m) || code.match(/^class\s+([a-zA-Z0-9_]+)/m);
    if (match) return `\`${match[1]}\``;

    // JS arrow function assigned to a const/let/var
    match = code.match(/^(?:export\s+)?(?:const|let|var)\s+([a-zA-Z0-9_]+)\s*=\s*(?:async)?\s*\(?/m);
    if (match) return `\`${match[1]}\``;

    return 'code block';
}