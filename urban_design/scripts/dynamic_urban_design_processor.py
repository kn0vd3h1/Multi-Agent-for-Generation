#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
动态城市设计处理器
集成增强版CityEngine处理器、Blender渲染和Diffusion生成功能
支持动态调节地块属性并重新生成模型、布局和渲染图片
"""

import os
import sys
import json
import random
import time
import cv2
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Union

# 添加scripts目录到Python路径
sys.path.append(os.path.dirname(__file__))

from enhanced_cityengine_processor import EnhancedCityEngineProcessor
from sd_webapi import timestamp, encode_file_to_base64, decode_and_save_base64, call_api, call_img2img_api, call_txt2img_api
from api_payload import i2i_controlnet_payload, t2i_controlnet_payload, i2i_payload

class DynamicUrbanDesignProcessor:
    def __init__(self, 
                 shp_path: str,
                 rpk_path: str,
                 output_dir: str,
                 blender_path: str = "D:/aaa/blender/blender-3.0.0-windows-x64/blender-3.0.0-windows-x64/blender.exe",
                 webui_server_url: str = 'http://127.0.0.1:7860'):
        """
        初始化动态城市设计处理器
        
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
        
        print("✅ 动态城市设计处理器初始化完成")
    
    def generate_initial_model(self, base_attributes: Dict = None) -> Dict:
        """
        生成初始3D模型
        
        Args:
            base_attributes (dict): 基础属性
            
        Returns:
            dict: 建筑指标
        """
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
            self.current_obj_path = os.path.join(self.output_dir, "generated.obj")
            
            print("✅ 初始3D模型生成成功")
            print(f"   建筑密度: {building_metrics.get('building_density', 'N/A')}")
            print(f"   容积率: {building_metrics.get('floor_area_ratio', 'N/A')}")
            
            return building_metrics
        else:
            print("❌ 初始3D模型生成失败")
            return {}
    
    def render_layout_with_blender(self, obj_path: str = None) -> str:
        """
        使用Blender渲染布局图片
        
        Args:
            obj_path (str): OBJ文件路径，如果为None则使用当前OBJ文件
            
        Returns:
            str: 渲染图片路径
        """
        if obj_path is None:
            obj_path = self.current_obj_path
        
        if not os.path.exists(obj_path):
            print(f"❌ OBJ文件不存在: {obj_path}")
            return ""
        
        print("🔄 使用Blender渲染布局图片...")
        
        # 生成布局图片路径
        layout_output_path = os.path.join(self.output_dir, f"layout_render_{self.iteration_count}.png")
        
        # 调用Blender渲染
        try:
            self._render_with_blender([obj_path], layout_output_path)
            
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
        """
        使用Diffusion生成渲染图片
        
        Args:
            layout_path (str): 布局图片路径
            prompt (str): 提示词
            negative_prompt (str): 负面提示词
            ip_image_path (str): IP-Adapter图片路径
            
        Returns:
            str: 生成的图片路径
        """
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
        layout_image_base64 = encode_file_to_base64(layout_path)
        
        # 设置图片尺寸
        img = cv2.imread(layout_path)
        target_width = img.shape[1] // 2
        target_height = img.shape[0] // 2
        print(f"🎨 设置生成图片尺寸: {target_width}x{target_height}")
        
        # 生成图片
        try:
            if ip_image_path and os.path.exists(ip_image_path):
                # 使用IP-Adapter
                ip_image_base64 = encode_file_to_base64(ip_image_path)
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
    
    def update_all_parcels_and_regenerate(self, new_base_attributes: Dict) -> Dict:
        """
        更新所有地块的基础属性并重新生成整个流程
        
        Args:
            new_base_attributes (dict): 新的基础属性
            
        Returns:
            dict: 新的建筑指标
        """
        print("🔄 更新所有地块属性并重新生成...")
        
        # 更新迭代计数
        self.iteration_count += 1
        
        # 更新所有地块的基础属性
        updated_metrics = self.ce_processor.update_all_parcels_and_recalculate(
            new_base_attributes, self.rpk_path, self.output_dir
        )
        
        if updated_metrics:
            self.current_metrics = updated_metrics
            self.current_obj_path = os.path.join(self.output_dir, "generated.obj")
            
            print("✅ 3D模型更新成功")
            print(f"   建筑密度: {updated_metrics.get('building_density', 'N/A')}")
            print(f"   容积率: {updated_metrics.get('floor_area_ratio', 'N/A')}")
            
            # 重新渲染布局
            layout_path = self.render_layout_with_blender()
            
            # 重新生成渲染图片
            if layout_path:
                rendered_path = self.generate_rendered_image(layout_path)
                if rendered_path:
                    print("✅ 完整流程重新生成成功")
                    return updated_metrics
            
        print("❌ 重新生成失败")
        return {}
    
    def update_specific_parcels_and_regenerate(self, 
                                             parcel_ids: Union[int, List[int]], 
                                             new_attributes: Dict) -> Dict:
        """
        更新特定地块的属性并重新生成整个流程
        
        Args:
            parcel_ids (int or list): 地块ID或地块ID列表
            new_attributes (dict): 新的属性
            
        Returns:
            dict: 新的建筑指标
        """
        print(f"🔄 更新地块 {parcel_ids} 属性并重新生成...")
        
        # 更新迭代计数
        self.iteration_count += 1
        
        # 更新特定地块的属性
        updated_metrics = self.ce_processor.update_parcel_and_recalculate(
            parcel_ids, new_attributes, self.rpk_path, self.output_dir
        )
        
        if updated_metrics:
            self.current_metrics = updated_metrics
            self.current_obj_path = os.path.join(self.output_dir, "generated.obj")
            
            print("✅ 3D模型更新成功")
            print(f"   建筑密度: {updated_metrics.get('building_density', 'N/A')}")
            print(f"   容积率: {updated_metrics.get('floor_area_ratio', 'N/A')}")
            
            # 重新渲染布局
            layout_path = self.render_layout_with_blender()
            
            # 重新生成渲染图片
            if layout_path:
                rendered_path = self.generate_rendered_image(layout_path)
                if rendered_path:
                    print("✅ 完整流程重新生成成功")
                    return updated_metrics
            
        print("❌ 重新生成失败")
        return {}
    
    def get_current_state(self) -> Dict:
        """
        获取当前状态
        
        Returns:
            dict: 当前状态信息
        """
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
        """
        导出状态报告
        
        Args:
            output_path (str): 输出路径
            
        Returns:
            str: 报告文件路径
        """
        if output_path is None:
            output_path = os.path.join(self.output_dir, f"state_report_{self.iteration_count}.json")
        
        state = self.get_current_state()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"💾 状态报告已导出到: {output_path}")
        return output_path
    
    def _render_with_blender(self, obj_paths, output_image):
        """
        通过子进程调用Blender进行渲染
        """
        import subprocess
        import tempfile
        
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
                self.blender_path,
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


