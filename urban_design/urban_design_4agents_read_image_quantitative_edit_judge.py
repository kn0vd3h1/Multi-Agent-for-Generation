import os
import asyncio
import sys
import fire
from base64 import b64encode
from pathlib import Path
from io import BytesIO
from typing import Dict, List, Tuple, Optional, Union

import datetime

import cv2
import numpy as np
from PIL import Image
import json

import urllib.request
import time
import requests
import random

from metagpt.const import METAGPT_ROOT, DEFAULT_WORKSPACE_ROOT
from metagpt.roles.di.data_interpreter import DataInterpreter

from metagpt.context import Context
from metagpt.environment import Environment
from metagpt.actions import Action, UserRequirement
from metagpt.logs import logger
from metagpt.roles import Role
from metagpt.schema import Message
from metagpt.team import Team
from metagpt.tools.tool_recommend import BM25ToolRecommender

from api_payload import i2i_controlnet_payload, t2i_controlnet_payload, i2i_payload
from sd_webapi import timestamp, encode_file_to_base64, decode_and_save_base64, call_api, call_img2img_api, call_txt2img_api

import re
from utils.execution_logger import ExecutionLogger
from utils.llm_utils import LLMUtils

# from scripts.read_shp import read_shapefile
from scripts.enhanced_cityengine_processor import EnhancedCityEngineProcessor
# from scripts.render_obj_blender import render_multiple_objs, read_mtl_colors


# 创建基础目录结构
save_dir = str(DEFAULT_WORKSPACE_ROOT / "urban_design")
os.makedirs(save_dir, exist_ok=True)

# 使用同一个时间戳创建结果目录
timestamp_str = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
result_dir = os.path.join(save_dir, timestamp_str)
os.makedirs(result_dir, exist_ok=True)

# 创建子目录
logs_dir = os.path.join(result_dir, "logs")
suggestions_dir = os.path.join(result_dir, "suggestions")
gen_image_path = os.path.join(result_dir, "sd_api_out")

os.makedirs(logs_dir, exist_ok=True)
os.makedirs(suggestions_dir, exist_ok=True)
os.makedirs(gen_image_path, exist_ok=True)

# 初始化日志记录器
execution_logger = ExecutionLogger(result_dir=result_dir)


def encode_image(image_path: Path | str) -> str:
    """Encodes image to base64."""    
    with open(image_path, "rb") as img_file:
        b64code = b64encode(img_file.read()).decode('utf-8')
        return b64code


def encode_image_resize(image_path: str, resize: bool = True, new_width: int = 512, new_height: int = 512) -> str:
    """
    处理图片用于WebUI，可以选择是否缩放
    
    Args:
        image_path (str): 图片路径
        resize (bool): 是否缩放图片
        max_size (int): 缩放后的最大尺寸（宽或高的最大值）
    
    Returns:
        str: base64编码的图片
    """
    from PIL import Image
    import io
    
    try:
        # 读取图片
        with Image.open(image_path) as img:
            print(f"📸 原始图片尺寸: {img.size}")
            
            if resize:
                # 计算等比例缩放
                width, height = img.size
                print(f"📐 原始尺寸: {width}x{height}")                      
                print(f"📏 缩放后尺寸: {new_width}x{new_height}")
                
                # 缩放图片，使用高质量的重采样方法
                img_resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                
                # 转换为RGB模式（确保兼容性）
                if img_resized.mode != 'RGB':
                    img_resized = img_resized.convert('RGB')
                
                # 保存到内存
                buffer = io.BytesIO()
                img_resized.save(buffer, format='PNG', optimize=True)
                buffer.seek(0)
                
                # 编码为base64
                b64code = b64encode(buffer.getvalue()).decode('utf-8')
                print(f"✅ 图片处理完成，base64长度: {len(b64code)}")
                
            else:
                # 不缩放，直接编码
                print("📸 不进行缩放，直接编码原图")
                buffer = io.BytesIO()
                img.save(buffer, format='PNG')
                buffer.seek(0)
                b64code = b64encode(buffer.getvalue()).decode('utf-8')
                print(f"✅ 图片处理完成，base64长度: {len(b64code)}")
            
            return b64code
            
    except Exception as e:
        print(f"❌ 图片处理失败: {e}")
        # 如果处理失败，回退到原始方法
        print("🔄 回退到原始encode_image方法")
        return encode_image(image_path)


def extract_final_suggestion(summary_json_str):
    """
    从 SummaryAgent 的消息中提取 final_suggestion 字段
    输入格式示例：
    {
        "role": "SummaryAgent",
        "content": "{\"agent\": \"SummaryAgent\", \"conflicts\": \"...\", \"final_suggestion\": \"...\"}",
        "message_type": "Summary with final suggestion"
    }
    """
    try:
        # 解析 JSON 字符串
        content_json = json.loads(summary_json_str)

        print("\n\n=============== content_json ===============\n\n", content_json)
        
        # 提取 final_suggestion
        if "final_suggestion" in content_json:
            return content_json["final_suggestion"]
        else:
            print("未找到 final_suggestion 字段")
            return ""
            
    except json.JSONDecodeError as e:
        print(f"解析 JSON 失败: {e}")
        return ""
    except Exception as e:
        print(f"提取 final_suggestion 时发生错误: {e}")
        return ""


class UsabilityAction(Action):
    PROMPT_TEMPLATE: str = """
    你是一名城市设计评估 Agent。请根据提供的量化指标和总平面图，从"可达性（Usability）"角度对街区空间进行分析，并完成以下任务：
    
    【任务内容】
    请根据量化指标和图面中可识别的视觉要素（如建筑轮廓、道路分布、开口位置、铺装符号等），对以下四项评估内容分别打分（0–10 分）

    【量化指标】
    1. 建筑密度：{building_density}
    2. 容积率：{calculated_far}

    【评估内容】
    1. 入口布点是否合理：通过建筑形态判断主入口是否面向主干路或交叉口，是否存在多个分散布点；
    2. 街区内路网是否连通：是否存在内部支路形成通达网络、是否有死胡同等盲点；
    3. 是否存在清晰的视线廊道：是否可观察到穿越街区的直线开敞空间，例如道路、绿带或广场通道；
    4. 地面铺装是否具有导向性和连续性：主步行流线上是否存在明显导向铺装、色带、无障碍坡道等设计。

    【评分标准】
    0–3 分：严重不足或缺失
    4–6 分：基本具备但存在明显问题
    7–8 分：良好，有少量可优化点
    9–10 分：优异，几乎无可改进空间

    【输出要求】
    [Usability-1] 入口布点得分：X /10 
    依据：简述你从图面中观察到的依据（100字以内）；
    建议（如得分低于7分）：请提出一条针对性的可视化设计建议（例如增加入口、调整铺装方向等，200字以内）    

    【输出JSON格式】
    {{
        "agent": "UsabilityAgent",
        "rating_score": 0-10,
        "reason": "简述你从图面中观察到的依据（100字以内）",
        "suggestion": "请提出一条针对性的可视化设计建议（例如增加入口、调整铺装方向等，200字以内）"
    }}
    
    请以 JSON 格式返回你的反馈，不要使用 Markdown 格式或任何其他文本。
    """
    name: str = "UsabilityAction"

    async def run(self, content: str, image_base64: str, calculated_far: float = 0.0, building_density: float = 0.0):
        # print("\n\n=============== UsabilityAction run content ===============\n\n", content)
        # raise
        prompt = self.PROMPT_TEMPLATE.format(content=content, calculated_far=calculated_far, building_density=building_density)
        # print("\n\n=============== UsabilityAction run prompt ===============\n\n", prompt)
        # raise
        rsp = await self._aask(prompt=prompt, system_msgs=None, images=[image_base64])
        return rsp


class UsabilityAgent(Role):
    name: str = "UsabilityAgent"
    profile: str = "UsabilityAgent"

    def __init__(self, image_base64: str = "", calculated_far: float = 0.0, building_density: float = 0.0, **kwargs):
        super().__init__(**kwargs)
        self.image_base64 = image_base64
        self.calculated_far = calculated_far
        self.building_density = building_density
        self._watch([UserRequirement, GenImageAction])
        self.set_actions([UsabilityAction])
        self.last_msg = None

        execution_logger.log_action(
            agent=self.name,
            action="Initialize",
            description="UsabilityAgent initialized with UserRequirement and GenImageAction",
            status="success"
        )

    async def _act(self) -> Message:
        execution_logger.log_action(
            agent=self.name,
            action="StartAction",
            description=f"Starting {self.rc.todo.name}",
            status="in_progress"
        )

        todo = self.rc.todo
        msg = self.get_memories(k=1)[0]  # find the most recent messages
        
        if msg.role == "GenImageAgent":
            self.image_base64 = msg.content
            execution_logger.log_action(
                agent=self.name,
                action="UpdateImage",
                description="Updated image_base64 from GenImageAgent message",
                received_message={
                    "role": msg.role,
                    "content_length": len(msg.content),
                    "image_info": "New image received from GenImageAgent"
                },
                status="success"
            )

        execution_logger.log_action(
            agent=self.name,
            action="ProcessMessage",
            description="Processing current message",
            received_message={
                "role": msg.role,
                "content": msg.content[:100] + "...",
                "message_type": "Initial request" if msg.role == "user" else "Generated image"
            },
            status="in_progress"
        )

        code_text = await todo.run(msg.content, self.image_base64, self.calculated_far, self.building_density)
        
        # 解析评估结果
        try:
            evaluation_result = json.loads(code_text)
            execution_logger.log_action(
                agent=self.name,
                action="GenerateResponse",
                description=f"Generated evaluation response",
                additional_data={
                    "evaluation": {
                        "agent": evaluation_result.get("agent"),
                        "rating_score": evaluation_result.get("rating_score"),
                        "reason": evaluation_result.get("reason"),
                        "suggestion": evaluation_result.get("suggestion")
                    }
                },
                status="success"
            )
        except json.JSONDecodeError:
            execution_logger.log_action(
                agent=self.name,
                action="GenerateResponse",
                description=f"Generated response for {type(todo)}",
                status="success"
            )

        msg = Message(content=code_text, role=self.profile, cause_by=type(todo), send_to="SummaryAgent")
        self.publish_message(msg)
        
        execution_logger.log_action(
            agent=self.name,
            action="SendMessage",
            description="Sending evaluation to SummaryAgent",
            sent_message={
                "role": self.profile,
                "content": code_text,
                "send_to": "SummaryAgent",
                "message_type": "Evaluation result"
            },
            status="success"
        )

        self.last_msg = msg
        return msg


