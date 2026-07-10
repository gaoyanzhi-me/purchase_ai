<template>
  <div class="markdown-renderer" v-html="renderedHtml"></div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{
  content: string
  enableHighlight?: boolean
}>(), {
  enableHighlight: true,
})

/**
 * Simple Markdown to HTML renderer
 * Supports: headings, bold, italic, code blocks, inline code, lists, tables, links, paragraphs
 */
const renderedHtml = computed(() => {
  if (!props.content) return ''
  return renderMarkdown(props.content)
})

function renderMarkdown(text: string): string {
  let html = escapeHtml(text)

  // Code blocks (must be first to avoid conflicts)
  html = html.replace(/```(\w*)\n([\s\S]*?)```/g, (_match, lang, code) => {
    const langClass = lang ? ` class="language-${lang}"` : ''
    return `<pre><code${langClass}>${code.trim()}</code></pre>`
  })

  // Inline code
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>')

  // Tables - find table blocks first
  html = html.replace(/(\|[^\n]+\|\n\|[-| :]+\|\n(?:\|[^\n]+\|\n?)+)/gm, (tableBlock) => {
    const rows = tableBlock.trim().split('\n')
    if (rows.length < 2) return tableBlock

    let tableHtml = '<table>'
    // Header
    tableHtml += '<thead><tr>'
    rows[0].split('|').filter(c => c.trim()).forEach(cell => {
      tableHtml += `<th>${cell.trim()}</th>`
    })
    tableHtml += '</tr></thead>'

    // Body (skip separator row)
    tableHtml += '<tbody>'
    for (let i = 2; i < rows.length; i++) {
      tableHtml += '<tr>'
      rows[i].split('|').filter(c => c.trim()).forEach(cell => {
        tableHtml += `<td>${cell.trim()}</td>`
      })
      tableHtml += '</tr>'
    }
    tableHtml += '</tbody></table>'
    return tableHtml
  })

  // Headings
  html = html.replace(/^###### (.+)$/gm, '<h6>$1</h6>')
  html = html.replace(/^##### (.+)$/gm, '<h5>$1</h5>')
  html = html.replace(/^#### (.+)$/gm, '<h4>$1</h4>')
  html = html.replace(/^### (.+)$/gm, '<h3>$1</h3>')
  html = html.replace(/^## (.+)$/gm, '<h2>$1</h2>')
  html = html.replace(/^# (.+)$/gm, '<h1>$1</h1>')

  // Bold
  html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')

  // Italic
  html = html.replace(/\*(.+?)\*/g, '<em>$1</em>')

  // Unordered lists
  html = html.replace(/(^[*-] .+(?:\n[*-] .+)*)/gm, (listBlock) => {
    const items = listBlock.split('\n').filter(line => line.trim())
    return '<ul>' + items.map(item => {
      const content = item.replace(/^[*-] /, '').trim()
      return `<li>${content}</li>`
    }).join('') + '</ul>'
  })

  // Ordered lists
  html = html.replace(/(^\d+\. .+(?:\n\d+\. .+)*)/gm, (listBlock) => {
    const items = listBlock.split('\n').filter(line => line.trim())
    return '<ol>' + items.map(item => {
      const content = item.replace(/^\d+\. /, '').trim()
      return `<li>${content}</li>`
    }).join('') + '</ol>'
  })

  // Horizontal rules
  html = html.replace(/^---$/gm, '<hr>')

  // Blockquotes
  html = html.replace(/^&gt; (.+)$/gm, '<blockquote><p>$1</p></blockquote>')

  // Links
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank">$1</a>')

  // Paragraphs - wrap remaining text blocks
  const lines = html.split('\n')
  const result: string[] = []
  let inParagraph = false

  for (const line of lines) {
    const trimmed = line.trim()
    if (!trimmed) {
      if (inParagraph) {
        result.push('</p>')
        inParagraph = false
      }
      continue
    }
    if (trimmed.match(/^<(h[1-6]|ul|ol|li|pre|table|thead|tbody|tr|th|td|hr|blockquote)/)) {
      if (inParagraph) {
        result.push('</p>')
        inParagraph = false
      }
      result.push(line)
      continue
    }
    if (!inParagraph) {
      result.push('<p>')
      inParagraph = true
    }
    result.push(line)
  }
  if (inParagraph) {
    result.push('</p>')
  }

  return result.join('\n')
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
}
</script>

<style scoped lang="scss">
.markdown-renderer {
  line-height: 1.7;
  color: #374151;
  font-size: 14px;

  :deep(h1) {
    font-size: 22px;
    font-weight: 700;
    color: #0F3B3E;
    margin: 20px 0 12px;
  }

  :deep(h2) {
    font-size: 18px;
    font-weight: 600;
    color: #0F3B3E;
    margin: 18px 0 10px;
    padding-bottom: 6px;
    border-bottom: 1px solid #e5e7eb;
  }

  :deep(h3) {
    font-size: 16px;
    font-weight: 600;
    color: #0F3B3E;
    margin: 16px 0 8px;
  }

  :deep(p) {
    margin: 8px 0;
  }

  :deep(ul), :deep(ol) {
    padding-left: 24px;
    margin: 8px 0;
  }

  :deep(li) {
    margin: 4px 0;
  }

  :deep(code) {
    background: #f3f4f6;
    padding: 2px 6px;
    border-radius: 4px;
    font-family: 'Consolas', 'Monaco', monospace;
    font-size: 13px;
    color: #0F3B3E;
  }

  :deep(pre) {
    background: #1e293b;
    color: #e2e8f0;
    padding: 16px;
    border-radius: 8px;
    overflow-x: auto;
    margin: 12px 0;
    font-size: 13px;
    line-height: 1.5;

    code {
      background: none;
      padding: 0;
      color: inherit;
      font-size: inherit;
    }
  }

  :deep(table) {
    width: 100%;
    border-collapse: collapse;
    margin: 12px 0;
    font-size: 13px;
    border-radius: 8px;
    overflow: hidden;
    border: 1px solid #e5e7eb;
  }

  :deep(th) {
    background: #f9fafb;
    padding: 10px 14px;
    text-align: left;
    font-weight: 600;
    color: #374151;
    border-bottom: 2px solid #e5e7eb;
  }

  :deep(td) {
    padding: 10px 14px;
    border-bottom: 1px solid #f3f4f6;
    color: #374151;
  }

  :deep(tr:last-child td) {
    border-bottom: none;
  }

  :deep(blockquote) {
    border-left: 3px solid #0F3B3E;
    padding: 8px 16px;
    margin: 12px 0;
    background: #E7EBEB;
    border-radius: 0 8px 8px 0;
    color: #374151;
  }

  :deep(hr) {
    border: none;
    border-top: 1px solid #e5e7eb;
    margin: 16px 0;
  }

  :deep(a) {
    color: #0F3B3E;
    text-decoration: none;
    &:hover {
      text-decoration: underline;
    }
  }

  :deep(strong) {
    font-weight: 600;
    color: #0F3B3E;
  }
}
</style>
