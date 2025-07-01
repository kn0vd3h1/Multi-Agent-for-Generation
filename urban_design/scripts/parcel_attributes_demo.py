#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
地块属性修改演示脚本
展示如何使用增强版CityEngine处理器来按地块修改属性并重新计算建筑指标
"""

import os
import sys
import json
import random
from pathlib import Path

# 添加scripts目录到Python路径
sys.path.append(os.path.dirname(__file__))

from enhanced_cityengine_processor import EnhancedCityEngineProcessor

def demo_basic_usage():
    """演示基础用法"""
    print("=" * 60)
    print("🏙️ 增强版CityEngine处理器 - 基础用法演示")
    print("=" * 60)
    
    # 创建处理器
    processor = EnhancedCityEngineProcessor()
    
    if not processor.initialized:
        print("❌ 无法初始化PyPRT，请检查安装")
        return
    
    # 文件路径
    shp_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/data_shp/site01_utm_final/site01_utm_final.shp"
    rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/data/shangye.rpk"
    output_dir = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images"
    
    # 基础属性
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
    
    print("🔄 第一次处理 - 使用基础属性...")
    metrics1 = processor.process_files(shp_path, rpk_path, output_dir, base_attributes)
    
    if not metrics1:
        print("❌ 第一次处理失败")
        return
    
    return processor, metrics1

def demo_single_parcel_modification(processor, metrics1):
    """演示单个地块属性修改"""
    print("\n" + "=" * 60)
    print("🏙️ 单个地块属性修改演示")
    print("=" * 60)
    
    rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/data/shangye.rpk"
    output_dir = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images"
    
    # 修改地块0的属性
    print("🔄 修改地块0的属性...")
    parcel0_attributes = {
        'height': 50.0,  # 增加高度
        'BD_kuandu': 80.0,  # 增加宽度
        'gao_per': 0.7  # 增加高层比例
    }
    
    metrics2 = processor.update_parcel_and_recalculate(0, parcel0_attributes, rpk_path, output_dir)
    
    if metrics2:
        print("✅ 地块0属性修改成功")
        return metrics2
    else:
        print("❌ 地块0属性修改失败")
        return None

def demo_multiple_parcels_modification(processor, metrics2):
    """演示多个地块属性修改"""
    print("\n" + "=" * 60)
    print("🏙️ 多个地块属性修改演示")
    print("=" * 60)
    
    rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/data/shangye.rpk"
    output_dir = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images"
    
    # 修改多个地块的属性
    print("🔄 修改地块1和2的属性...")
    
    # 地块1的属性
    parcel1_attributes = {
        'height': 40.0,
        'BD_kuandu': 70.0,
        'gao_per': 0.6
    }
    
    # 地块2的属性
    parcel2_attributes = {
        'height': 35.0,
        'BD_kuandu': 65.0,
        'gao_per': 0.4
    }
    
    # 批量设置多个地块的属性
    processor.set_parcel_attributes([1, 2], {
        'height': 45.0,  # 统一设置高度
        'BD_kaikou': 0.85  # 统一设置开口比例
    })
    
    # 为地块1单独设置特定属性
    processor.set_parcel_attributes(1, parcel1_attributes)
    
    # 为地块2单独设置特定属性
    processor.set_parcel_attributes(2, parcel2_attributes)
    
    # 重新计算
    metrics3 = processor.update_parcel_and_recalculate([1, 2], {}, rpk_path, output_dir)
    
    if metrics3:
        print("✅ 多个地块属性修改成功")
        return metrics3
    else:
        print("❌ 多个地块属性修改失败")
        return None

def demo_all_parcels_modification(processor, metrics3):
    """演示所有地块基础属性修改"""
    print("\n" + "=" * 60)
    print("🏙️ 所有地块基础属性修改演示")
    print("=" * 60)
    
    rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/data/shangye.rpk"
    output_dir = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images"
    
    # 修改所有地块的基础属性
    print("🔄 修改所有地块的基础属性...")
    
    new_base_attributes = {
        'height': 40.0,  # 增加所有地块的高度
        'Mode': 'Visualization',
        'setback_dis': 15.0,  # 增加退线距离
        'street_jiao': 60.0,  # 增加街道角度
        'Far': 10.0,  # 增加容积率
        'BD_kuandu': 70.0,  # 增加建筑宽度
        'BD_kaikou': 0.85,  # 调整开口比例
        'gao_per': 0.6,  # 增加高层比例
        'zhong_per': 0.25,  # 调整中层比例
        'di_per': 0.15  # 调整低层比例
    }
    
    metrics4 = processor.update_all_parcels_and_recalculate(new_base_attributes, rpk_path, output_dir)
    
    if metrics4:
        print("✅ 所有地块基础属性修改成功")
        return metrics4
    else:
        print("❌ 所有地块基础属性修改失败")
        return None

def demo_parcel_analysis(processor):
    """演示地块分析功能"""
    print("\n" + "=" * 60)
    print("🏙️ 地块分析功能演示")
    print("=" * 60)
    
    # 获取地块列表
    parcel_list = processor.get_parcel_list()
    print(f"📋 地块列表 (共{len(parcel_list)}个地块):")
    for parcel in parcel_list:
        print(f"   地块 {parcel['parcel_id']}: 面积={parcel['area']:.2f}, 中心点={parcel['centroid']}")
    
    # 获取当前指标
    current_metrics = processor.get_current_metrics()
    print(f"\n📊 当前建筑指标:")
    for key, value in current_metrics.items():
        if key not in ['model_parcel_mapping', 'parcel_info', 'base_attributes', 'parcel_attributes']:
            print(f"   {key}: {value}")
    
    # 获取历史记录
    history = processor.get_history_metrics()
    print(f"\n📈 历史记录数量: {len(history)}")
    for i, record in enumerate(history):
        print(f"   记录 {i+1}: {record['timestamp']}")
    
    # 导出历史报告
    output_dir = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images"
    history_report_path = os.path.join(output_dir, "history_report.json")
    processor.export_history_report(history_report_path)
    print(f"\n💾 历史报告已导出到: {history_report_path}")

def demo_reset_functionality(processor):
    """演示重置功能"""
    print("\n" + "=" * 60)
    print("🏙️ 重置功能演示")
    print("=" * 60)
    
    rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/data/shangye.rpk"
    output_dir = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images"
    
    # 重置地块特定属性
    print("🔄 重置地块特定属性...")
    processor.reset_parcel_attributes()
    
    # 重新计算（使用基础属性）
    metrics_reset = processor.update_parcel_and_recalculate([], {}, rpk_path, output_dir)
    
    if metrics_reset:
        print("✅ 重置成功，已恢复到基础属性")
        return metrics_reset
    else:
        print("❌ 重置失败")
        return None

def main():
    """主函数"""
    print("🏙️ 增强版CityEngine处理器 - 完整演示")
    print("=" * 80)
    
    try:
        # 1. 基础用法演示
        processor, metrics1 = demo_basic_usage()
        if not processor:
            return
        
        # 2. 单个地块修改演示
        metrics2 = demo_single_parcel_modification(processor, metrics1)
        if not metrics2:
            return
        
        # 3. 多个地块修改演示
        metrics3 = demo_multiple_parcels_modification(processor, metrics2)
        if not metrics3:
            return
        
        # 4. 所有地块修改演示
        metrics4 = demo_all_parcels_modification(processor, metrics3)
        if not metrics4:
            return
        
        # 5. 地块分析演示
        demo_parcel_analysis(processor)
        
        # 6. 重置功能演示
        metrics_reset = demo_reset_functionality(processor)
        
        print("\n" + "=" * 80)
        print("🎉 演示完成！")
        print("=" * 80)
        print("📁 生成的文件:")
        print("   - OBJ模型文件")
        print("   - 建筑指标JSON文件")
        print("   - 历史报告JSON文件")
        print("   - 模型-地块对应关系文件")
        print("\n📊 您可以查看这些文件来了解:")
        print("   - 不同属性设置下的建筑指标变化")
        print("   - 地块与模型的对应关系")
        print("   - 历史修改记录")
        
    except Exception as e:
        print(f"❌ 演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 