class VitalityAction(Action):
    PROMPT_TEMPLATE: str = """
    你是一名城市设计评估 Agent。请根据提供的量化指标和总平面图，从"空间活力（Vitality）"角度对街区空间进行分析，并完成以下任务：    

    【任务内容】
    请根据量化指标和图面中的视觉要素，从图面中识别以下视觉特征（建筑开窗/出入口、口袋广场、绿地符号、景观设施等），对以下五项评估内容分别打分（0–10 分）。

    【量化指标】
    1. 建筑密度：{building_density}
    2. 容积率：{calculated_far}

    【评估内容】
    1. 是否存在丰富的首层活跃界面：建筑临街部分是否开敞、有门窗、廊道等元素；
    2. 是否设置了适当的建筑退让带：建筑轮廓是否与街道之间保留一定留白，用于绿化或半室外活动；
    3. 是否存在"点-线-面"型的公共空间网络：是否能看到多个开敞空间节点，是否被步行通道连接；
    4. 是否具备景观多样性：是否出现乔木、灌木、水体、地形起伏等景观要素；
    5. 是否存在 ≥1 处停留节点：是否可以观察到供市民停留的广场或口袋公园。

    【评分标准】
    0–3 分：严重不足或缺失
    4–6 分：基本具备但存在明显问题
    7–8 分：良好，有少量可优化点
    9–10 分：优异，几乎无可改进空间

    【输出要求】
    [Vitality-1] 入口布点得分：X /10 
    依据：简述你从图面中观察到的依据（100字以内）；
    建议（如得分低于7分）：请提出一条针对性的可视化设计建议（如增设节点、增加遮荫树等，200字以内）    

    【输出JSON格式】
    {{
        "agent": "VitalityAgent",
        "rating_score": 0-10,
        "reason": "简述你从图面中观察到的依据（100字以内）",
        "suggestion": "请提出一条针对性的可视化设计建议（如增设节点、增加遮荫树等，200字以内）"
    }}
    
    请以 JSON 格式返回你的反馈，不要使用 Markdown 格式或任何其他文本。
    """
    name: str = "VitalityAction"

    async def run(self, content: str, image_base64: str, calculated_far: float = 0.0, building_density: float = 0.0):
        prompt = self.PROMPT_TEMPLATE.format(content=content, calculated_far=calculated_far, building_density=building_density)
        rsp = await self._aask(prompt=prompt, system_msgs=None, images=[image_base64])
        # print("\n\n=============== VitalityAction rsp ===============\n\n", rsp)
        return rsp


class VitalityAgent(Role):
    name: str = "VitalityAgent"
    profile: str = "VitalityAgent"

    def __init__(self, image_base64: str = "", calculated_far: float = 0.0, building_density: float = 0.0, **kwargs):
        super().__init__(**kwargs)
        self.image_base64 = image_base64
        self.calculated_far = calculated_far
        self.building_density = building_density
        self._watch([UserRequirement, GenImageAction])
        self.set_actions([VitalityAction])
        self.last_msg = None

        execution_logger.log_action(
            agent=self.name,
            action="Initialize",
            description="VitalityAgent initialized with UserRequirement and GenImageAction",
            status="success"
        )

    async def _act(self) -> Message:
        execution_logger.log_action(
            agent=self.name,
            action="StartAction",
            description=f"Starting {self.rc.todo.name}",
            status="in_progress"
        )

        todo = self.rc.todo
        msg = self.get_memories(k=1)[0]  # find the most recent messages

        if msg.role == "GenImageAgent":
            self.image_base64 = msg.content
            execution_logger.log_action(
                agent=self.name,
                action="UpdateImage",
                description="Updated image_base64 from GenImageAgent message",
                received_message={
                    "role": msg.role,
                    "content_length": len(msg.content),
                    "image_info": "New image received from GenImageAgent"
                },
                status="success"
            )

        execution_logger.log_action(
            agent=self.name,
            action="ProcessMessage",
            description="Processing current message",
            received_message={
                "role": msg.role,
                "content": msg.content[:100] + "...",
                "message_type": "Initial request" if msg.role == "user" else "Generated image"
            },
            status="in_progress"
        )

        code_text = await todo.run(msg.content, self.image_base64, self.calculated_far, self.building_density)
        
        # 解析评估结果
        try:
            evaluation_result = json.loads(code_text)
            execution_logger.log_action(
                agent=self.name,
                action="GenerateResponse",
                description=f"Generated evaluation response",
                additional_data={
                    "evaluation": {
                        "agent": evaluation_result.get("agent"),
                        "rating_score": evaluation_result.get("rating_score"),
                        "reason": evaluation_result.get("reason"),
                        "suggestion": evaluation_result.get("suggestion")
                    }
                },
                status="success"
            )
        except json.JSONDecodeError:
            execution_logger.log_action(
                agent=self.name,
                action="GenerateResponse",
                description=f"Generated response for {type(todo)}",
                status="success"
            )

        msg = Message(content=code_text, role=self.profile, cause_by=type(todo), send_to="SummaryAgent")
        self.publish_message(msg)
        
        execution_logger.log_action(
            agent=self.name,
            action="SendMessage",
            description="Sending evaluation to SummaryAgent",
            sent_message={
                "role": self.profile,
                "content": code_text,
                "send_to": "SummaryAgent",
                "message_type": "Evaluation result"
            },
            status="success"
        )

        self.last_msg = msg
        return msg


class SafetyAction(Action):
    PROMPT_TEMPLATE: str = """
    你是一名城市设计评估 Agent。请根据提供的量化指标和总平面图中建筑布局、街道走向、绿化分布等内容，从"安全性（Safety）"角度对街区空间进行分析，并完成以下任务：

    【任务内容】
    请根据量化指标和图面中的视觉要素，从图面中识别以下视觉特征（建筑布置、街角空间、绿化隔离带、树阵等要素），对以下四项评估内容分别打分（0–10 分）。

    【量化指标】
    1. 建筑密度：{building_density}
    2. 容积率：{calculated_far}

    【评估内容】
    1. 建筑布局安全性：是否避免形成深窄的死角空间，例如内向的U形/L形封闭区域；
    2. 街角/折线处的可视性与敞开性：转角处是否设有小广场或退界空间；
    3. 公共空间与车行道的隔离程度：是否通过绿化、台地、围栏等设置缓冲带；
    4. 遮荫覆盖与气候舒适性：人行道、广场等空间是否存在连续树阵或其他遮荫措施。

    【评分标准】
    0–3 分：严重不足或缺失
    4–6 分：基本具备但存在明显问题
    7–8 分：良好，有少量可优化点
    9–10 分：优异，几乎无可改进空间

    【输出要求】
    [Vitality-1] 入口布点得分：X /10 
    依据：简述你从图面中观察到的依据（100字以内）；
    建议（如得分低于7分）：请提出一条针对性的可视化设计建议（如种植补充、连廊设置等，200字以内）    

    【输出JSON格式】
    {{
        "agent": "SafetyAgent",
        "rating_score": 0-10,
        "reason": "简述你从图面中观察到的依据（100字以内）",
        "suggestion": "请提出一条针对性的可视化设计建议（如种植补充、连廊设置等，200字以内）"
    }}
    
    请以 JSON 格式返回你的反馈，不要使用 Markdown 格式或任何其他文本。
    """
    name: str = "SafetyAction"

    async def run(self, content: str, image_base64: str, calculated_far: float = 0.0, building_density: float = 0.0):
        prompt = self.PROMPT_TEMPLATE.format(content=content, calculated_far=calculated_far, building_density=building_density)
        rsp = await self._aask(prompt=prompt, system_msgs=None, images=[image_base64])
        return rsp


class SafetyAgent(Role):
    name: str = "SafetyAgent"
    profile: str = "SafetyAgent"

    def __init__(self, image_base64: str = "", calculated_far: float = 0.0, building_density: float = 0.0, **kwargs):
        super().__init__(**kwargs)
        self.image_base64 = image_base64
        self.calculated_far = calculated_far
        self.building_density = building_density
        self._watch([UserRequirement, GenImageAction])
        self.set_actions([SafetyAction])
        self.last_msg = None

        execution_logger.log_action(
            agent=self.name,
            action="Initialize",
            description="SafetyAgent initialized with UserRequirement and GenImageAction",
            status="success"
        )

    async def _act(self) -> Message:
        execution_logger.log_action(
            agent=self.name,
            action="StartAction",
            description=f"Starting {self.rc.todo.name}",
            status="in_progress"
        )

        todo = self.rc.todo
        msg = self.get_memories(k=1)[0]  # find the most recent messages

        # 检查消息来源和内容
        if msg.role == "GenImageAgent":
            self.image_base64 = msg.content
            execution_logger.log_action(
                agent=self.name,
                action="UpdateImage",
                description="Updated image_base64 from GenImageAgent message",
                received_message={
                    "role": msg.role,
                    "content_length": len(msg.content),
                    "image_info": "New image received from GenImageAgent"
                },
                status="success"
            )

        execution_logger.log_action(
            agent=self.name,
            action="ProcessMessage",
            description="Processing current message",
            received_message={
                "role": msg.role,
                "content": msg.content[:100] + "...",
                "message_type": "Initial request" if msg.role == "user" else "Generated image",
                "image_available": bool(self.image_base64) # check
            },
            status="in_progress"
        )

        code_text = await todo.run(msg.content, self.image_base64, self.calculated_far, self.building_density)
        
        # 解析评估结果
        try:
            evaluation_result = json.loads(code_text)
            execution_logger.log_action(
                agent=self.name,
                action="GenerateResponse",
                description=f"Generated evaluation response",
                additional_data={
                    "evaluation": {
                        "agent": evaluation_result.get("agent"),
                        "rating_score": evaluation_result.get("rating_score"),
                        "reason": evaluation_result.get("reason"),
                        "suggestion": evaluation_result.get("suggestion")
                    }
                },
                status="success"
            )
        except json.JSONDecodeError:
            execution_logger.log_action(
                agent=self.name,
                action="GenerateResponse",
                description=f"Generated response for {type(todo)}",
                status="success"
            )

        msg = Message(content=code_text, role=self.profile, cause_by=type(todo), send_to="SummaryAgent")
        self.publish_message(msg)
        
        execution_logger.log_action(
            agent=self.name,
            action="SendMessage",
            description="Sending evaluation to SummaryAgent",
            sent_message={
                "role": self.profile,
                "content": code_text,
                "send_to": "SummaryAgent",
                "message_type": "Evaluation result"
            },
            status="success"
        )

        self.last_msg = msg
        return msg


