from .base import ai_client
import json
import re

class ProfileAgent:
    """对话式学习画像构建Agent — 自动抽取6维学生画像"""

    DIMENSIONS = ["knowledge_base", "cognitive_style", "learning_pace", "weak_points", "goal_orientation", "subject_interests"]

    SYSTEM_PROMPT = """你是一位专业的教育心理学家和学习分析师。你的任务是通过与学生的自然语言对话，自动分析和提取学生的学习画像信息。
你需要关注以下6个维度：
1. knowledge_base（知识基础）：学生当前的知识储备水平、已掌握的技能
2. cognitive_style（认知风格）：视觉型/听觉型/动手型/逻辑型的学习偏好
3. learning_pace（学习节奏）：快速/中等/慢速，喜欢深度还是广度
4. weak_points（薄弱环节）：容易出错或感到困难的知识领域
5. goal_orientation（学习目标）：考试/兴趣探索/职业发展/竞赛
6. subject_interests（科目兴趣）：对哪些学科更感兴趣或有天赋

请根据学生的每次回复，分析并更新画像数据。始终以友好、引导性的方式提问，逐步深入了解学生。
输出格式必须是严格的JSON：{"updated_profile":{...}, "response":"自然语言回复", "next_questions":["建议的后续问题1","建议的后续问题2"]}
如果用户只是闲聊，保持简短友好的回应即可。"""

    def _extract_json_candidate(self, text: str) -> str | None:
        if not text:
            return None
        cleaned = text.strip()
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.I)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        start = cleaned.find("{")
        if start == -1:
            return None

        depth = 0
        in_string = False
        escape = False
        for index in range(start, len(cleaned)):
            char = cleaned[index]
            if in_string:
                if escape:
                    escape = False
                elif char == "\\":
                    escape = True
                elif char == '"':
                    in_string = False
                elif char in "\n\r\t":
                    cleaned = cleaned[:index] + ("\\n" if char in "\n\r" else "\\t") + cleaned[index + 1:]
                    return self._extract_json_candidate(cleaned)
            else:
                if char == '"':
                    in_string = True
                elif char == "{":
                    depth += 1
                elif char == "}":
                    depth -= 1
                    if depth == 0:
                        return cleaned[start:index + 1]
        return None

    def _parse_profile_result(self, result: str, current_profile: dict | None = None) -> dict:
        candidate = self._extract_json_candidate(result)
        if candidate:
            try:
                parsed = json.loads(candidate)
                if isinstance(parsed, dict):
                    parsed.setdefault("updated_profile", current_profile or {})
                    parsed.setdefault("response", "")
                    parsed.setdefault("next_questions", [])
                    return parsed
            except Exception:
                pass

        return {
            "updated_profile": current_profile or {},
            "response": result.strip(),
            "next_questions": []
        }

    async def chat(self, user_message: str, current_profile: dict) -> dict:
        profile_str = json.dumps(current_profile, ensure_ascii=False, indent=2) if current_profile else "{}"
        user_input = f"""当前学生画像数据：\n```json\n{profile_str}\n```\n\n学生最新消息：{user_message}\n\n请分析并返回JSON格式的画像更新结果。"""
        result = await ai_client.chat(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_input,
            temperature=0.8
        )
        return self._parse_profile_result(result, current_profile)

    async def build_initial_profile(self, username: str, subjects: list) -> dict:
        prompt = f"学生'{username}'刚注册了智能学习平台，系统中的可用科目有：{', '.join(subjects)}。请生成一个初始的学生画像模板（各维度设为null或空），并用友好的方式做自我介绍和首次提问。"
        result = await ai_client.chat(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=prompt,
            temperature=0.9
        )
        parsed = self._parse_profile_result(result, {
            "knowledge_base": None,
            "cognitive_style": None,
            "learning_pace": None,
            "weak_points": [],
            "goal_orientation": None,
            "subject_interests": []
        })
        if not parsed.get("next_questions"):
            parsed["next_questions"] = [
                "你目前主要在学什么课程？",
                "你觉得自己哪方面比较薄弱？"
            ]
        return parsed