def demo_dynamic_urban_design():
    """演示动态城市设计功能"""
    print("=" * 60)
    print("🏙️ 动态城市设计演示")
    print("=" * 60)
    
    # 文件路径
    shp_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/data_shp/site01_utm_final/site01_utm_final.shp"
    rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/data/shangye.rpk"
    output_dir = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images"
    
    # 创建动态处理器
    processor = DynamicUrbanDesignProcessor(shp_path, rpk_path, output_dir)
    
    # 1. 生成初始模型
    print("\n🔄 步骤1: 生成初始模型...")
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
    
    initial_metrics = processor.generate_initial_model(base_attributes)
    
    if not initial_metrics:
        print("❌ 初始模型生成失败")
        return
    
    # 2. 渲染布局
    print("\n🔄 步骤2: 渲染布局...")
    layout_path = processor.render_layout_with_blender()
    
    if not layout_path:
        print("❌ 布局渲染失败")
        return
    
    # 3. 生成渲染图片
    print("\n🔄 步骤3: 生成渲染图片...")
    rendered_path = processor.generate_rendered_image(layout_path)
    
    if not rendered_path:
        print("❌ 渲染图片生成失败")
        return
    
    # 4. 动态调节 - 修改所有地块
    print("\n🔄 步骤4: 动态调节 - 修改所有地块...")
    new_base_attributes = {
        'height': 40.0,  # 增加高度
        'Mode': 'Visualization',
        'setback_dis': 15.0,  # 增加退线
        'street_jiao': 60.0,  # 增加街道角度
        'Far': 10.0,  # 增加容积率
        'BD_kuandu': 70.0,  # 增加宽度
        'BD_kaikou': 0.85,  # 调整开口
        'gao_per': 0.6,  # 增加高层比例
        'zhong_per': 0.25,  # 调整中层比例
        'di_per': 0.15  # 调整低层比例
    }
    
    updated_metrics = processor.update_all_parcels_and_regenerate(new_base_attributes)
    
    if not updated_metrics:
        print("❌ 动态调节失败")
        return
    
    # 5. 动态调节 - 修改特定地块
    print("\n🔄 步骤5: 动态调节 - 修改特定地块...")
    parcel0_attributes = {
        'height': 50.0,  # 增加高度
        'BD_kuandu': 80.0,  # 增加宽度
        'gao_per': 0.7  # 增加高层比例
    }
    
    final_metrics = processor.update_specific_parcels_and_regenerate(0, parcel0_attributes)
    
    if not final_metrics:
        print("❌ 特定地块调节失败")
        return
    
    # 6. 导出状态报告
    print("\n🔄 步骤6: 导出状态报告...")
    report_path = processor.export_state_report()
    
    print("\n" + "=" * 60)
    print("🎉 动态城市设计演示完成！")
    print("=" * 60)
    print("📁 生成的文件:")
    print(f"   - 3D模型: {processor.current_obj_path}")
    print(f"   - 布局图片: {processor.current_layout_path}")
    print(f"   - 渲染图片: {processor.current_rendered_image_path}")
    print(f"   - 状态报告: {report_path}")
    print("\n📊 指标变化:")
    print(f"   初始建筑密度: {initial_metrics.get('building_density', 'N/A')}")
    print(f"   最终建筑密度: {final_metrics.get('building_density', 'N/A')}")
    print(f"   初始容积率: {initial_metrics.get('floor_area_ratio', 'N/A')}")
    print(f"   最终容积率: {final_metrics.get('floor_area_ratio', 'N/A')}")


if __name__ == "__main__":
    demo_dynamic_urban_design() 