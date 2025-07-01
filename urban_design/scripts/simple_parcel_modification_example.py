#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化地块属性修改示例
展示如何在实际项目中使用增强版CityEngine处理器
"""

import os
import sys
import json
import random
from pathlib import Path

# 添加scripts目录到Python路径
sys.path.append(os.path.dirname(__file__))

from enhanced_cityengine_processor import EnhancedCityEngineProcessor

def example_1_basic_parcel_modification():
    """示例1：基础地块属性修改"""
    print("=" * 50)
    print("示例1：基础地块属性修改")
    print("=" * 50)
    
    # 创建处理器
    processor = EnhancedCityEngineProcessor()
    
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
    
    # 第一次处理
    print("🔄 第一次处理...")
    metrics1 = processor.process_files(shp_path, rpk_path, output_dir, base_attributes)
    
    if metrics1:
        print(f"✅ 初始建筑密度: {metrics1.get('building_density', 'N/A')}")
        print(f"✅ 初始容积率: {metrics1.get('floor_area_ratio', 'N/A')}")
        
        # 修改地块0的属性
        print("\n🔄 修改地块0的属性...")
        parcel0_new_attributes = {
            'height': 50.0,  # 增加高度
            'BD_kuandu': 80.0,  # 增加宽度
            'gao_per': 0.7  # 增加高层比例
        }
        
        metrics2 = processor.update_parcel_and_recalculate(0, parcel0_new_attributes, rpk_path, output_dir)
        
        if metrics2:
            print(f"✅ 修改后建筑密度: {metrics2.get('building_density', 'N/A')}")
            print(f"✅ 修改后容积率: {metrics2.get('floor_area_ratio', 'N/A')}")
            
            # 计算变化
            if metrics1.get('building_density') and metrics2.get('building_density'):
                density_change = metrics2['building_density'] - metrics1['building_density']
                density_change_pct = (density_change / metrics1['building_density']) * 100
                print(f"📊 建筑密度变化: {density_change:+.4f} ({density_change_pct:+.2f}%)")
            
            if metrics1.get('floor_area_ratio') and metrics2.get('floor_area_ratio'):
                ratio_change = metrics2['floor_area_ratio'] - metrics1['floor_area_ratio']
                ratio_change_pct = (ratio_change / metrics1['floor_area_ratio']) * 100
                print(f"📊 容积率变化: {ratio_change:+.4f} ({ratio_change_pct:+.2f}%)")
    
    return processor

def example_2_batch_parcel_modification():
    """示例2：批量地块属性修改"""
    print("\n" + "=" * 50)
    print("示例2：批量地块属性修改")
    print("=" * 50)
    
    # 创建处理器
    processor = EnhancedCityEngineProcessor()
    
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
    
    # 第一次处理
    print("🔄 第一次处理...")
    metrics1 = processor.process_files(shp_path, rpk_path, output_dir, base_attributes)
    
    if metrics1:
        print(f"✅ 初始建筑密度: {metrics1.get('building_density', 'N/A')}")
        
        # 批量修改多个地块
        print("\n🔄 批量修改地块0、1、2的属性...")
        
        # 为不同地块设置不同的属性
        processor.set_parcel_attributes(0, {'height': 50.0, 'BD_kuandu': 80.0})
        processor.set_parcel_attributes(1, {'height': 40.0, 'BD_kuandu': 70.0})
        processor.set_parcel_attributes(2, {'height': 35.0, 'BD_kuandu': 65.0})
        
        # 重新计算
        metrics2 = processor.update_parcel_and_recalculate([0, 1, 2], {}, rpk_path, output_dir)
        
        if metrics2:
            print(f"✅ 批量修改后建筑密度: {metrics2.get('building_density', 'N/A')}")
            
            # 显示每个地块的属性
            print("\n📋 各地块当前属性:")
            for i in [0, 1, 2]:
                attributes = processor.get_parcel_attributes(i)
                print(f"   地块 {i}: height={attributes.get('height')}, BD_kuandu={attributes.get('BD_kuandu')}")
    
    return processor

def example_3_all_parcels_modification():
    """示例3：修改所有地块的基础属性"""
    print("\n" + "=" * 50)
    print("示例3：修改所有地块的基础属性")
    print("=" * 50)
    
    # 创建处理器
    processor = EnhancedCityEngineProcessor()
    
    # 文件路径
    shp_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/data_shp/site01_utm_final/site01_utm_final.shp"
    rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/data/shangye.rpk"
    output_dir = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images"
    
    # 第一次处理
    print("🔄 第一次处理...")
    base_attributes1 = {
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
    
    metrics1 = processor.process_files(shp_path, rpk_path, output_dir, base_attributes1)
    
    if metrics1:
        print(f"✅ 初始建筑密度: {metrics1.get('building_density', 'N/A')}")
        print(f"✅ 初始容积率: {metrics1.get('floor_area_ratio', 'N/A')}")
        
        # 修改所有地块的基础属性
        print("\n🔄 修改所有地块的基础属性...")
        base_attributes2 = {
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
        
        metrics2 = processor.update_all_parcels_and_recalculate(base_attributes2, rpk_path, output_dir)
        
        if metrics2:
            print(f"✅ 修改后建筑密度: {metrics2.get('building_density', 'N/A')}")
            print(f"✅ 修改后容积率: {metrics2.get('floor_area_ratio', 'N/A')}")
            
            # 计算变化
            if metrics1.get('building_density') and metrics2.get('building_density'):
                density_change = metrics2['building_density'] - metrics1['building_density']
                density_change_pct = (density_change / metrics1['building_density']) * 100
                print(f"📊 建筑密度变化: {density_change:+.4f} ({density_change_pct:+.2f}%)")
            
            if metrics1.get('floor_area_ratio') and metrics2.get('floor_area_ratio'):
                ratio_change = metrics2['floor_area_ratio'] - metrics1['floor_area_ratio']
                ratio_change_pct = (ratio_change / metrics1['floor_area_ratio']) * 100
                print(f"📊 容积率变化: {ratio_change:+.4f} ({ratio_change_pct:+.2f}%)")
    
    return processor

def example_4_integration_with_existing_code():
    """示例4：集成到现有代码中"""
    print("\n" + "=" * 50)
    print("示例4：集成到现有代码中")
    print("=" * 50)
    
    # 这个示例展示如何将增强版处理器集成到您现有的urban_design_4agents_read_image_quantitative.py中
    
    # 创建处理器
    processor = EnhancedCityEngineProcessor()
    
    # 文件路径
    shp_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/data_shp/site01_utm_final/site01_utm_final.shp"
    rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/data/shangye.rpk"
    obj_output_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images"
    
    # 动态参数（从您现有代码中复制）
    setback_dis = random.uniform(7,20)
    street_jiao = random.uniform(30,70)
    street_jiao_1 = random.uniform(30,70)
    Far = random.uniform(5,12)
    BD_set_dis_min = random.uniform(30,70)
    BD_set_dis_max = random.uniform(BD_set_dis_min,100)
    BD_kuandu = random.uniform(30,100)
    BD_kaikou = random.uniform(0.8,1.0)
    BD_gaocen_kaundu = random.uniform(30,100)
    BD_gaocen_shengdu = random.uniform(30,100)
    BD_gaocen_site = random.uniform(10,2000)
    gao_per = random.uniform(0.4,0.7)
    zhong_per = random.uniform(0,1-gao_per)
    di_per = 1 - gao_per - zhong_per
    BD_dicen_chang = random.uniform(80,300)
    BD_dicen_kuan = random.uniform(80,300)
    
    # 基础属性
    base_attributes = {
        'height': 30.0,
        'Mode': 'Visualization',
        'setback_dis': setback_dis,
        'street_jiao': street_jiao,
        'street_jiao_1': street_jiao_1,
        'Far': Far,
        'BD_set_dis_min': BD_set_dis_min,
        'BD_set_dis_max': BD_set_dis_max,
        'BD_kuandu': BD_kuandu,
        'BD_kaikou': BD_kaikou,
        'BD_gaocen_kaundu': BD_gaocen_kaundu,
        'BD_gaocen_shengdu': BD_gaocen_shengdu,
        'BD_gaocen_site': BD_gaocen_site,
        'gao_per': gao_per,
        'zhong_per': zhong_per,
        'di_per': di_per,
        'BD_dicen_chang': BD_dicen_chang,
        'BD_dicen_kuan': BD_dicen_kuan,
    }
    
    print("🔄 第一次处理 - 使用随机生成的属性...")
    building_metrics = processor.process_files(shp_path, rpk_path, obj_output_path, base_attributes)
    
    if building_metrics:
        print("\n🏗️ 建筑指标统计:")
        print(f"   建筑密度: {building_metrics.get('building_density', 'N/A')}")
        print(f"   容积率: {building_metrics.get('floor_area_ratio', 'N/A')}")
        print(f"   总建筑面积: {building_metrics.get('total_building_area', 'N/A')}")
        print(f"   总用地面积: {building_metrics.get('total_parcel_area', 'N/A')}")
        print(f"   平均建筑高度: {building_metrics.get('average_building_height', 'N/A')}")
        
        # 现在可以修改特定地块的属性
        print("\n🔄 修改地块0的属性...")
        parcel0_attributes = {
            'height': 50.0,  # 增加高度
            'BD_kuandu': 100.0,  # 增加宽度
            'gao_per': 0.8  # 增加高层比例
        }
        
        updated_metrics = processor.update_parcel_and_recalculate(0, parcel0_attributes, rpk_path, obj_output_path)
        
        if updated_metrics:
            print("\n🏗️ 修改后的建筑指标统计:")
            print(f"   建筑密度: {updated_metrics.get('building_density', 'N/A')}")
            print(f"   容积率: {updated_metrics.get('floor_area_ratio', 'N/A')}")
            print(f"   总建筑面积: {updated_metrics.get('total_building_area', 'N/A')}")
            print(f"   总用地面积: {updated_metrics.get('total_parcel_area', 'N/A')}")
            print(f"   平均建筑高度: {updated_metrics.get('average_building_height', 'N/A')}")
            
            # 保存建筑指标到结果目录
            metrics_file = os.path.join(obj_output_path, "building_metrics_enhanced.json")
            with open(metrics_file, 'w', encoding='utf-8') as f:
                json.dump(updated_metrics, f, ensure_ascii=False, indent=2, default=str)
            print(f"💾 增强版建筑指标已保存到: {metrics_file}")
    
    return processor

def main():
    """主函数"""
    print("🏙️ 增强版CityEngine处理器 - 简化使用示例")
    print("=" * 80)
    
    try:
        # 运行示例
        print("运行示例1: 基础地块属性修改")
        processor1 = example_1_basic_parcel_modification()
        
        print("\n" + "=" * 80)
        print("🎉 示例运行完成！")
        print("=" * 80)
        print("📝 使用说明:")
        print("1. 创建 EnhancedCityEngineProcessor 实例")
        print("2. 使用 process_files() 进行第一次处理")
        print("3. 使用 set_parcel_attributes() 设置地块特定属性")
        print("4. 使用 update_parcel_and_recalculate() 重新计算")
        print("5. 使用 get_current_metrics() 获取当前指标")
        
    except Exception as e:
        print(f"❌ 示例运行过程中出现错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 