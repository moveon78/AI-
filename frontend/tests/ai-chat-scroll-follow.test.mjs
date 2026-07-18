import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

const files = [
  '../src/views/AITutor.vue',
  '../src/views/KnowledgeExploration.vue',
  '../src/components/QuestionFollowupDialog.vue',
  '../src/views/ProfileChat.vue'
]

test('所有 AI 聊天窗口在阅读历史时停止强制滚动', () => {
  for (const file of files) {
    const source = readFileSync(new URL(file, import.meta.url), 'utf8')
    assert.match(source, /const followLatest\s*=\s*ref\(true\)/, `${file} 应保存跟随状态`)
    assert.match(source, /handle\w*Scroll/, `${file} 应响应用户滚动`)
    assert.match(source, /clientHeight\s*<=\s*72/, `${file} 应根据距底部阈值判断跟随`)
    assert.match(source, /scrollToLatest/, `${file} 应提供回到最新操作`)
  }
})
