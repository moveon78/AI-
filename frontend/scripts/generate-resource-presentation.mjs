import fs from 'node:fs/promises'
import path from 'node:path'
import PptxGenJS from 'pptxgenjs'

const [inputPath, outputPath] = process.argv.slice(2)
if (!inputPath || !outputPath) throw new Error('需要提供课件内容 JSON 路径和 PPTX 输出路径')

const payload = JSON.parse(await fs.readFile(inputPath, 'utf8'))
const pptx = new PptxGenJS()
pptx.layout = 'LAYOUT_WIDE'
pptx.author = '智能刷题学习平台'
pptx.subject = payload.topic || '学习课件'
pptx.title = payload.title || `${payload.topic || '学习'}课件`
pptx.company = '智能刷题学习平台'
pptx.lang = 'zh-CN'
pptx.theme = {
  headFontFace: 'Microsoft YaHei', bodyFontFace: 'Microsoft YaHei', lang: 'zh-CN'
}

const templates = {
  classic: { navy: '17233A', blue: '4169E1', pale: 'F4F7FD', ink: '26364E', muted: '67768C', line: 'DCE4F1', green: '249B78', canvas: 'FFFFFF' },
  mint: { navy: '103C3A', blue: '238B7A', pale: 'EFFAF6', ink: '183B38', muted: '617976', line: 'CEE8DF', green: '16966F', canvas: 'FCFFFD' },
  dark: { navy: '111827', blue: '57A4FF', pale: '202C41', ink: 'F1F5F9', muted: 'B8C5D8', line: '3B4A63', green: '70D6AE', canvas: '172033' },
  warm: { navy: '57311F', blue: 'C96831', pale: 'FFF5EC', ink: '4A3026', muted: '856A5C', line: 'F0D9C6', green: 'A86B2B', canvas: 'FFFCF8' }
}
const colors = templates[payload.template] || templates.classic

function addFooter(slide, page) {
  slide.addShape(pptx.ShapeType.line, { x: 0.55, y: 7.07, w: 12.2, h: 0, line: { color: colors.line, width: 0.7 } })
  slide.addText('智能刷题学习平台 · 个性化学习课件', { x: 0.55, y: 7.12, w: 4.6, h: 0.2, fontFace: 'Microsoft YaHei', fontSize: 8.5, color: colors.muted, margin: 0 })
  slide.addText(String(page), { x: 12.25, y: 7.12, w: 0.45, h: 0.2, fontFace: 'Microsoft YaHei', fontSize: 8.5, color: colors.muted, align: 'right', margin: 0 })
}

function addTitle(slide, title, subtitle = '') {
  slide.background = { color: colors.canvas }
  slide.addShape(pptx.ShapeType.rect, { x: 0, y: 0, w: 13.333, h: 0.18, fill: { color: colors.blue }, line: { color: colors.blue } })
  slide.addText(title, { x: 0.62, y: 0.48, w: 11.9, h: 0.46, fontFace: 'Microsoft YaHei', fontSize: 25, bold: true, color: colors.ink, margin: 0, breakLine: false, fit: 'shrink' })
  if (subtitle) slide.addText(subtitle, { x: 0.64, y: 1.03, w: 11.8, h: 0.27, fontFace: 'Microsoft YaHei', fontSize: 11.5, color: colors.muted, margin: 0, fit: 'shrink' })
}

function addBullets(slide, bullets, startY = 1.62) {
  const items = (bullets || []).filter(Boolean).slice(0, 6)
  const body = items.length ? items.map(text => ({ text: String(text), options: { bullet: { indent: 16 }, hanging: 3 } })) : [{ text: '请结合当前学习内容补充说明。', options: { bullet: { indent: 16 }, hanging: 3 } }]
  slide.addText(body, { x: 0.85, y: startY, w: 7.15, h: 4.85, fontFace: 'Microsoft YaHei', fontSize: 19, color: colors.ink, breakLine: true, paraSpaceAfterPt: 12, breakLine: false, fit: 'shrink', margin: 0.03, valign: 'top' })
}

