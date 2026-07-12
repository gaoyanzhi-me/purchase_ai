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

// 渲染容器宽度（像素），对应 PDF 内容宽度 CONTENT_WIDTH (mm)
const RENDER_WIDTH_PX = 800
// 每页最大像素高度（对应 CONTENT_HEIGHT mm）
const MAX_PAGE_HEIGHT_PX = (CONTENT_HEIGHT * RENDER_WIDTH_PX) / CONTENT_WIDTH

/**
 * 添加页脚（居中显示数字页码）
 * 注意：jsPDF 默认 Helvetica 字体不支持中文，中文会显示为乱码，
 * 因此页脚只使用纯数字页码。
 */
function addPageFooter(pdf: jsPDF, pageNum: number): void {
  const pageWidth = pdf.internal.pageSize.getWidth()
  pdf.setFontSize(9)
  pdf.setTextColor(150, 150, 150)
  // 只居中显示数字页码
  pdf.text(String(pageNum), pageWidth / 2, A4_HEIGHT - 12, { align: 'center' })
}

/**
 * 创建单页内容容器
 */
function createPageDiv(): HTMLElement {
  const div = document.createElement('div')
  div.style.padding = '40px'
  div.style.fontFamily = 'Microsoft YaHei, SimHei, sans-serif'
  div.style.background = '#fff'
  return div
}

/**
 * 创建标题元素
 */
function createTitleEl(title: string): HTMLElement {
  const titleEl = document.createElement('h1')
  titleEl.textContent = title
  titleEl.style.fontSize = '24px'
  titleEl.style.color = '#1a1a2e'
  titleEl.style.borderBottom = '2px solid #1a1a2e'
  titleEl.style.paddingBottom = '10px'
  titleEl.style.marginBottom = '20px'
  return titleEl
}

/**
 * 将一个 DOM 元素渲染为 PDF 页面。
 * - 内容不超过一页：直接添加图片
 * - 内容超过一页（超大元素）：使用 canvas 裁剪自动分页
 * 返回渲染完成后的 PDF 页码。
 */
async function renderElementToPdf(
  pdf: jsPDF,
  element: HTMLElement,
  currentPdfPage: number
): Promise<number> {
  const canvas = await html2canvas(element, {
    scale: 2, // 提高清晰度
    useCORS: true,
    logging: false,
    backgroundColor: '#ffffff',
  })

  const imgWidth = CONTENT_WIDTH
  const imgHeight = (canvas.height * imgWidth) / canvas.width

  if (imgHeight <= CONTENT_HEIGHT) {
    // 内容不超过一页，直接添加
    if (currentPdfPage > 0) pdf.addPage()
    const imgData = canvas.toDataURL('image/png')
    pdf.addImage(imgData, 'PNG', MARGIN_LEFT, MARGIN_TOP, imgWidth, imgHeight)
    addPageFooter(pdf, currentPdfPage + 1)
    return currentPdfPage + 1
  }

  // 内容超过一页（超大元素），使用 canvas 裁剪分页
  const totalPages = Math.max(1, Math.ceil(imgHeight / CONTENT_HEIGHT))
  const pageHeightPx = Math.ceil((CONTENT_HEIGHT * canvas.width) / imgWidth)
  let pageNum = currentPdfPage

  for (let page = 0; page < totalPages; page++) {
    if (pageNum > 0) pdf.addPage()

    const srcY = page * pageHeightPx
    const srcHeight = Math.min(pageHeightPx, canvas.height - srcY)

    // 创建临时 canvas 裁剪当前页区域
    const pageCanvas = document.createElement('canvas')
    pageCanvas.width = canvas.width
    pageCanvas.height = srcHeight
    const ctx = pageCanvas.getContext('2d')!
    ctx.fillStyle = '#ffffff'
    ctx.fillRect(0, 0, pageCanvas.width, pageCanvas.height)
    ctx.drawImage(
      canvas,
      0, srcY, canvas.width, srcHeight,
      0, 0, canvas.width, srcHeight
    )

    const pageImgData = pageCanvas.toDataURL('image/png')
    const pageImgHeight = (srcHeight * imgWidth) / canvas.width
    pdf.addImage(pageImgData, 'PNG', MARGIN_LEFT, MARGIN_TOP, imgWidth, pageImgHeight)
    pageNum++
    addPageFooter(pdf, pageNum)
  }

  return pageNum
}

/**
 * 将 HTML 元素导出为 PDF。
 * 使用按元素分页：逐个添加内容元素到页面容器，用 offsetHeight 测量实际高度，
 * 超出页面高度时自动换页，避免在文字行中间截断。
 * @param element - 要导出的 HTML 元素
 * @param filename - PDF 文件名
 * @param title - PDF 标题
 */
