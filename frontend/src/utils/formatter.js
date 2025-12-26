/**
 * This module provides functions for parsing and formatting chat message content.
 * Its primary role is to deconstruct a raw text message into a structured array
 * of text and code blocks, which can then be rendered by specialized Vue components.
 * This approach replaces a monolithic rendering process using `v-html` and allows
 * for more maintainable and feature-rich content display, such as syntax highlighting
 * and copy-to-clipboard functionality for code blocks.
 */

/**
 * @typedef {Object} TextPart
 * @property {'text'} type - The part type
 * @property {string} content - The text content
 */

/**
 * @typedef {Object} CodePart
 * @property {'code'} type - The part type
 * @property {string} content - The code content
 * @property {string} lang - The programming language
 * @property {boolean} isStreaming - True if the block is incomplete and being streamed
 */

/**
 * @typedef {TextPart | CodePart} MessagePart
 */

/**
 * Parses a string containing markdown and fenced code blocks into an array of objects.
 * This implementation uses a robust iterative approach. It correctly handles code blocks
 * that contain the fence string "```" within them. It validates fences by ensuring:
 * 1. An opening fence must start on a new line.
 * 2. A closing fence must be on a line by itself (allowing for optional whitespace).
 *
 * @param {string} text - The raw string content from the model or user.
 * @param {boolean} [isStreaming=false] - A flag indicating if the message is still being streamed.
 * @returns {MessagePart[]} An array of content parts.
 */
export function parseMessageContent(text, isStreaming = false) {
  if (!text || typeof text !== 'string') {
    return [];
  }

  const parts = [];
  let lastIndex = 0;
  const fence = '```';

  while (lastIndex < text.length) {
    // Find the next VALID opening fence. A valid opening fence must start on a new line.
    let openFenceIndex = -1;
    let searchStartOpen = lastIndex;
    while (true) {
        const potentialOpen = text.indexOf(fence, searchStartOpen);
        if (potentialOpen === -1) break; // No more fences in string

        // Check if it's at the start of the string or preceded by a newline.
        const isAtLineStart = (potentialOpen === 0) || (text[potentialOpen - 1] === '\n');
        if (isAtLineStart) {
            openFenceIndex = potentialOpen;
            break; // Found a valid opening fence.
        }

        // It was an inline fence, so continue searching after it.
        searchStartOpen = potentialOpen + fence.length;
    }


    // Case 1: No more opening fences. The rest of the string is a text part.
    if (openFenceIndex === -1) {
      const remainingText = text.substring(lastIndex);
      if (remainingText) {
        parts.push({ type: 'text', content: remainingText });
      }
      break;
    }

    // Case 2: There is text before the next opening fence.
    const textBefore = text.substring(lastIndex, openFenceIndex);
    if (textBefore) {
        // START MODIFICATION: Removed aggressive newline replacement
        parts.push({ type: 'text', content: textBefore });
        // END MODIFICATION
    }

    // Find a *valid* corresponding closing fence.
    let closeFenceIndex = -1;
    let searchStartClose = openFenceIndex + fence.length;
    while (true) {
      const potentialClose = text.indexOf(fence, searchStartClose);
      if (potentialClose === -1) break;

      const lineStart = text.lastIndexOf('\n', potentialClose - 1) + 1;
      let lineEnd = text.indexOf('\n', potentialClose);
      if (lineEnd === -1) lineEnd = text.length;

      const line = text.substring(lineStart, lineEnd);
      if (line.trim() === fence) {
        closeFenceIndex = potentialClose;
        break;
      } else {
        searchStartClose = potentialClose + fence.length;
      }
    }

    // Case 3: No valid closing fence found. The rest of the string is an unterminated code block.
    if (closeFenceIndex === -1) {
      const codeBlockWithLang = text.substring(openFenceIndex + fence.length);
      const firstNewlineIndex = codeBlockWithLang.indexOf('\n');
      let lang, content;

      if (firstNewlineIndex !== -1) {
        lang = codeBlockWithLang.substring(0, firstNewlineIndex).trim();
        content = codeBlockWithLang.substring(firstNewlineIndex + 1);
      } else {
        lang = codeBlockWithLang.trim();
        content = '';
      }

      parts.push({
        type: 'code',
        lang: normalizeLanguage(lang),
        content: content,
        isStreaming: isStreaming,
      });

      break; // End of parsing
    }

    // Case 4: A complete code block is found.
    const codeBlockContentWithLang = text.substring(openFenceIndex + fence.length, closeFenceIndex);
    const endOfLang = codeBlockContentWithLang.indexOf('\n');
    let lang, content;

    if (endOfLang !== -1) {
      lang = codeBlockContentWithLang.substring(0, endOfLang).trim();
      content = codeBlockContentWithLang.substring(endOfLang + 1).replace(/\n$/, '');
    } else {
      lang = codeBlockContentWithLang.trim();
      content = '';
    }

    parts.push({
      type: 'code',
      lang: normalizeLanguage(lang),
      content: content,
      isStreaming: false,
    });

    const endOfBlock = text.indexOf('\n', closeFenceIndex);
    lastIndex = (endOfBlock === -1) ? text.length : endOfBlock + 1;
  }

  return parts;
}


/**
 * Normalizes language identifiers to handle common aliases and variations.
 *
 * @param {string} lang - The raw language identifier from the code block
 * @returns {string} The normalized language identifier
 */
function normalizeLanguage(lang) {
  if (!lang) return 'plaintext';

  const languageMap = {
    'js': 'javascript',
    'jsx': 'javascript',
    'ts': 'typescript',
    'tsx': 'typescript',
    'py': 'python',
    'rb': 'ruby',
    'sh': 'bash',
    'shell': 'bash',
    'yml': 'yaml',
    'md': 'markdown',
    'htm': 'html',
    'xml': 'markup',
    'c++': 'cpp',
    'c#': 'csharp',
    'objective-c': 'objectivec',
    'obj-c': 'objectivec',
  };

  return languageMap[lang.toLowerCase()] || lang.toLowerCase();
}

/**
 * Validates that a parsed message part has the correct structure.
 *
 * @param {any} part - The part to validate
 * @returns {boolean} True if the part is valid
 */
export function isValidMessagePart(part) {
  if (!part || typeof part !== 'object') {
    return false;
  }

  if (part.type === 'text') {
    return typeof part.content === 'string';
  }

  if (part.type === 'code') {
    return typeof part.content === 'string' && typeof part.lang === 'string';
  }

  return false;
}

/**
 * Merges consecutive text parts to optimize the parsed content.
 *
 * @param {MessagePart[]} parts - Array of message parts to optimize
 * @returns {MessagePart[]} Optimized array with merged consecutive text parts
 */
export function optimizeMessageParts(parts) {
  if (!Array.isArray(parts) || parts.length <= 1) {
    return parts;
  }

  const optimized = [];
  let currentTextContent = '';

  for (const part of parts) {
    if (part.type === 'text') {
      currentTextContent += part.content;
    } else {
      if (currentTextContent) {
        optimized.push({
          type: 'text',
          content: currentTextContent,
        });
        currentTextContent = '';
      }
      optimized.push(part);
    }
  }

  if (currentTextContent) {
    optimized.push({
      type: 'text',
      content: currentTextContent,
    });
  }

  return optimized;
}