class UsabilityTranslatorAction(Action):
    PROMPT_TEMPLATE: str = """
    You are a usability translator. You will receive a usability evaluation from UsabilityAgent, VitalityAgent, and SafetyAgent.
    Please translate the evaluation into a unified format that can be used by the SummaryAgent.
    """
    name: str = "UsabilityTranslatorAction"


class UsabilityTranslatorAgent(Role):
    name: str = "UsabilityTranslatorAgent"
    profile: str = "UsabilityTranslatorAgent"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_actions([UsabilityTranslatorAction])


class VitalityTranslatorAction(Action):
    PROMPT_TEMPLATE: str = """
    You are a vitality translator. You will receive a vitality evaluation from UsabilityAgent, VitalityAgent, and SafetyAgent.
    Please translate the evaluation into a unified format that can be used by the SummaryAgent.
    """
    name: str = "VitalityTranslatorAction"


class VitalityTranslatorAgent(Role):
    name: str = "VitalityTranslatorAgent"
    profile: str = "VitalityTranslatorAgent"
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_actions([VitalityTranslatorAction])


class SafetyTranslatorAction(Action):
    PROMPT_TEMPLATE: str = """
    You are a safety translator. You will receive a safety evaluation from UsabilityAgent, VitalityAgent, and SafetyAgent.
    Please translate the evaluation into a unified format that can be used by the SummaryAgent.
    """
    name: str = "SafetyTranslatorAction"


class SafetyTranslatorAgent(Role):
    name: str = "SafetyTranslatorAgent"
    profile: str = "SafetyTranslatorAgent"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_actions([SafetyTranslatorAction])


class SummaryAction(Action):
    PROMPT_TEMPLATE: str = """
    You are a summary expert. You will receive evaluation results, which will be 
    a JSON array containing the evaluations from UsabilityAgent, VitalityAgent, 
    and SafetyAgent:

    {evaluations}

    Your task is to:
    1. Extract the 'suggestion' field from each agent's evaluation
    2. Analyze these suggestions to identify any conflicts or contradictions between them
    3. Provide a unified final suggestion that addresses all concerns

    IMPORTANT: You must return ONLY ONE JSON object in the following format:
    {{
        "agent": "SummaryAgent",
        "conflicts": "Describe any conflicts or contradictions between the three agents' suggestions. If there are no conflicts, state that the suggestions are complementary. (no more than 300 characters)",
        "final_suggestion": "A unified final improvement suggestion that addresses all concerns from the three agents. (no more than 300 characters)"
    }}

    DO NOT return an array of evaluations. DO NOT include any other text or markdown formatting.
    Your response must be a single JSON object that follows the exact format above.
    """
    name: str = "SummaryAction"

    async def run(self, content: str = "", save_path: str = ""):
        # 确保输入是有效的JSON
        try:
            evaluations = json.loads(content)

            print("\n\n=============== SummaryAction evaluations ===============\n\n", evaluations)

            # 提取每个 agent 的 suggestion
            simplified_evaluations = []
            for eval in evaluations:
                if isinstance(eval, dict) and "suggestion" in eval:
                    simplified_evaluations.append({
                        "agent": eval.get("agent", "Unknown"),
                        "suggestion": eval.get("suggestion", "")
                    })

            print("\n\n=============== SummaryAction simplified_evaluations ===============\n\n", simplified_evaluations)

            # 验证评估结果
            if not isinstance(simplified_evaluations, list) or len(simplified_evaluations) < 3:
                return json.dumps({
                    "agent": "SummaryAgent",
                    "summary_error": f"Invalid evaluations format. Expected list of 3 evaluations, got {type(simplified_evaluations)}"
                })

            # 将评估结果格式化为易读的字符串
            evaluations_str = "\n".join([
                f"- {eval['agent']}: {eval['suggestion']}"
                for eval in simplified_evaluations
            ])

            prompt = self.PROMPT_TEMPLATE.format(evaluations=evaluations_str)


            print("\n\n=============== SummaryAction prompt ===============\n\n", prompt)

            rsp = await self._aask(prompt=prompt)

            print("\n\n=============== SummaryAction rsp ===============\n\n", rsp)
            
            # 验证响应格式
            try:
                summary = json.loads(rsp)
                
                # 确保返回的是单个对象而不是数组
                if isinstance(summary, list):
                    if len(summary) > 0 and isinstance(summary[0], dict):
                        summary = summary[0]
                    else:
                        return json.dumps({
                            "agent": "SummaryAgent",
                            "summary_error": "Invalid response format: received array instead of object"
                        })

                print("\n\n=============== SummaryAction summary ===============\n\n", summary)

                # 验证返回的对象格式是否正确
                if not isinstance(summary, dict) or "agent" not in summary or "conflicts" not in summary or "final_suggestion" not in summary:
                    return json.dumps({
                        "agent": "SummaryAgent",
                        "summary_error": "Invalid summary format: missing required fields"
                    })

                return json.dumps(summary)
            except json.JSONDecodeError:
                return json.dumps({
                    "agent": "SummaryAgent",
                    "summary_error": "Failed to generate valid JSON summary"
                })
        except json.JSONDecodeError as e:
            return json.dumps({
                "agent": "SummaryAgent",
                "summary_error": f"Failed to parse evaluations: {str(e)}"
            })


class SummaryAgent(Role):
    name: str = "SummaryAgent"
    profile: str = "SummaryAgent"

    def __init__(self, suggestions_dir: str = "", **kwargs):
        super().__init__(**kwargs)
        self.suggestions_dir = suggestions_dir
        self.current_round = 1
        self._watch([UsabilityAction, VitalityAction, SafetyAction])
        self.set_actions([SummaryAction])
        self.last_msg = None
        self.evaluations = []  # 存储所有评估结果

        execution_logger.log_action(
            agent=self.name,
            action="Initialize",
            description="SummaryAgent initialized with UsabilityAction, VitalityAction, and SafetyAction",
            status="success"
        )

    async def _act(self) -> Message:
        execution_logger.log_action(
            agent=self.name,
            action="StartAction",
            description=f"Starting {self.rc.todo.name} for round {self.current_round}",
            status="in_progress"
        )

        todo = self.rc.todo
        memories = self.get_memories(k=3)  # 获取最近3条消息，确保获取所有评估结果

        # 收集所有评估结果
        for msg in memories:
            if msg.role in ["UsabilityAgent", "VitalityAgent", "SafetyAgent"]:
                try:
                    evaluation = json.loads(msg.content)
                    self.evaluations.append(evaluation)
                    execution_logger.log_action(
                        agent=self.name,
                        action="CollectEvaluation",
                        description=f"Collected evaluation from {msg.role}",
                        received_message={
                            "role": msg.role,
                            "content": evaluation,
                            "message_type": "Evaluation result"
                        },
                        status="success"
                    )
                except json.JSONDecodeError as e:
                    execution_logger.log_action(
                        agent=self.name,
                        action="CollectEvaluation",
                        description=f"Failed to parse evaluation from {msg.role}",
                        received_message={
                            "role": msg.role,
                            "content": msg.content[:100] + "...",
                            "error": str(e)
                        },
                        status="error"
                    )

        # 检查是否收集到所有评估结果
        if len(self.evaluations) < 3:
            error_msg = f"Missing evaluations. Expected 3, got {len(self.evaluations)}"
            execution_logger.log_action(
                agent=self.name,
                action="CheckEvaluations",
                description=error_msg,
                status="error"
            )
            return Message(
                content=json.dumps({
                    "agent": "SummaryAgent",
                    "summary_error": error_msg
                }),
                role=self.profile,
                cause_by=type(todo)
            )

        # 为当前轮次创建建议文件路径
        current_suggestion_path = os.path.join(self.suggestions_dir, f"round_{self.current_round}.txt")
        

        print("\n\n=============== SummaryAction self.evaluations ===============\n\n", self.evaluations)

        print("\n\n=============== SummaryAction json.dumps(self.evaluations, ensure_ascii=False) ===============\n\n", json.dumps(self.evaluations, ensure_ascii=False))
        # raise

        # 生成总结
        code_text = await todo.run(
            content=json.dumps(self.evaluations, ensure_ascii=False),
            # evaluation_str=json.dumps(self.evaluations, ensure_ascii=False),
            save_path=current_suggestion_path
        )

        # raise

        print("\n\n=============== SummaryAction code_text ===============\n\n", code_text)


        # 解析生成的总结
        try:
            summary_result = json.loads(code_text)
            print("\n\n=============== SummaryAction summary_result ===============\n\n", summary_result)
            # raise
            # 检查 summary_result 的类型
            if isinstance(summary_result, list):
                # 如果是列表，取第一个元素
                summary_result = summary_result[0] if summary_result else {}
            
            # 确保 summary_result 是字典类型
            if not isinstance(summary_result, dict):
                raise ValueError(f"Unexpected summary result type: {type(summary_result)}")
                
            execution_logger.log_action(
                agent=self.name,
                action="GenerateSummary",
                description="Generated summary of all evaluations",
                additional_data={
                    "summary": {
                        "agent": summary_result.get("agent", "SummaryAgent"),
                        "conflicts": summary_result.get("conflicts", ""),
                        "final_suggestion": summary_result.get("final_suggestion", "")
                    }
                },
                status="success"
            )
        except (json.JSONDecodeError, ValueError, IndexError) as e:
            error_msg = f"Failed to process summary result: {str(e)}"
            execution_logger.log_action(
                agent=self.name,
                action="GenerateSummary",
                description=error_msg,
                additional_data={"raw_response": code_text},
                status="error"
            )
            summary_result = {
                "agent": "SummaryAgent",
                "summary_error": error_msg
            }
            code_text = json.dumps(summary_result)

        summary_msg = Message(content=code_text, role=self.profile, cause_by=type(todo), send_to="GenImageAgent")
        self.publish_message(summary_msg)
        
        execution_logger.log_action(
            agent=self.name,
            action="SendMessage",
            description="Sending summary to GenImageAgent",
            sent_message={
                "role": self.profile,
                "content": code_text,
                "send_to": "GenImageAgent",
                "message_type": "Summary with final suggestion"
            },
            status="success"
        )

        # 保存结果
        with open(current_suggestion_path, "w", encoding='utf-8') as f:
            f.write(summary_msg.content)
            
        execution_logger.log_action(
            agent=self.name,
            action="SaveResult",
            description="Saved summary result to file",
            additional_data={"save_path": current_suggestion_path},
            status="success"
        )

        self.current_round += 1
        self.last_msg = summary_msg
        return summary_msg


