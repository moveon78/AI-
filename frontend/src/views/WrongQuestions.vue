<template>
  <div class="wrong-questions">
    <div class="wrong-filter-row">
      <el-select v-model="filters.subject" clearable placeholder="科目"><el-option v-for="value in filterValues.subjects" :key="value" :label="value" :value="value" /></el-select>
      <el-select v-model="filters.question_bank_path" clearable placeholder="题库路径"><el-option v-for="value in filterValues.paths" :key="value" :label="value" :value="value" /></el-select>
      <el-select v-model="filters.knowledge_point" clearable placeholder="知识点"><el-option v-for="value in filterValues.points" :key="value" :label="value" :value="value" /></el-select>
      <el-select v-model="filters.question_type" clearable placeholder="题型"><el-option v-for="value in filterValues.types" :key="value" :label="typeLabel(value)" :value="value" /></el-select>
      <el-select v-model="filters.mastery_status" clearable placeholder="掌握状态"><el-option label="待巩固" value="pending_consolidation" /><el-option label="需强化" value="needs_reinforcement" /><el-option label="已掌握" value="mastered" /></el-select>
      <button type="button" class="subtle-button" @click="load">筛选</button>
    </div>
    <p v-if="!items.length" class="empty">暂无符合条件的错题，继续练习会自动归档。</p>
    <article v-for="item in items" :key="item.id" class="wrong-card">
      <div><span class="type-label">{{ typeLabel(item.question_type) }}</span><span>{{ item.subject }} · {{ item.question_bank_path }}</span></div>
      <h3>{{ item.title }}</h3><p>知识点：{{ item.knowledge_point }} · 错误 {{ item.error_count }} 次 · {{ statusLabel(item.mastery_status) }}</p>
      <p class="reason">{{ item.latest_error_reason }}</p>
      <div class="wrong-actions"><button @click="practice(item)">重新练习</button><button @click="showExplanation(item)">查看解析</button><button @click="analyze(item)">AI 分析错误原因</button><button @click="joinReview(item)">加入复盘</button><button @click="remove(item)">移出错题库</button></div>
    </article>
  </div>
</template>
<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../api'
const router = useRouter(); const user = ref(JSON.parse(localStorage.getItem('user') || '{}')); const items = ref([])
const filters = reactive({ subject: '', question_bank_path: '', knowledge_point: '', question_type: '', mastery_status: '' })
const filterValues = computed(() => ({ subjects: [...new Set(items.value.map(x => x.subject).filter(Boolean))], paths: [...new Set(items.value.map(x => x.question_bank_path).filter(Boolean))], points: [...new Set(items.value.map(x => x.knowledge_point).filter(Boolean))], types: [...new Set(items.value.map(x => x.question_type).filter(Boolean))] }))
onMounted(load)
async function load () { try { items.value = (await api.getWrongQuestions(user.value.id, filters)).items || [] } catch { ElMessage.warning('错题库读取失败') } }
function practice (item) { router.push(`/practice/${item.question_id}`) }
async function showExplanation (item) { await ElMessageBox.alert(item.explanation || '暂无解析', item.title) }
async function analyze (item) { try { const result = await api.analyzeWrongQuestion(item.id, user.value.id); item.latest_error_reason = result.analysis } catch { ElMessage.warning('AI 分析暂不可用') } }
async function joinReview (item) { try { await api.addWrongQuestionToReview(item.id, user.value.id); ElMessage.success('已加入复盘') } catch { ElMessage.warning('加入复盘失败') } }
async function remove (item) { try { await api.removeWrongQuestion(item.id, user.value.id); items.value = items.value.filter(x => x.id !== item.id); ElMessage.success('已移出错题库') } catch { ElMessage.warning('操作失败') } }
function typeLabel (value) { return ({ single_choice: '单选题', multiple_choice: '多选题', true_false: '判断题', fill_blank: '填空题', short_answer: '简答题' })[value] || value }
function statusLabel (value) { return ({ needs_reinforcement: '需强化', pending_consolidation: '待巩固', mastered: '已掌握' })[value] || value }
</script>
<style scoped>
.wrong-questions{padding:20px 22px}.wrong-filter-row,.wrong-actions{display:flex;gap:8px;flex-wrap:wrap}.wrong-filter-row :deep(.el-select){width:150px}.wrong-card{margin-top:14px;padding:16px;border:1px solid var(--line-soft);border-radius:14px;background:#fff}.wrong-card h3{margin:9px 0}.wrong-card p{color:var(--ink-soft);margin:7px 0}.reason{padding:8px;background:var(--brand-soft);border-radius:8px}.wrong-actions{margin-top:12px}.wrong-actions button{border:1px solid var(--line-soft);background:#fff;border-radius:8px;padding:6px 10px}.empty{padding:28px;color:var(--ink-faint)}
</style>
