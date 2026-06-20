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

输出格式必须是严格JSON：
{"path_id":"路径标识","title":"路径名称","description":"路径描述","stages":[
  {"stage":1,"name":"阶段名","goals":["目标1","目标2"],"topics":["知识点1","知识点2"],
   "resources":["推荐资源1","推荐资源2"],"estimated_hours":数字,"prerequisites":["前置要求"],
   "resource_pack":["lecture_doc","mind_map","practice_questions"],
   "completion_criteria":[
     {"metric":"resources_ready","target":3,"description":"至少准备 3 份本阶段资料"},
     {"metric":"resources_completed","target":2,"description":"至少完成 2 份核心资料"},
     {"metric":"practice_questions","target":6,"description":"至少完成 6 道相关练习题"},
     {"metric":"practice_accuracy","target":70,"description":"阶段练习正确率达到 70%"}
   ]}
],"total_estimated_hours":总时长,"adaptation_rules":{"accelerate":["加速条件"],"decelerate":["减速条件"],"review":["复习触发条件"]}}"""

    async def plan(self, profile: dict, progress_data: dict,
                   subject: str = None) -> dict:
        profile_str = json.dumps(profile, ensure_ascii=False) if profile else "{}"
        progress_str = json.dumps(progress_data, ensure_ascii=False) if progress_data else "{}"
        user_input = f"""请为以下学生规划个性化学习路径：
- 学生画像：{profile_str}
- 学习进度数据：{progress_str}
- {'聚焦科目：' + subject if subject else '全科规划'}
请生成包含3-5个阶段的详细学习路径，每个阶段明确目标、知识点、推荐资源、预生成资源包，以及“怎么才算学完这一阶段”的完成判定标准。"""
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