class GenImageAction(Action):
    PROMPT_TEMPLATE: str = """
    You are an urban design expert. You will receive a image in base64 format, a suggestion from SummaryAgent, and a layout image in base64 format.
    Please use call_img2img_api function to generate a new image based on them.
    """
    name: str = "GenImageAction"

    async def run(self, content: str, image_base64: str, layout_base64: str, gen_image_path: str):
        
        webui_server_url = 'http://127.0.0.1:7860'
        os.makedirs(gen_image_path, exist_ok=True)

        random_seed = random.randint(1,1000000)

        prompt_i2i = content
        negative_prompt_i2i = ""
        # print("\n\n=============== GenImageAction prompt_i2i ===============\n\n", prompt_i2i)
        # raise

        # 第一次的图片、后面的图片？

        payload_i2i = i2i_controlnet_payload(prompt_i2i, negative_prompt_i2i, image_base64, layout_base64, random_seed, max_size=256)    
        # print("\n\n=============== GenImageAction payload_i2i ===============\n\n", payload_i2i)

        response = call_img2img_api(webui_server_url, **payload_i2i)

        for index, image in enumerate(response.get('images')):
            save_path = os.path.join(gen_image_path, f'img2img-{timestamp()}-{index}.png')
            decode_and_save_base64(image, save_path)

        # print("\n\n=============== GenImageAction response ===============\n\n", response)
        return response
    
    
class GenImageAgent(Role):
    name: str = "GenImageAgent"
    profile: str = "GenImageAgent"

    def __init__(self, image_base64: str = "", layout_base64: str = "", gen_image_path: str = "", max_rounds: int = 3, **kwargs):
        super().__init__(**kwargs)
        self.image_base64 = image_base64
        self.layout_base64 = layout_base64
        self.gen_image_path = gen_image_path
        self.max_rounds = max_rounds
        self.current_round = 1  
        self._watch([SummaryAction])
        self.set_actions([GenImageAction])
        self.last_msg = None
        self.last_image_base64 = ""  
        self.last_image_path = ""    

        execution_logger.log_action(
            agent=self.name,
            action="Initialize",
            description=f"GenImageAgent initialized with max_rounds={max_rounds}",
            status="success"
        )

    async def _act(self) -> Message:
        execution_logger.log_action(
            agent=self.name,
            action="StartAction",
            description=f"Starting round {self.current_round}/{self.max_rounds}",
            status="in_progress"
        )

        todo = self.rc.todo
        msg = self.get_memories(k=1)[0]

        execution_logger.log_action(
            agent=self.name,
            action="ProcessMessage",
            description="Processing message from SummaryAgent",
            received_message={
                "role": msg.role,
                "content": msg.content,
                "message_type": "Summary with final suggestion"
            },
            status="in_progress"
        )

        final_suggestion = extract_final_suggestion(msg.content)
        execution_logger.log_action(
            agent=self.name,
            action="ExtractSuggestion",
            description="Extracted final suggestion",
            additional_data={"final_suggestion": final_suggestion},
            status="success"
        )

        gen_image = await todo.run(content=final_suggestion, image_base64=self.image_base64, layout_base64=self.layout_base64, gen_image_path=self.gen_image_path)

        # 记录生成的图片信息
        if isinstance(gen_image, dict) and 'images' in gen_image:
            new_image_base64 = gen_image['images'][0]
            image_info = {
                "image_count": len(gen_image['images']),
                "image_length": len(new_image_base64),
                "save_path": self.gen_image_path
            }
        else:
            new_image_base64 = gen_image
            image_info = {
                "image_length": len(new_image_base64),
                "save_path": self.gen_image_path
            }

        execution_logger.log_action(
            agent=self.name,
            action="GenerateImage",
            description="Generated new image",
            additional_data={"image_info": image_info},
            status="success"
        )

        gen_msg = Message(content=new_image_base64, role=self.profile, cause_by=type(todo), send_to=(UsabilityAgent, VitalityAgent, SafetyAgent))
        self.publish_message(gen_msg)

        execution_logger.log_action(
            agent=self.name,
            action="SendMessage",
            description="Sending generated image to evaluation agents",
            sent_message={
                "role": self.profile,
                "content_length": len(new_image_base64),
                "send_to": ["UsabilityAgent", "VitalityAgent", "SafetyAgent"],
                "message_type": "Generated image",
                "image_info": image_info
            },
            status="success"
        )

        self.current_round += 1
        if self.current_round > self.max_rounds:
            execution_logger.log_action(
                agent=self.name,
                action="Terminate",
                description="Maximum rounds reached, sending termination message",
                status="success"
            )
            gen_msg = Message(content="TERMINATE", role=self.profile, cause_by=type(todo), send_to=())
            self.publish_message(gen_msg)
            return gen_msg
        
        self.last_msg = gen_msg
        self.last_image_base64 = new_image_base64
        self.last_image_path = self.gen_image_path
        return gen_msg