function addSideCallout(slide, slideData) {
  slide.addShape(pptx.ShapeType.roundRect, { x: 8.45, y: 1.58, w: 4.15, h: 4.6, rectRadius: 0.08, fill: { color: colors.pale }, line: { color: colors.line, width: 1 } })
  slide.addText('学习提示', { x: 8.8, y: 1.92, w: 3.45, h: 0.28, fontFace: 'Microsoft YaHei', fontSize: 16, bold: true, color: colors.blue, margin: 0 })
  slide.addText(slideData.note || slideData.speaker_note || '先理解定义与关系，再结合例题检验掌握程度。', { x: 8.8, y: 2.45, w: 3.35, h: 1.55, fontFace: 'Microsoft YaHei', fontSize: 14, color: colors.ink, margin: 0.02, fit: 'shrink', valign: 'mid' })
  if (slideData.example) {
    slide.addText('示例', { x: 8.8, y: 4.35, w: 3.25, h: 0.24, fontFace: 'Microsoft YaHei', fontSize: 13, bold: true, color: colors.green, margin: 0 })
    slide.addText(slideData.example, { x: 8.8, y: 4.72, w: 3.25, h: 0.88, fontFace: 'Microsoft YaHei', fontSize: 12, color: colors.muted, margin: 0.02, fit: 'shrink' })
  }
}

for (const [index, slideData] of (payload.slides || []).entries()) {
  const slide = pptx.addSlide()
  const layout = slideData.layout || (index === 0 ? 'cover' : 'content')
  if (layout === 'cover') {
    slide.background = { color: colors.navy }
    slide.addShape(pptx.ShapeType.arc, { x: 8.7, y: -1.0, w: 5.6, h: 5.6, adjustPoint: 0.3, rotate: 30, line: { color: '5E88FB', transparency: 40, width: 2.5 }, adjustPoint: 0.35 })
    slide.addShape(pptx.ShapeType.ellipse, { x: 9.8, y: 4.35, w: 2.35, h: 2.35, fill: { color: '254B8C', transparency: 10 }, line: { color: '254B8C', transparency: 100 } })
    slide.addText(slideData.title || payload.title || '学习课件', { x: 0.82, y: 1.6, w: 8.3, h: 1.05, fontFace: 'Microsoft YaHei', fontSize: 35, bold: true, color: 'FFFFFF', margin: 0, breakLine: false, fit: 'shrink' })
    slide.addText(slideData.subtitle || `主题：${payload.topic || '当前知识点'}`, { x: 0.86, y: 2.95, w: 7.2, h: 0.4, fontFace: 'Microsoft YaHei', fontSize: 18, color: 'C7D7FF', margin: 0, fit: 'shrink' })
    slide.addText((slideData.bullets || []).slice(0, 3).join('  ·  '), { x: 0.88, y: 4.7, w: 7.6, h: 0.35, fontFace: 'Microsoft YaHei', fontSize: 14, color: 'AFC4F9', margin: 0, fit: 'shrink' })
    slide.addText('智能刷题学习平台', { x: 0.88, y: 6.65, w: 3.2, h: 0.25, fontFace: 'Microsoft YaHei', fontSize: 10, color: 'AFC4F9', margin: 0 })
  } else if (layout === 'references') {
    addTitle(slide, slideData.title || '资料来源与延伸学习', '本课件引用或参考的学习资料')
    addBullets(slide, slideData.bullets, 1.65)
    addSideCallout(slide, { note: '建议先完成本课件中的重点内容，再回到原始资料核对细节。' })
    addFooter(slide, index + 1)
  } else {
    addTitle(slide, slideData.title || `知识点 ${index}`, slideData.subtitle || '')
    addBullets(slide, slideData.bullets)
    addSideCallout(slide, slideData)
    addFooter(slide, index + 1)
  }
}

await fs.mkdir(path.dirname(outputPath), { recursive: true })
await pptx.writeFile({ fileName: outputPath })
