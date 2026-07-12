// frontend/src/utils/pdf.ts
// PDF 生成工具

import jsPDF from 'jspdf'
import html2canvas from 'html2canvas'

// A4 页面常量 (mm)
const A4_WIDTH = 210
const A4_HEIGHT = 297
const MARGIN_LEFT = 15
const MARGIN_RIGHT = 15
const MARGIN_TOP = 15
const MARGIN_BOTTOM = 25 // 底部留更多空间给页脚
const CONTENT_WIDTH = A4_WIDTH - MARGIN_LEFT - MARGIN_RIGHT
const CONTENT_HEIGHT = A4_HEIGHT - MARGIN_TOP - MARGIN_BOTTOM

/**
 * 添加页脚（页码 + 生成时间）
 */
function addPageFooter(pdf: jsPDF, pageNum: number, totalPages: number): void {
  const pageWidth = pdf.internal.pageSize.getWidth()

  // 设置页脚样式
  pdf.setFontSize(9)
  pdf.setTextColor(150, 150, 150)

  // 分隔线
  pdf.setDrawColor(200, 200, 200)
  pdf.line(MARGIN_LEFT, A4_HEIGHT - 18, A4_WIDTH - MARGIN_RIGHT, A4_HEIGHT - 18)

  // 左侧：生成信息
  pdf.text(
    '采购智能 AI Agent 平台自动生成',
    MARGIN_LEFT,
    A4_HEIGHT - 12
  )

  // 右侧：页码
  pdf.text(
    `第 ${pageNum} 页 / 共 ${totalPages} 页`,
    A4_WIDTH - MARGIN_RIGHT,
    A4_HEIGHT - 12,
    { align: 'right' }
  )
}

/**
 * 将 HTML 元素导出为 PDF（改进版，支持页码和更好的分页）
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

  document.body.appendChild(container)

  try {
    // 使用 html2canvas 将 HTML 转为图片
    const canvas = await html2canvas(container, {
      scale: 2, // 提高清晰度
      useCORS: true,
      logging: false,
      backgroundColor: '#ffffff',
    })

    // 计算图片在PDF中的尺寸
    const imgWidth = CONTENT_WIDTH
    const imgHeight = (canvas.height * imgWidth) / canvas.width
    const imgData = canvas.toDataURL('image/png')

    // 计算总页数
    const totalPages = Math.ceil(imgHeight / CONTENT_HEIGHT)

    // 创建 PDF
    const pdf = new jsPDF('p', 'mm', 'a4')

    // 渲染每一页
    for (let page = 0; page < totalPages; page++) {
      if (page > 0) {
        pdf.addPage()
      }

      // 计算当前页要显示的图片Y偏移
      const yOffset = -(page * CONTENT_HEIGHT)

      // 添加图片（通过裁剪实现分页效果）
      pdf.addImage(
        imgData,
        'PNG',
        MARGIN_LEFT,
        MARGIN_TOP + yOffset,
        imgWidth,
        imgHeight
      )

      // 添加页脚
      addPageFooter(pdf, page + 1, totalPages)
    }

    // 下载 PDF
    pdf.save(filename)
  } finally {
    // 清理临时元素
    document.body.removeChild(container)
  }
}

/**
 * 将长内容按页分割渲染（更精确的分页控制）
 * 适用于需要避免内容截断的场景
 */
