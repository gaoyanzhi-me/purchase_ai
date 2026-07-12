// frontend/src/utils/pdf.ts
// PDF 生成工具

import jsPDF from 'jspdf'
import html2canvas from 'html2canvas'

/**
 * 将 HTML 元素导出为 PDF
 * @param element - 要导出的 HTML 元素
 * @param filename - PDF 文件名
 * @param title - PDF 标题
 */
export async function exportToPdf(
  element: HTMLElement,
  filename: string = 'report.pdf',
  title: string = '报告'
): Promise<void> {
  // 创建临时容器，用于渲染
  const container = document.createElement('div')
  container.style.position = 'absolute'
  container.style.left = '-9999px'
  container.style.top = '0'
  container.style.width = '800px' // 固定宽度，确保排版一致
  container.style.background = '#fff'
  container.style.padding = '40px'
  container.style.fontFamily = 'Microsoft YaHei, SimHei, sans-serif'

  // 添加标题
  const titleEl = document.createElement('h1')
  titleEl.textContent = title
  titleEl.style.fontSize = '24px'
  titleEl.style.color = '#1a1a2e'
  titleEl.style.borderBottom = '2px solid #1a1a2e'
  titleEl.style.paddingBottom = '10px'
  titleEl.style.marginBottom = '20px'
  container.appendChild(titleEl)

  // 复制内容
  const content = element.cloneNode(true) as HTMLElement
  container.appendChild(content)

  // 添加页脚
  const footer = document.createElement('div')
  footer.style.marginTop = '40px'
  footer.style.borderTop = '1px solid #e5e7eb'
  footer.style.paddingTop = '12px'
  footer.style.fontSize = '11px'
  footer.style.color = '#999'
  footer.style.textAlign = 'center'
  footer.textContent = `此报告由采购智能 AI Agent 平台自动生成 | ${new Date().toLocaleString('zh-CN')}`
  container.appendChild(footer)

  document.body.appendChild(container)

  try {
    // 使用 html2canvas 将 HTML 转为图片
    const canvas = await html2canvas(container, {
      scale: 2, // 提高清晰度
      useCORS: true,
      logging: false,
      backgroundColor: '#ffffff',
    })

    // 计算 PDF 尺寸
    const imgWidth = 210 - 20 - 20 // A4 宽度减去左右边距
    const pageHeight = 297 - 20 - 20 // A4 高度减去上下边距
    const imgHeight = (canvas.height * imgWidth) / canvas.width
    let heightLeft = imgHeight
    let position = 10 // 上边距

    // 创建 PDF
    const pdf = new jsPDF('p', 'mm', 'a4')
    const imgData = canvas.toDataURL('image/png')

    // 添加第一页
    pdf.addImage(imgData, 'PNG', 10, position, imgWidth, imgHeight)
    heightLeft -= pageHeight

    // 如果内容超过一页，添加更多页
    while (heightLeft > 0) {
      position = heightLeft - imgHeight + 10
      pdf.addPage()
      pdf.addImage(imgData, 'PNG', 10, position, imgWidth, imgHeight)
      heightLeft -= pageHeight
    }

    // 下载 PDF
    pdf.save(filename)
  } finally {
    // 清理临时元素
    document.body.removeChild(container)
  }
}

/**
 * 将 Markdown 文本转为 HTML 并导出为 PDF
 * @param markdown - Markdown 文本
 * @param filename - PDF 文件名
 */
export async function exportMarkdownToPdf(
  markdown: string,
  filename: string = 'report.pdf'
): Promise<void> {
  // 简单的 Markdown 转 HTML
  let html = markdown
    // 标题
    .replace(/^### (.+)$/gm, '<h4 style="font-size:14px;color:#4b5563;margin:12px 0 8px;">$1</h4>')
    .replace(/^## (.+)$/gm, '<h3 style="font-size:16px;color:#374151;margin:14px 0 10px;">$1</h3>')
    .replace(/^# (.+)$/gm, '<h2 style="font-size:18px;color:#0F3B3E;margin:16px 0 12px;">$1</h2>')
    // 加粗
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    // 列表
    .replace(/^- (.+)$/gm, '<li style="margin:4px 0;padding-left:8px;">$1</li>')
    // 表格行
    .replace(/\|(.+)\|/g, (match) => {
      if (match.includes('---')) return ''
      const cells = match.split('|').filter(Boolean).map(c => {
        const cell = c.trim()
        return `<td style="border:1px solid #e5e7eb;padding:8px;font-size:13px;">${cell}</td>`
      }).join('')
      return `<tr>${cells}</tr>`
    })
    // 图标
    .replace(/\[OK\]/g, '<span style="color:#10b981;">✅</span>')
    .replace(/\[X\]/g, '<span style="color:#ef4444;">❌</span>')
    .replace(/\[!\]/g, '<span style="color:#f59e0b;">⚠️</span>')
    // 换行
    .replace(/\n/g, '<br/>')

  // 创建容器
  const container = document.createElement('div')
  container.innerHTML = html
  container.style.fontFamily = 'Microsoft YaHei, SimHei, sans-serif'
  container.style.lineHeight = '1.8'
  container.style.color = '#333'

  // 导出
  await exportToPdf(container, filename, '三单匹配报告')
}