export async function exportToPdf(
  element: HTMLElement,
  filename: string = 'report.pdf',
  title: string = '报告'
): Promise<void> {
  // 渲染容器（离屏，不可见）
  const container = document.createElement('div')
  container.style.position = 'absolute'
  container.style.left = '-9999px'
  container.style.top = '0'
  container.style.width = `${RENDER_WIDTH_PX}px`
  container.style.background = '#fff'
  document.body.appendChild(container)

  try {
    const pdf = new jsPDF('p', 'mm', 'a4')
    let pdfPageNum = 0

    // 创建第一页内容容器并添加标题
    let pageDiv = createPageDiv()
    container.appendChild(pageDiv)
    pageDiv.appendChild(createTitleEl(title))

    // 获取内容的子节点
    const contentClone = element.cloneNode(true) as HTMLElement
    const contentWrapper =
      (contentClone.firstElementChild as HTMLElement) || contentClone
    const childNodes = Array.from(contentWrapper.childNodes)

    for (const node of childNodes) {
      // 跳过空白文本节点
      if (node.nodeType === Node.TEXT_NODE && !node.textContent?.trim()) continue

      // 尝试添加节点到当前页
      const nodeClone = node.cloneNode(true)
      pageDiv.appendChild(nodeClone)

      // 检查是否超出页面高度（当前页有多个节点时才考虑换页）
      if (pageDiv.offsetHeight > MAX_PAGE_HEIGHT_PX && pageDiv.childNodes.length > 1) {
        // 超出高度，移除刚添加的节点
        pageDiv.removeChild(nodeClone)

        // 渲染当前页为 PDF
        pdfPageNum = await renderElementToPdf(pdf, pageDiv, pdfPageNum)

        // 新建一页
        container.removeChild(pageDiv)
        pageDiv = createPageDiv()
        container.appendChild(pageDiv)

        // 将节点添加到新页
        pageDiv.appendChild(nodeClone)
      }
    }

    // 渲染最后一页
    if (pageDiv.childNodes.length > 0) {
      pdfPageNum = await renderElementToPdf(pdf, pageDiv, pdfPageNum)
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
  container.style.width = `${RENDER_WIDTH_PX}px`
  container.style.background = '#fff'
  container.style.fontFamily = 'Microsoft YaHei, SimHei, sans-serif'

  document.body.appendChild(container)

  try {
    // 获取原始内容的所有子元素
    const children = Array.from(element.children)

    // 创建PDF
    const pdf = new jsPDF('p', 'mm', 'a4')
    let currentPage = 1
    let pageContainer = document.createElement('div')
    pageContainer.style.padding = '20px'
    container.appendChild(pageContainer)

    // 添加标题到第一页
    pageContainer.appendChild(createTitleEl(title))

    // 估算每页可容纳的高度（像素）
    const pixelsPerMm = RENDER_WIDTH_PX / CONTENT_WIDTH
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
        addPageFooter(pdf, currentPage)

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

      pdf.addImage(imgData, 'PNG', MARGIN_LEFT, MARGIN_TOP, imgWidth, imgHeight)
      addPageFooter(pdf, currentPage)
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
    // 表格处理（整体匹配表格块，正确区分表头和数据行）
    .replace(/((?:^\|.*\|\s*$\n?)+)/gm, (tableBlock) => {
      const rows = tableBlock.trim().split('\n').filter(r => r.trim())
      if (rows.length < 2) return tableBlock

      // 解析单元格内容
      const parseCells = (row: string): string[] =>
        row.split('|').filter(c => c.trim()).map(c => c.trim())

      // 第一行是表头
      const headerCells = parseCells(rows[0])
      const theadHtml = headerCells.map(c =>
        `<th style="border:1px solid #d1d5db;padding:8px;font-size:13px;background:#f3f4f6;font-weight:600;text-align:left;">${c}</th>`
      ).join('')

      // 跳过分隔行（第二行如果包含 ---）
      let dataStartIdx = 1
      if (rows[1] && rows[1].includes('---')) {
        dataStartIdx = 2
      }

      // 数据行
      let tbodyHtml = ''
      for (let i = dataStartIdx; i < rows.length; i++) {
        const cells = parseCells(rows[i])
        const tds = cells.map(c =>
          `<td style="border:1px solid #e5e7eb;padding:8px;font-size:13px;">${c}</td>`
        ).join('')
        tbodyHtml += `<tr>${tds}</tr>`
      }

      return `<table style="width:100%;border-collapse:collapse;margin:12px 0;"><thead><tr>${theadHtml}</tr></thead><tbody>${tbodyHtml}</tbody></table>`
    })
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
