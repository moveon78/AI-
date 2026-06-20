export function readQueryText(query, key) {
  const value = query?.[key]
  return typeof value === 'string' ? value : ''
}

export function buildResourceRoute({
  source = '',
  subject = '',
  topic = '',
  stageName = '',
  stageIndex = '',
  pathId = '',
  pathTitle = '',
  type = 'lecture_doc',
  autoGenerate = false
} = {}) {
  return {
    path: '/resources',
    query: {
      source,
      subject,
      topic,
      stage_name: stageName,
      stage_index: String(stageIndex || ''),
      path_id: String(pathId || ''),
      path_title: pathTitle,
      type,
      auto_generate: autoGenerate ? '1' : '0'
    }
  }
}

export function getResourceSourceMeta(query = {}) {
  const source = readQueryText(query, 'source')
  const subject = readQueryText(query, 'subject') || '当前科目'
  const topic = readQueryText(query, 'topic')
  const stageName = readQueryText(query, 'stage_name')

  const topicCopy = topic ? `，并带入了“${topic}”这个主题` : ''
  const stageCopy = stageName ? `，当前学习重点是“${stageName}”` : ''

  if (source === 'knowledge-graph') {
    return {
      label: '来自图谱',
      summary: `你是从知识图谱跳转过来的，这里会优先展示 ${subject} 相关的继续学习资源${topicCopy}。`
    }
  }
  if (source === 'knowledge-search') {
    return {
      label: '来自资料搜索',
      summary: `你刚从资料搜索进入这里，系统会围绕 ${subject} 继续整理能直接拿来学习的内容${topicCopy}。`
    }
  }
  if (source === 'learning-plan') {
    return {
      label: '来自学习规划',
      summary: `你是从学习规划进入这里的，这里会优先收拢 ${subject} 当前阶段最该看的资源${stageCopy}${topicCopy}。`
    }
  }
  if (source === 'material') {
    return {
      label: '来自课程资料',
      summary: `你是从课程资料工具页进入这里的，可以继续围绕 ${subject} 生成讲解、代码或练习材料${topicCopy}。`
    }
  }
  if (source === 'recommendation') {
    return {
      label: '来自推荐结果',
      summary: `这里已经按推荐结果带入 ${subject} 的当前重点，你可以直接开始查看或生成资源${topicCopy}。`
    }
  }
  return {
    label: '',
    summary: ''
  }
}