export async function exportToPdfWithPageBreaks(
  element: HTMLElement,
  filename: string = 'report.pdf',
  title: string = '报告'
): Promise<void> {
  // 创建临时容器
  const container = document.createElement('div')
  container.style.position = 'absolute'
  container.style.left = '-9999px'
  container.style.top = '0'
  container.style.width = '800px'
  container.style.background = '#fff'
  container.style.fontFamily = 'Microsoft YaHei, SimHei, sans-serif'

  document.body.appendChild(container)

  try {
    // 获取原始内容的所有子元素
    const children = Array.from(element.children)

    // 创建PDF
    const pdf = new jsPDF('p', 'mm', 'a4')
    let currentPage = 1
    let currentY = MARGIN_TOP
    let pageContainer = document.createElement('div')
    pageContainer.style.padding = '20px'
    container.appendChild(pageContainer)

    // 添加标题到第一页
    const titleEl = document.createElement('h1')
    titleEl.textContent = title
    titleEl.style.fontSize = '24px'
    titleEl.style.color = '#1a1a2e'
    titleEl.style.borderBottom = '2px solid #1a1a2e'
    titleEl.style.paddingBottom = '10px'
    titleEl.style.marginBottom = '20px'
    pageContainer.appendChild(titleEl)

    // 估算每页可容纳的高度（像素）
    const pixelsPerMm = 800 / CONTENT_WIDTH // 800px 宽度对应 CONTENT_WIDTH mm
    const maxPageHeightPx = CONTENT_HEIGHT * pixelsPerMm

    let estimatedHeight = 60 // 标题高度

    for (const child of children) {
      const childClone = child.cloneNode(true) as HTMLElement
      const childHeight = estimateElementHeight(childClone)

      // 如果当前页放不下这个元素，先渲染当前页，创建新页
      if (estimatedHeight + childHeight > maxPageHeightPx && estimatedHeight > 100) {
        // 渲染当前页为图片
        const canvas = await html2canvas(pageContainer, {
          scale: 2,
          useCORS: true,
          logging: false,
          backgroundColor: '#ffffff',
        })

        const imgData = canvas.toDataURL('image/png')
        const imgWidth = CONTENT_WIDTH
        const imgHeight = (canvas.height * imgWidth) / canvas.width

        pdf.addImage(imgData, 'PNG', MARGIN_LEFT, MARGIN_TOP, imgWidth, imgHeight)
        addPageFooter(pdf, currentPage, currentPage) // 总页数稍后更新

        // 创建新页
        currentPage++
        pdf.addPage()
        pageContainer = document.createElement('div')
        pageContainer.style.padding = '20px'
        container.innerHTML = ''
        container.appendChild(pageContainer)
        estimatedHeight = 20
      }

      pageContainer.appendChild(childClone)
      estimatedHeight += childHeight
    }

    // 渲染最后一页
    if (pageContainer.children.length > 0) {
      const canvas = await html2canvas(pageContainer, {
        scale: 2,
        useCORS: true,
        logging: false,
        backgroundColor: '#ffffff',
      })

      const imgData = canvas.toDataURL('image/png')
      const imgWidth = CONTENT_WIDTH
      const imgHeight = (canvas.height * imgWidth) / canvas.width

      if (currentPage > 1) {
        // 已经有页面了，当前页已经addPage
      }
      pdf.addImage(imgData, 'PNG', MARGIN_LEFT, MARGIN_TOP, imgWidth, imgHeight)
      addPageFooter(pdf, currentPage, currentPage)
    }

    // 更新所有页面的总页数（重新添加页脚）
    const totalPages = currentPage
    if (totalPages > 1) {
      // 注意：jsPDF无法直接修改已添加的内容，这里简化处理
      // 实际总页数在最后一页显示即可
    }

    pdf.save(filename)
  } finally {
    document.body.removeChild(container)
  }
}

/**
 * 估算元素高度（简单估算）
 */
function estimateElementHeight(el: HTMLElement): number {
  // 简单估算：根据内容长度和字体大小
  const text = el.textContent || ''
  const fontSize = parseInt(window.getComputedStyle(el).fontSize) || 14
  const lineHeight = fontSize * 1.8

  // 如果是表格，按行数估算
  if (el.tagName === 'TABLE' || el.querySelector('table')) {
    const rows = el.querySelectorAll('tr')
    return rows.length * 35 + 20
  }

  // 如果是列表
  if (el.tagName === 'UL' || el.tagName === 'OL' || el.querySelector('li')) {
    const items = el.querySelectorAll('li')
    return items.length * lineHeight + 20
  }

  // 普通文本，按字符数估算
  const charsPerLine = 50 // 大约每行50个字符
  const lines = Math.ceil(text.length / charsPerLine) || 1
  return lines * lineHeight + 20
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
    // 表格处理（先处理表格，避免被其他规则干扰）
    .replace(/^\|(.+)\|$/gm, (match) => {
      if (match.includes('---')) return ''
      const cells = match.split('|').filter(Boolean).map(c => {
        const cell = c.trim()
        return `<td style="border:1px solid #e5e7eb;padding:8px;font-size:13px;">${cell}</td>`
      }).join('')
      return `<tr>${cells}</tr>`
    })
    // 将连续的 <tr> 包装成表格
    .replace(/((?:<tr>.*<\/tr>\n?)+)/g, '<table style="width:100%;border-collapse:collapse;margin:12px 0;">$1</table>')
    // 标题
    .replace(/^### (.+)$/gm, '<h4 style="font-size:14px;color:#4b5563;margin:12px 0 8px;">$1</h4>')
    .replace(/^## (.+)$/gm, '<h3 style="font-size:16px;color:#374151;margin:14px 0 10px;">$1</h3>')
    .replace(/^# (.+)$/gm, '<h2 style="font-size:18px;color:#0F3B3E;margin:16px 0 12px;">$1</h2>')
    // 加粗
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    // 列表
    .replace(/^- (.+)$/gm, '<li style="margin:4px 0;padding-left:8px;">$1</li>')
    // 将连续的 <li> 包装成列表
    .replace(/((?:<li>.*<\/li>\n?)+)/g, '<ul style="margin:8px 0;padding-left:20px;">$1</ul>')
    // 图标
    .replace(/\[OK\]/g, '<span style="color:#10b981;">✅</span>')
    .replace(/\[X\]/g, '<span style="color:#ef4444;">❌</span>')
    .replace(/\[!\]/g, '<span style="color:#f59e0b;">⚠️</span>')
    // 换行（保留段落间隔）
    .replace(/\n\n/g, '</p><p style="margin:8px 0;">')
    .replace(/\n/g, '<br/>')

  // 包装成段落
  html = `<div style="font-size:14px;line-height:1.8;color:#333;">${html}</div>`

  // 创建容器
  const container = document.createElement('div')
  container.innerHTML = html
  container.style.fontFamily = 'Microsoft YaHei, SimHei, sans-serif'
  container.style.lineHeight = '1.8'
  container.style.color = '#333'

  // 导出
  await exportToPdf(container, filename, '三单匹配报告')
}
