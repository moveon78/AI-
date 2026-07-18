from .base import ai_client
import json
import re

class PathAgent:
    """个性化学习路径规划和资源推送Agent"""

    SYSTEM_PROMPT = """你是一位专业的学习路径规划师和教育数据分析师。你的任务是基于学生的画像、学习进度和知识掌握情况，科学规划个性化学习路径。
你需要考虑：
1. 知识点之间的依赖关系和先后顺序
2. 学生当前的知识基础和薄弱环节
3. 学生的认知风格和学习节奏偏好
4. 学习目标（考试/兴趣/职业）
5. 已有练习数据的正确率和时间分布
6. 输入中的“目录学习数据”和“AI 学情诊断”

只能依据输入数据生成建议，不得虚构练习记录、错题、复盘结果或知识掌握情况。只提供阶段与任务建议，不能修改已完成阶段或任务。

输出格式必须是严格JSON：
{"path_id":"路径标识","title":"路径名称","description":"路径描述","stages":[
  {"stage":1,"name":"阶段名","goals":["目标1","目标2"],"topics":["知识点1","知识点2"],
   "resources":["推荐资源1","推荐资源2"],"estimated_hours":数字,"prerequisites":["前置要求"],
   "recommended_question_count":数字,"completion_criteria":{"min_questions":数字,"min_accuracy":0到1之间的小数},
   "tasks":[{"title":"任务名称","target_count":数字,"topic":"知识点"}]}
],"total_estimated_hours":总时长,"adaptation_rules":{"accelerate":["加速条件"],"decelerate":["减速条件"],"review":["复习触发条件"]}}"""

    async def plan(self, profile: dict, progress_data: dict,
                   subject: str = None) -> dict:
        profile_str = json.dumps(profile, ensure_ascii=False) if profile else "{}"
        progress_str = json.dumps(progress_data, ensure_ascii=False) if progress_data else "{}"
        directory_data = progress_data.get("directory_learning_data", {}) if isinstance(progress_data, dict) else {}
        diagnosis = progress_data.get("learning_diagnosis", {}) if isinstance(progress_data, dict) else {}
        target_settings = progress_data.get("target_settings", {}) if isinstance(progress_data, dict) else {}
        user_input = f"""请为以下学生规划个性化学习路径：
- 学生画像：{profile_str}
- 目录学习数据：{json.dumps(directory_data, ensure_ascii=False)}
- AI 学情诊断：{json.dumps(diagnosis, ensure_ascii=False)}
- 学习目标设置：{json.dumps(target_settings, ensure_ascii=False)}
- 完整学习进度数据：{progress_str}
- {'聚焦科目：' + subject if subject else '全科规划'}
请生成包含3-5个阶段的详细学习路径，每个阶段明确目标、知识点、推荐资源、预计时长、建议题量、完成标准和任务。"""
        result = await ai_client.chat(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_input,
            temperature=0.6
        )
        try:
            json_match = re.search(r'\{[\s\S]*\}', result)
            if json_match:
                return json.loads(json_match.group())
        except:
            pass
        return {
            "path_id": f"path_{subject or 'general'}",
            "title": f"{subject or '综合'}学习路径",
            "description": result,
            "stages": [],
            "total_estimated_hours": 0
        }

    async def adapt_path(self, current_path: dict, performance_event: dict) -> dict:
        """根据学习表现事件动态调整路径"""
        path_str = json.dumps(current_path, ensure_ascii=False)
        event_str = json.dumps(performance_event, ensure_ascii=False)
        user_input = f"""当前学习路径：{path_str}
最新学习表现事件：{event_str}
请根据这个表现事件判断是否需要调整路径（加速/减速/回溯/保持），返回调整后的路径。"""
        result = await ai_client.chat(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_input,
            temperature=0.5
        )
        try:
            json_match = re.search(r'\{[\s\S]*\}', result)
            if json_match:
                return json.loads(json_match.group())
        except:
            pass
        return current_path