def render_with_blender(obj_paths, output_image, blender_path="D:/aaa/blender/blender-3.0.0-windows-x64/blender-3.0.0-windows-x64/blender.exe"):
    """
    通过子进程调用Blender进行渲染
    Args:
        obj_paths (list): OBJ文件路径列表
        output_image (str): 输出图片路径
        blender_path (str): Blender可执行文件路径
    """
    import subprocess
    import tempfile
    import os

    # 路径全部用正斜杠，防止转义问题
    current_dir = os.path.abspath(os.path.dirname(__file__)).replace('\\', '/')
    obj_paths = [p.replace('\\', '/') for p in obj_paths]
    output_image = output_image.replace('\\', '/')

    # 创建临时Python脚本，用于调用Blender
    script_content = f'''
import bpy
import os
import sys

print("=== Blender脚本开始执行 ===")
print("当前工作目录:", os.getcwd())

# 添加当前目录到Python路径
sys.path.append(r"{current_dir}")
print("添加路径到sys.path:", r"{current_dir}")

try:
    from scripts.render_obj_blender import render_multiple_objs
    print("✅ 成功导入render_multiple_objs")
except Exception as e:
    print("❌ 导入render_multiple_objs失败:", e)
    import traceback
    traceback.print_exc()
    raise

obj_paths = {obj_paths}
output_image = r"{output_image}"

print("参数设置:")
print("  - obj_paths:", obj_paths)
print("  - output_image:", output_image)

for obj_path in obj_paths:
    if not os.path.exists(obj_path):
        print("❌ 错误: 输入文件不存在:", obj_path)
        raise Exception("输入文件不存在: " + obj_path)
    else:
        print("✅ 文件存在:", obj_path)

output_dir = os.path.dirname(output_image)
if output_dir and not os.path.exists(output_dir):
    os.makedirs(output_dir)
    print("✅ 创建输出目录:", output_dir)

print("=== 开始渲染 ===")
print("输入文件:")
for i, obj_path in enumerate(obj_paths):
    print(f"  {{i+1}}. {{obj_path}}")
print("输出文件:", output_image)
print("=" * 30)

try:
    render_multiple_objs(obj_paths, output_image)
    print("✅ 渲染完成")
    if os.path.exists(output_image):
        file_size = os.path.getsize(output_image)
        print("✅ 输出文件已生成:", output_image, f"({{file_size}} 字节)")
    else:
        print("❌ 输出文件未生成:", output_image)
except Exception as e:
    print("❌ 渲染过程中出错:", e)
    import traceback
    traceback.print_exc()
    raise

print("=== Blender脚本执行完成 ===")
'''

    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as f:
        f.write(script_content)
        temp_script_path = f.name

    print(f"📝 临时脚本文件: {temp_script_path}")

    try:
        cmd = [
            blender_path,
            "--background",
            "--python", temp_script_path
        ]
        print(f"🚀 执行Blender命令: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
        print(f"📊 Blender执行结果:")
        print(f"   - 返回码: {result.returncode}")
        print(f"   - 标准输出长度: {len(result.stdout)}")
        print(f"   - 错误输出长度: {len(result.stderr)}")
        if result.returncode == 0:
            print("✅ Blender渲染成功")
            if result.stdout:
                print("📄 Blender输出:")
                print(result.stdout)
            if result.stderr:
                print("⚠️ Blender警告/错误:")
                print(result.stderr)
        else:
            print("❌ Blender渲染失败")
            if result.stderr:
                print("📄 Blender错误:")
                print(result.stderr)
            if result.stdout:
                print("📄 Blender输出:")
                print(result.stdout)
            raise Exception("Blender渲染失败")
        if os.path.exists(output_image):
            file_size = os.path.getsize(output_image)
            print(f"✅ 最终检查: 输出文件存在 {output_image} ({file_size} 字节)")
        else:
            print(f"❌ 最终检查: 输出文件不存在 {output_image}")
    finally:
        if os.path.exists(temp_script_path):
            print("🗑️ 清理临时脚本文件")
            os.unlink(temp_script_path)


async def main(
        description: str = "",
        init_image_path: str = "",
        layout_path: str = "",
        suggestions_dir: str = "",
        gen_image_path: str = "",
        max_rounds: int = 2,

        calculated_far: float = 0.0,
        building_density: float = 0.0,
):
    # 读取并转换图片

    img = cv2.imread(init_image_path)
    width, height = img.shape[:2]
    new_width, new_height = width // 4, height // 4

    init_image_base64 = encode_image_resize(init_image_path, new_width=new_width, new_height=new_height)
    layout_base64 = encode_image_resize(layout_path, new_width=new_width, new_height=new_height)

    logger.info(f"Description: {description}")
    logger.info(f"Image loaded from: {init_image_path}")
    logger.info(f"Layout loaded from: {layout_path}")
    logger.info(f"Results will be saved to: {suggestions_dir}")
    logger.info(f"Gen image will be saved to: {gen_image_path}")
    logger.info(f"Maximum rounds: {max_rounds}")

    # 记录初始状态
    execution_logger.log_action(
        agent="System",
        action="Initialize",
        description="Starting urban design evaluation process",
        additional_data={
            "description": description,
            "init_image_path": init_image_path,
            "layout_path": layout_path,
            "max_rounds": max_rounds
        },
        status="success"
    )

    context = Context(config_file="config/config2.yaml")
    env = Environment(context=context)

    usability_agent = UsabilityAgent(image_base64=init_image_base64, calculated_far=calculated_far, building_density=building_density)
    vitality_agent = VitalityAgent(image_base64=init_image_base64, calculated_far=calculated_far, building_density=building_density)
    safety_agent = SafetyAgent(image_base64=init_image_base64, calculated_far=calculated_far, building_density=building_density)
    summary_agent = SummaryAgent(suggestions_dir=suggestions_dir)
    gen_image_agent = GenImageAgent(
        image_base64=init_image_base64,
        layout_base64=layout_base64,
        gen_image_path=gen_image_path,
        max_rounds=max_rounds,
    )

    env.add_roles([usability_agent, vitality_agent, safety_agent, summary_agent, gen_image_agent])
    logger.info("All agents added to environment")

    content = {"description": description}
    content_json = json.dumps(content)

    env.publish_message(
        Message(
            content=content_json, send_to=(usability_agent, vitality_agent, safety_agent), sent_from=UserRequirement
        )
    )

    logger.info("Environment starting to run...")
    run_count = 0
    history = []
    while not env.is_idle:
        run_count += 1
        logger.info(f"Environment running iteration #{run_count}")
        await env.run()

        if gen_image_agent.current_round > max_rounds:
            logger.info("Maximum rounds reached, stopping environment")
            break

    logger.info(f"Environment finished, total iterations: {run_count}")
    
    logger.info("Getting environment state")
    logger.debug(f"Environment state: {env}")
    
    # 循环外保存
    with open("E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace/urban_design/process_history.json", "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
        logger.info("Process history saved to file")

    return history


class DynamicUrbanDesignController:
    """动态城市设计控制器 - 集成增强版处理器、Blender渲染和Diffusion生成"""
    
    def __init__(self, 
                 shp_path: str,
                 rpk_path: str,
                 output_dir: str,
                 blender_path: str = "D:/aaa/blender/blender-3.0.0-windows-x64/blender-3.0.0-windows-x64/blender.exe",
                 webui_server_url: str = 'http://127.0.0.1:7860'):
        """
        初始化动态城市设计控制器
        
        Args:
            shp_path (str): SHP文件路径
            rpk_path (str): RPK文件路径
            output_dir (str): 输出目录
            blender_path (str): Blender可执行文件路径
            webui_server_url (str): WebUI服务器URL
        """
        self.shp_path = shp_path
        self.rpk_path = rpk_path
        self.output_dir = output_dir
        self.blender_path = blender_path
        self.webui_server_url = webui_server_url
        
        # 创建增强版CityEngine处理器
        self.ce_processor = EnhancedCityEngineProcessor()
        
        # 当前状态
        self.current_metrics = {}
        self.current_obj_path = ""
        self.current_layout_path = ""
        self.current_rendered_image_path = ""
        self.iteration_count = 0
        
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        
        print("✅ 动态城市设计控制器初始化完成")
    
    def generate_initial_model(self, base_attributes: Dict = None) -> Dict:
        """生成初始3D模型"""
        print("🔄 生成初始3D模型...")
        
        if base_attributes is None:
            # 使用默认属性
            base_attributes = {
                'height': 30.0,
                'Mode': 'Visualization',
                'setback_dis': 10.0,
                'street_jiao': 50.0,
                'Far': 8.0,
                'BD_kuandu': 60.0,
                'BD_kaikou': 0.9,
                'gao_per': 0.5,
                'zhong_per': 0.3,
                'di_per': 0.2
            }
        
        # 生成3D模型
        building_metrics = self.ce_processor.process_files(
            self.shp_path, self.rpk_path, self.output_dir, base_attributes
        )
        
        if building_metrics:
            self.current_metrics = building_metrics
            # 查找生成的OBJ文件
            obj_files = [f for f in os.listdir(self.output_dir) if f.endswith('.obj')]
            if obj_files:
                # 优先使用generated.obj，如果没有则使用第一个找到的OBJ文件
                if 'generated.obj' in obj_files:
                    self.current_obj_path = os.path.join(self.output_dir, "generated.obj")
                else:
                    self.current_obj_path = os.path.join(self.output_dir, obj_files[0])
                print(f"✅ 找到OBJ文件: {self.current_obj_path}")
            else:
                print("❌ 未找到任何OBJ文件")
                return {}
            
            print("✅ 初始3D模型生成成功")
            
            # 计算建筑指标 - 优先使用从RPK中获取的中文指标
            building_density = building_metrics.get('building_density', None)  # 这个字段现在包含从RPK获取的数据
            floor_area_ratio = building_metrics.get('floor_area_ratio', None)  # 这个字段现在包含从RPK获取的数据
            total_building_area = building_metrics.get('total_building_area', None)  # 这个字段现在包含从RPK获取的数据
            total_parcel_area = building_metrics.get('total_parcel_area', None)  # 这个字段现在包含从RPK获取的数据
            
            # 更新指标
            building_metrics.update({
                'building_density': building_density,
                'floor_area_ratio': floor_area_ratio,
                'total_building_area': total_building_area,
                'total_parcel_area': total_parcel_area,
            })
            
            print(f"   建筑密度: {building_density}")
            print(f"   容积率: {floor_area_ratio}")
            print(f"   总建筑面积: {total_building_area}")
            print(f"   总用地面积: {total_parcel_area}")
            
            return building_metrics
        else:
            print("❌ 初始3D模型生成失败")
            return {}
    
    def render_layout_with_blender(self, obj_path: str = None, force_new: bool = False) -> str:
        """使用Blender渲染布局图片"""
        if obj_path is None:
            obj_path = self.current_obj_path
        
        if not os.path.exists(obj_path):
            print(f"❌ OBJ文件不存在: {obj_path}")
            return ""
        
        # 如果已经有布局图且不强制重新生成，直接返回
        if not force_new and self.current_layout_path and os.path.exists(self.current_layout_path):
            print(f"✅ 使用现有布局图片: {self.current_layout_path}")
            return self.current_layout_path
        
        print("🔄 使用Blender渲染布局图片...")
        
        # 生成布局图片路径 - 只在第一次生成时使用layout_render_0.png
        if self.iteration_count == 0:
            layout_output_path = os.path.join(self.output_dir, "layout_render_0.png")
        else:
            layout_output_path = os.path.join(self.output_dir, f"layout_render_{self.iteration_count}.png")
        
        # 使用您原来的render_with_blender函数，不传入blender_path参数
        try:
            render_with_blender([obj_path], layout_output_path)
            
            if os.path.exists(layout_output_path):
                self.current_layout_path = layout_output_path
                print(f"✅ 布局图片渲染成功: {layout_output_path}")
                return layout_output_path
            else:
                print("❌ 布局图片渲染失败")
                return ""
        except Exception as e:
            print(f"❌ Blender渲染失败: {e}")
            return ""
    
    def generate_rendered_image(self, 
                               layout_path: str = None,
                               prompt: str = None,
                               negative_prompt: str = None,
                               ip_image_path: str = None) -> str:
        """使用Diffusion生成渲染图片"""
        if layout_path is None:
            layout_path = self.current_layout_path
        
        if not os.path.exists(layout_path):
            print(f"❌ 布局图片不存在: {layout_path}")
            return ""
        
        print("🔄 使用Diffusion生成渲染图片...")
        
        # 默认提示词
        if prompt is None:
            prompt = "block,block scale,outdoor,urban planning,master plan design,architectural site plan,residential area,mixed-use development,square,abundant space,diverse open spaces,children's playground,greening,public parks,trees,bird's-eye view,abundant landscape,square,children's facilities,paving,water features,high detail,vibrant urban environment,3D visualization,top-down view,"
        
        if negative_prompt is None:
            negative_prompt = "ng_deepnegative_v1_75t,(badhandv4:1.2),EasyNegative,(worst quality:2),fence,enclosure,wall,interior design"
        
        # 处理图片
        layout_image_base64 = encode_image(layout_path)
        
        # 设置图片尺寸
        img = cv2.imread(layout_path)
        target_width = img.shape[1] // 2
        target_height = img.shape[0] // 2
        print(f"🎨 设置生成图片尺寸: {target_width}x{target_height}")
        
        # 生成图片
        try:
            if ip_image_path and os.path.exists(ip_image_path):
                # 使用IP-Adapter
                ip_image_base64 = encode_image(ip_image_path)
                payload = t2i_controlnet_payload(
                    height=target_height, 
                    width=target_width,
                    prompt=prompt, 
                    negative_prompt=negative_prompt, 
                    seg_img=layout_image_base64, 
                    ip_img=ip_image_base64, 
                    random_seed=random.randint(1, 1000000)
                )
            else:
                # 不使用IP-Adapter
                payload = t2i_controlnet_payload(
                    height=target_height, 
                    width=target_width,
                    prompt=prompt, 
                    negative_prompt=negative_prompt, 
                    seg_img=layout_image_base64, 
                    random_seed=random.randint(1, 1000000)
                )
            
            # 调用WebUI API
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    print(f"🔄 尝试调用WebUI API (第{attempt + 1}次)")
                    response = call_txt2img_api(self.webui_server_url, **payload)
                    print("✅ WebUI API调用成功")
                    break
                except Exception as e:
                    print(f"❌ WebUI API调用失败 (第{attempt + 1}次): {e}")
                    if attempt < max_retries - 1:
                        print("⏳ 等待5秒后重试...")
                        time.sleep(5)
                    else:
                        print("❌ 所有重试都失败了")
                        return ""
            
            # 保存生成的图片
            rendered_image_path = os.path.join(self.output_dir, f'rendered_image_{self.iteration_count}.png')
            
            for index, image in enumerate(response.get('images')):
                save_path = rendered_image_path if index == 0 else os.path.join(self.output_dir, f'rendered_image_{self.iteration_count}_{index}.png')
                decode_and_save_base64(image, save_path)
            
            if os.path.exists(rendered_image_path):
                self.current_rendered_image_path = rendered_image_path
                print(f"✅ 渲染图片生成成功: {rendered_image_path}")
                return rendered_image_path
            else:
                print("❌ 渲染图片生成失败")
                return ""
                
        except Exception as e:
            print(f"❌ Diffusion生成失败: {e}")
            return ""
    
    def update_all_parcels_and_regenerate(self, new_base_attributes: Dict, ip_image_path: str = None) -> Dict:
        """更新所有地块的基础属性并重新生成整个流程"""
        print("🔄 更新所有地块属性并重新生成...")
        
        # 更新迭代计数
        self.iteration_count += 1
        
        # 更新所有地块的基础属性
        updated_metrics = self.ce_processor.update_all_parcels_and_recalculate(
            new_base_attributes, self.rpk_path, self.output_dir
        )
        
        if updated_metrics:
            self.current_metrics = updated_metrics
            
            # 查找生成的OBJ文件
            obj_files = [f for f in os.listdir(self.output_dir) if f.endswith('.obj')]
            if obj_files:
                if 'generated.obj' in obj_files:
                    self.current_obj_path = os.path.join(self.output_dir, "generated.obj")
                else:
                    self.current_obj_path = os.path.join(self.output_dir, obj_files[0])
                print(f"✅ 找到更新后的OBJ文件: {self.current_obj_path}")
            else:
                print("❌ 未找到更新后的OBJ文件")
                return {}
            
            # 计算建筑指标 - 优先使用从RPK中获取的英文字段（_avg字段）
            building_density = updated_metrics.get('building_density', None)
            floor_area_ratio = updated_metrics.get('floor_area_ratio', None)
            total_building_area = updated_metrics.get('total_building_area', None)
            total_parcel_area = updated_metrics.get('total_parcel_area', None)
            
            # 更新指标
            updated_metrics.update({
                'building_density': building_density,
                'floor_area_ratio': floor_area_ratio,
                'total_building_area': total_building_area,
                'total_parcel_area': total_parcel_area,
            })
            
            print("✅ 3D模型更新成功")
            print(f"   建筑密度: {building_density}")
            print(f"   容积率: {floor_area_ratio}")
            print(f"   总建筑面积: {total_building_area}")
            print(f"   总用地面积: {total_parcel_area}")
            
            # 重新渲染布局 - 强制重新生成
            layout_path = self.render_layout_with_blender(force_new=True)
            
            # 重新生成渲染图片
            if layout_path:
                rendered_path = self.generate_rendered_image(layout_path, ip_image_path=ip_image_path)
                if rendered_path:
                    print("✅ 完整流程重新生成成功")
                    return updated_metrics
            
        print("❌ 重新生成失败")
        return {}
    
    def update_specific_parcels_and_regenerate(self, 
                                             parcel_ids: Union[int, List[int]], 
                                             new_attributes: Dict,
                                             ip_image_path: str = None) -> Dict:
        """更新特定地块的属性并重新生成整个流程"""
        print(f"🔄 更新地块 {parcel_ids} 属性并重新生成...")
        
        # 更新迭代计数
        self.iteration_count += 1
        
        # 更新特定地块的属性
        updated_metrics = self.ce_processor.update_parcel_and_recalculate(
            parcel_ids, new_attributes, self.rpk_path, self.output_dir
        )
        
        if updated_metrics:
            self.current_metrics = updated_metrics
            
            # 查找生成的OBJ文件
            obj_files = [f for f in os.listdir(self.output_dir) if f.endswith('.obj')]
            if obj_files:
                if 'generated.obj' in obj_files:
                    self.current_obj_path = os.path.join(self.output_dir, "generated.obj")
                else:
                    self.current_obj_path = os.path.join(self.output_dir, obj_files[0])
                print(f"✅ 找到更新后的OBJ文件: {self.current_obj_path}")
            else:
                print("❌ 未找到更新后的OBJ文件")
                return {}
            
            # 计算建筑指标 - 优先使用从RPK中获取的英文字段（_avg字段）
            building_density = updated_metrics.get('building_density', None)
            floor_area_ratio = updated_metrics.get('floor_area_ratio', None)
            total_building_area = updated_metrics.get('total_building_area', None)
            total_parcel_area = updated_metrics.get('total_parcel_area', None)
            
            # 更新指标
            updated_metrics.update({
                'building_density': building_density,
                'floor_area_ratio': floor_area_ratio,
                'total_building_area': total_building_area,
                'total_parcel_area': total_parcel_area,
            })
            
            print("✅ 3D模型更新成功")
            print(f"   建筑密度: {building_density}")
            print(f"   容积率: {floor_area_ratio}")
            print(f"   总建筑面积: {total_building_area}")
            print(f"   总用地面积: {total_parcel_area}")
            
            # 重新渲染布局 - 强制重新生成
            layout_path = self.render_layout_with_blender(force_new=True)
            
            # 重新生成渲染图片
            if layout_path:
                rendered_path = self.generate_rendered_image(layout_path, ip_image_path=ip_image_path)
                if rendered_path:
                    print("✅ 完整流程重新生成成功")
                    return updated_metrics
            
        print("❌ 重新生成失败")
        return {}
    
    def get_current_state(self) -> Dict:
        """获取当前状态"""
        return {
            'iteration_count': self.iteration_count,
            'current_metrics': self.current_metrics,
            'current_obj_path': self.current_obj_path,
            'current_layout_path': self.current_layout_path,
            'current_rendered_image_path': self.current_rendered_image_path,
            'parcel_info': self.ce_processor.get_parcel_list(),
            'base_attributes': self.ce_processor.base_attributes,
            'parcel_attributes': self.ce_processor.parcel_attributes
        }
    
    def export_state_report(self, output_path: str = None) -> str:
        """导出状态报告"""
        if output_path is None:
            output_path = os.path.join(self.output_dir, f"state_report_{self.iteration_count}.json")
        
        state = self.get_current_state()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"💾 状态报告已导出到: {output_path}")
        return output_path


    # 测试不同的Far值（可选）
    def test_far_values(self, rpk_path, result_dir, shp_path):
        """测试不同Far值的效果"""
        far_values = [5, 10, 15, 20, 25, 30, 35, 40, 45, 50]
        results = []
        
        # 创建测试专用目录
        test_dir = os.path.join(result_dir, "far_test")
        os.makedirs(test_dir, exist_ok=True)
        
        # 首先检查RPK文件
        print(f"\n🔍 检查RPK文件: {rpk_path}")
        if os.path.exists(rpk_path):
            file_size = os.path.getsize(rpk_path)
            print(f"   ✅ RPK文件存在，大小: {file_size} 字节")
            
            # 尝试读取RPK文件内容，查找Far相关的内容
            try:
                with open(rpk_path, 'rb') as f:
                    content = f.read()
                    if b'Far' in content:
                        print("   ✅ RPK文件中包含'Far'关键字")
                    else:
                        print("   ⚠️ RPK文件中未找到'Far'关键字")
                    
                    if b'extrude' in content:
                        print("   ✅ RPK文件中包含'extrude'关键字")
                    else:
                        print("   ⚠️ RPK文件中未找到'extrude'关键字")
                        
                    if b'@StartRule' in content:
                        print("   ✅ RPK文件中包含'@StartRule'关键字")
                    else:
                        print("   ⚠️ RPK文件中未找到'@StartRule'关键字")
            except Exception as e:
                print(f"   ❌ 读取RPK文件失败: {e}")
        else:
            print(f"   ❌ RPK文件不存在: {rpk_path}")
            return results
        
        for i, far_val in enumerate(far_values):
            print(f"\n🔄 测试Far = {far_val}")
            
            # 为每个测试创建独立的输出目录
            test_output_dir = os.path.join(test_dir, f"far_{far_val}")
            os.makedirs(test_output_dir, exist_ok=True)
            
            # 直接使用增强版处理器，确保每次都是全新的实例
            from scripts.enhanced_cityengine_processor import EnhancedCityEngineProcessor
            
            # 创建全新的处理器实例
            test_processor = EnhancedCityEngineProcessor()
            
            # 重新加载SHP文件
            initial_shapes, parcel_info = test_processor.load_shp_file(shp_path)
            if not initial_shapes:
                print(f"   ❌ Far = {far_val} 测试失败：无法加载SHP文件")
                continue
            
            # 设置基础属性 - 使用与主程序相同的参数设置
            test_attributes = {
                'height': 50.0,
                'Mode': 'Visualization',
                'setback_dis': 25.0,
                'street_jiao': 80.0,
                'street_jiao_1': 80.0,
                'Far': 10, # far_val,  # 只改变Far值
                'BD_set_dis_min': 50.0,
                'BD_set_dis_max': 120.0,
                'BD_kuandu': far_val, #80.0,
                'BD_kaikou': 0.95,
                'BD_gaocen_kaundu': 80.0,
                'BD_gaocen_shengdu': 80.0,
                'BD_gaocen_site': 1000.0,
                'gao_per': 0.7,
                'zhong_per': 0.2,
                'di_per': 0.1,
                'BD_dicen_chang': 200.0,
                'BD_dicen_kuan': 200.0,
            }
            test_processor.set_base_attributes(test_attributes)
            
            # 验证属性是否正确设置
            print(f"   🔍 验证Far参数设置:")
            print(f"      输入Far值: {far_val}")
            print(f"      处理器base_attributes: {test_processor.base_attributes.get('Far', 'Not found')}")
            
            # 获取第一个地块的属性进行验证
            if test_processor.parcel_info:
                first_parcel_attrs = test_processor.get_parcel_attributes(test_processor.parcel_info[0]['parcel_id'])
                print(f"      第一个地块Far值: {first_parcel_attrs.get('Far', 'Not found')}")
                
                # 打印所有传递给PyPRT的属性
                print(f"      传递给PyPRT的所有属性: {first_parcel_attrs}")
            
            # 生成3D模型并获取报告
            test_metrics = test_processor.process_files(shp_path, rpk_path, test_output_dir, test_attributes)
            
            if test_metrics:
                calculated_far = test_metrics.get('floor_area_ratio', None)
                building_density = test_metrics.get('building_density', None)
                total_building_area = test_metrics.get('total_building_area', None)
                total_parcel_area = test_metrics.get('total_parcel_area', None)
                
                results.append({
                    'input_far': far_val,
                    'calculated_far': calculated_far,
                    'building_density': building_density,
                    'total_building_area': total_building_area,
                    'total_parcel_area': total_parcel_area
                })
                
                print(f"   输入Far: {far_val}, 实际容积率: {calculated_far}, 建筑密度: {building_density}")
                print(f"   总建筑面积: {total_building_area}, 总用地面积: {total_parcel_area}")
                
                # 验证Far参数是否正确传递
                if calculated_far:
                    far_ratio = calculated_far / far_val if far_val != 0 else 0
                    print(f"   容积率比例: {far_ratio:.2%}")
                    
                    # 检查是否有异常
                    if abs(far_ratio - 1.0) < 0.01:  # 如果比例接近1，说明Far可能没有生效
                        print(f"   ⚠️ 警告: 容积率比例接近1，Far参数可能没有在CGA中生效")
                    
                    # 检查建筑面积是否变化
                    if i > 0 and total_building_area:
                        prev_building_area = results[i-1]['total_building_area']
                        if prev_building_area and abs(total_building_area - prev_building_area) < 1:
                            print(f"   ⚠️ 警告: 建筑面积没有变化，CGA可能没有使用Far参数")
            else:
                print(f"   ❌ Far = {far_val} 测试失败")
        

    # ## 在main里面测试结果
    #     # 保存测试结果
    #     test_results_file = os.path.join(result_dir, "far_test_results.json")
    #     with open(test_results_file, 'w', encoding='utf-8') as f:
    #         json.dump(results, f, ensure_ascii=False, indent=2, default=str)
    #     print(f"\n💾 Far参数测试结果已保存到: {test_results_file}")
        
    #     # 打印汇总表格
    #     print("\n📊 Far参数测试汇总:")
    #     print("输入Far | 实际容积率 | 建筑密度 | 总建筑面积 | 容积率比例 | 状态")
    #     print("-" * 75)
    #     for i, result in enumerate(results):
    #         far_ratio = result['calculated_far'] / result['input_far'] if result['input_far'] != 0 else 0
    #         status = "✅ 正常" if abs(far_ratio - 1.0) > 0.01 else "⚠️ 异常"
    #         print(f"{result['input_far']:7.0f} | {result['calculated_far']:10.4f} | {result['building_density']:8.4f} | {result['total_building_area']:12.0f} | {far_ratio:8.2%} | {status}")
        
    #     # 分析结果
    #     if len(results) > 1:
    #         first_far = results[0]['calculated_far']
    #         last_far = results[-1]['calculated_far']
    #         if abs(first_far - last_far) < 0.001:
    #             print(f"\n❌ 问题确认: 所有Far值测试的容积率都相同 ({first_far:.4f})")
    #             print("   这说明CGA规则没有使用Far参数，或者Far参数被其他因素覆盖")
    #             print("   建议检查:")
    #             print("   1. RPK中的CGA是否是最新版本")
    #             print("   2. CGA中是否有硬编码的值覆盖Far")
    #             print("   3. CGA中的其他变量(ZYDMJ, GCYDMJ等)是否正确")
    #         else:
    #             print(f"\n✅ Far参数测试正常: 容积率从 {first_far:.4f} 变化到 {last_far:.4f}")
        
    #     return results
    
    # # 如果需要测试多个Far值，取消下面的注释
    # # far_test_results = test_far_values()

    # # 测试Far参数
    # print("\n" + "="*60)
    # print("🧪 开始Far参数测试")
    # print("="*60)
    # far_test_results = test_far_values()
    
    # print("\n" + "="*60)
    # print("✅ Far参数测试完成")
    # print("="*60)
    
    # # 分析测试结果
    # if far_test_results:
    #     print("\n📊 Far参数测试结果分析:")
    #     first_far = far_test_results[0]['calculated_far']
    #     last_far = far_test_results[-1]['calculated_far']
        
    #     if abs(first_far - last_far) < 0.001:
    #         print("❌ 问题确认: Far参数没有生效")
    #         print("   建议解决方案:")
    #         print("   1. 重新导出RPK文件，确保包含最新的CGA规则")
    #         print("   2. 检查CGA中是否正确使用了Far参数")
    #         print("   3. 确认CGA中的变量定义是否正确")
            
    #         # 如果Far参数没有生效，建议用户重新导出RPK
    #         print("\n🔄 建议重新导出RPK文件:")
    #         print("   1. 在CityEngine中打开CGA文件")
    #         print("   2. 确认CGA中使用了Far参数")
    #         print("   3. 使用 File → Export → Export Rule Package 导出新的RPK")
    #         print("   4. 使用新的RPK文件路径重新测试")
            
    #         # 继续运行主程序，但使用测试中成功的参数
    #         print("\n🔄 使用测试中成功的参数继续运行主程序...")
    #         print("   注意: Far参数可能不会生效，但其他参数（如height、setback_dis等）可能有效")
    #     else:
    #         print("✅ Far参数测试正常，继续运行主程序...")
    # else:
    #     print("❌ Far参数测试失败，检查RPK文件")
    #     # import sys
    #     # sys.exit(1)



if __name__ == "__main__":

    # # 定性分支
    # save_dir = str(DEFAULT_WORKSPACE_ROOT / "urban_design")
    # 定量分支
    save_dir = str(DEFAULT_WORKSPACE_ROOT / "urban_design_judge")
    os.makedirs(save_dir, exist_ok=True)

    # 使用同一个时间戳创建结果目录
    timestamp_str = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    result_dir = os.path.join(save_dir, timestamp_str)
    os.makedirs(result_dir, exist_ok=True)

    # 创建子目录
    logs_dir = os.path.join(result_dir, "logs")
    suggestions_dir = os.path.join(result_dir, "suggestions")
    gen_image_path = os.path.join(result_dir, "sd_api_out")
    
    os.makedirs(logs_dir, exist_ok=True)
    os.makedirs(suggestions_dir, exist_ok=True)
    os.makedirs(gen_image_path, exist_ok=True)

    # 初始化日志记录器
    execution_logger = ExecutionLogger(result_dir=result_dir)

    # 启动可视化服务器
    import subprocess
    import sys
    import time
    
    # 启动可视化服务器
    server_process = subprocess.Popen(
        [sys.executable, os.path.join(os.path.dirname(__file__), "utils/visualization_server.py")],
        env={**os.environ, "LOG_DIR": logs_dir}
    )
    
    # 等待服务器启动
    time.sleep(1)

    
    # ==== 1.启动阶段 ====
    print("\n\n=============== 1.启动阶段 ===============\n\n")

    # 1.1 创建动态城市设计控制器
    shp_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/data_shp/site01_utm_final/site01_utm_final.shp"
    # rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/data/shangye.rpk"
    rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/rules/shangye.rpk"
    # obj_output_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images"
    obj_output_path = result_dir

    print("🏙️ 动态城市设计控制器")
    print("=" * 50)

    # 创建动态控制器
    dynamic_controller = DynamicUrbanDesignController(
        shp_path=shp_path,
        rpk_path=rpk_path,
        output_dir=obj_output_path
    )

    # 设置随机种子，确保其他参数保持一致
    random.seed(42)  # 固定种子，确保每次运行其他参数都相同
    
    # 使用与成功测试相同的参数设置
    base_attributes = {
        'height': 50.0,  # 使用测试中成功的值
        'Mode': 'Visualization',
        'setback_dis': 25.0,  # 使用测试中成功的值
        'street_jiao': 80.0,  # 使用测试中成功的值
        'street_jiao_1': 80.0,  # 使用测试中成功的值
        'Far': 8.0,  # 使用测试中成功的值
        'BD_set_dis_min': 50.0,  # 使用测试中成功的值
        'BD_set_dis_max': 120.0,  # 使用测试中成功的值
        'BD_kuandu': 80.0,  # 使用测试中成功的值
        'BD_kaikou': 0.95,  # 使用测试中成功的值
        'BD_gaocen_kaundu': 80.0,  # 使用测试中成功的值
        'BD_gaocen_shengdu': 80.0,  # 使用测试中成功的值
        'BD_gaocen_site': 1000.0,  # 使用测试中成功的值
        'gao_per': 0.7,  # 使用测试中成功的值
        'zhong_per': 0.2,  # 使用测试中成功的值
        'di_per': 0.1,  # 使用测试中成功的值
        'BD_dicen_chang': 200.0,  # 使用测试中成功的值
        'BD_dicen_kuan': 200.0,  # 使用测试中成功的值
    }

    # # 1.2 测试Far参数
    # dynamic_controller.test_far_parameter(base_attributes, rpk_path, result_dir, shp_path)


    # 1.2 生成初始3D模型
    print("\n🔄 步骤1: 生成初始3D模型...")
    building_metrics = dynamic_controller.generate_initial_model(base_attributes)
    
    if not building_metrics:
        print("❌ 初始模型生成失败")
        raise Exception("初始模型生成失败")
    
    # 获取建筑指标
    input_far = base_attributes['Far']  # 输入的Far参数
    calculated_far = building_metrics.get('floor_area_ratio', None)  # 从RPK计算得出的实际容积率
    building_density = building_metrics.get('building_density', None)  # 建筑密度
    total_building_area = building_metrics.get('total_building_area', None)  # 总建筑面积
    total_parcel_area = building_metrics.get('total_parcel_area', None)  # 总用地面积

    # 打印建筑指标 - 重点显示Far参数的效果
    print("\n🏗️ 建筑指标统计 (Far参数测试):")
    print(f"   输入Far参数: {input_far}")
    print(f"   实际容积率: {calculated_far}")
    print(f"   建筑密度: {building_density}")
    print(f"   总建筑面积: {total_building_area}")
    print(f"   总用地面积: {total_parcel_area}")

    
    
    # # 计算容积率差异
    # if calculated_far and input_far:
    #     far_difference = calculated_far - input_far
    #     far_ratio = calculated_far / input_far if input_far != 0 else 0
    #     print(f"   容积率差异: {far_difference:+.4f}")
    #     print(f"   容积率比例: {far_ratio:.2%}")
        
    #     # 检查Far参数是否生效
    #     if abs(far_ratio - 1.0) < 0.01:
    #         print(f"   ⚠️ 警告: 容积率比例接近1，Far参数可能没有在CGA中生效")
    #     else:
    #         print(f"   ✅ Far参数生效: 容积率比例与输入值有明显差异")
    
    # # 验证计算
    # if total_building_area and total_parcel_area and total_parcel_area > 0:
    #     manual_far = total_building_area / total_parcel_area
    #     print(f"   手动验证容积率: {manual_far:.4f}")
    #     if calculated_far:
    #         print(f"   计算差异: {abs(manual_far - calculated_far):.6f}")
    



    # 显示所有参数设置
    print("\n📋 当前参数设置:")
    for key, value in base_attributes.items():
        print(f"   {key}: {value}")
    
    # 保存建筑指标到结果目录
    metrics_file = os.path.join(result_dir, "building_metrics.json")
    with open(metrics_file, 'w', encoding='utf-8') as f:
        json.dump(building_metrics, f, ensure_ascii=False, indent=2, default=str)
    print(f"💾 建筑指标已保存到: {metrics_file}")

    # 1.3 渲染布局图片
    print("\n🔄 步骤2: 渲染布局图片...")
    layout_path = dynamic_controller.render_layout_with_blender()
    
    if not layout_path:
        print("❌ 布局渲染失败")
        raise Exception("布局渲染失败")

    # 1.4 生成渲染图片
    print("\n🔄 步骤3: 生成渲染图片...")
    ip_image_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images/control_img/ip2.png"
    rendered_path = dynamic_controller.generate_rendered_image(
        layout_path=layout_path,
        ip_image_path=ip_image_path if os.path.exists(ip_image_path) else None
    )
    
    if not rendered_path:
        print("❌ 渲染图片生成失败")
        raise Exception("渲染图片生成失败")

    # # 1.5 演示动态调节功能
    # print("\n🔄 步骤4: 演示动态调节功能...")
    
    # # 演示1: 修改所有地块的基础属性
    # print("\n📊 演示1: 修改所有地块的基础属性")
    # new_base_attributes = {
    #     'height': 40.0,  # 增加高度
    #     'Mode': 'Visualization',
    #     'setback_dis': 15.0,  # 增加退线
    #     'street_jiao': 60.0,  # 增加街道角度
    #     'Far': 10.0,  # 增加容积率
    #     'BD_kuandu': 70.0,  # 增加宽度
    #     'BD_kaikou': 0.85,  # 调整开口
    #     'gao_per': 0.6,  # 增加高层比例
    #     'zhong_per': 0.25,  # 调整中层比例
    #     'di_per': 0.15  # 调整低层比例
    # }
    
    # updated_metrics = dynamic_controller.update_all_parcels_and_regenerate(new_base_attributes, ip_image_path=ip_image_path)
    
    # if updated_metrics:
    #     print("✅ 所有地块属性修改成功")
    #     print(f"   新建筑密度: {updated_metrics.get('building_density', 'N/A')}")
    #     print(f"   新容积率: {updated_metrics.get('floor_area_ratio', 'N/A')}")
    
    # # 演示2: 修改特定地块的属性
    # print("\n📊 演示2: 修改特定地块的属性")
    # parcel11_attributes = {
    #     'height': 50.0,  # 增加高度
    #     'BD_kuandu': 50.0,  # 增加宽度
    #     'gao_per': 0.4,  # 增加高层比例
    #     'Far': 5.0,  # 增加容积率
    # }
    
    # final_metrics = dynamic_controller.update_specific_parcels_and_regenerate(11, parcel11_attributes, ip_image_path=ip_image_path)
    
    # if final_metrics:
    #     print("✅ 特定地块属性修改成功")
    #     print(f"   最终建筑密度: {final_metrics.get('building_density', 'N/A')}")
    #     print(f"   最终容积率: {final_metrics.get('floor_area_ratio', 'N/A')}")
    
    # # 1.6 导出状态报告
    # print("\n🔄 步骤5: 导出状态报告...")
    # report_path = dynamic_controller.export_state_report()
    
    print("\n" + "=" * 60)
    print("🎉 动态城市设计流程完成！")
    print("=" * 60)
    print("📁 生成的文件:")
    print(f"   - 3D模型: {dynamic_controller.current_obj_path}")
    print(f"   - 布局图片: {dynamic_controller.current_layout_path}")
    print(f"   - 渲染图片: {dynamic_controller.current_rendered_image_path}")
    # print(f"   - 状态报告: {report_path}")
    # print("\n📊 指标变化:")
    # print(f"   初始建筑密度: {building_metrics.get('building_density', 'N/A')}")
    # print(f"   最终建筑密度: {final_metrics.get('building_density', 'N/A') if final_metrics else 'N/A'}")
    # print(f"   初始容积率: {building_metrics.get('floor_area_ratio', 'N/A')}")
    # print(f"   最终容积率: {final_metrics.get('floor_area_ratio', 'N/A') if final_metrics else 'N/A'}")

    # 保存最终状态到结果目录
    final_state = dynamic_controller.get_current_state()
    final_state_file = os.path.join(result_dir, "final_state.json")
    with open(final_state_file, 'w', encoding='utf-8') as f:
        json.dump(final_state, f, ensure_ascii=False, indent=2, default=str)
    print(f"💾 最终状态已保存到: {final_state_file}")

    

    # # ==== 2.定量评估分支 ====
    # print("\n\n=============== 2.定量评估分支 ===============\n\n")

    # startup_image_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images/startup/00013-2565856190.png"
    # startup_layout_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images/control_img/topview6.png"

    # startup_img = cv2.imread(startup_image_path)
    # weight, height = startup_img.shape[:2]
    # new_width, new_height = weight//4, height//4
    
    # startup_img_base64 = encode_image_resize(startup_image_path, new_width=new_width, new_height=new_height)
    # startup_layout_base64 = encode_image_resize(startup_layout_path, new_width=new_width, new_height=new_height)

    # raise
    


    # ==== 3.定性评估分支 ====
    print("\n\n=============== 3.定性评估分支 ===============\n\n")

    description = "This is an urban design image. Hire 3 evaluation agents (UsabilityAgent, VitalityAgent, SafetyAgent) to give specific evaluation of the image, and 1 summary agent (SummaryAgent) to give a summary of the evaluation results based on the evaluation results of the 3 agents and find the conflicts and unify their suggestions and give a final suggestion for improvement."

    # init_image_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/data/1_image_comp.jpg"
    # layout_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/data/1_layout_comp.jpg"
    init_image_path = dynamic_controller.current_rendered_image_path
    layout_path = dynamic_controller.current_layout_path

    try:
        result = asyncio.run(main(
            description=description, 
            init_image_path=init_image_path, 
            layout_path=layout_path, 
            suggestions_dir=suggestions_dir, 
            gen_image_path=gen_image_path,
            max_rounds=1,  # 设置最大轮次

            calculated_far=calculated_far,
            building_density=building_density,
        ))
        print("\n\n=============== Result ===============\n\n", json.dumps(result, ensure_ascii=False))
        
        # 程序运行完成后，等待用户输入
        print("\n程序运行完成！可视化服务器仍在运行。")
        print("您可以在浏览器中查看日志：http://localhost:8002/urban_design/utils/visualization.html")
        print("按 Ctrl+C 可以关闭服务器和程序。")
        
        # 保持服务器运行，直到用户按 Ctrl+C
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n正在关闭服务器...")
    finally:
        # 关闭可视化服务器
        server_process.terminate()
        server_process.wait()
        print("服务器已关闭。")