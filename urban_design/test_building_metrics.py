#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试建筑指标获取功能
"""

import os
import sys
import json
import random
from pathlib import Path

# 添加当前目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)

from scripts.cityengine_processor import CityEngineProcessor

def test_building_metrics():
    """测试建筑指标获取功能"""
    print("🧪 测试建筑指标获取功能")
    print("=" * 50)
    
    # 创建处理器
    processor = CityEngineProcessor()
    
    if not processor.initialized:
        print("❌ 无法初始化PyPRT，请检查安装")
        return
    
    # 给定路径
    shp_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/data_shp/site01_utm_final/site01_utm_final.shp"
    rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/data/shangye.rpk"
    output_dir = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images/test_metrics"
    
    # 动态参数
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
    BD_gaocen_kaundu = random.uniform(30,100)
    gao_per = random.uniform(0.4,0.7)
    zhong_per = random.uniform(0,1-gao_per)
    di_per = 1 - gao_per - zhong_per
    BD_dicen_chang = random.uniform(80,300)
    BD_dicen_kuan = random.uniform(80,300)

    # 使用简化的属性
    attributes = {
        'height': 30.0,  # 对应CGA中的 attr height = 30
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
        'BD_gaocen_kaundu': BD_gaocen_kaundu,
        'gao_per': gao_per,
        'zhong_per': zhong_per,
        'di_per': di_per,
        'BD_dicen_chang': BD_dicen_chang,
        'BD_dicen_kuan': BD_dicen_kuan,
    }
    
    print("🔄 开始测试...")
    print(f"   使用RPK: {rpk_path}")
    print(f"   使用属性: {attributes}")
    
    # 处理文件并获取建筑指标
    building_metrics = processor.process_files(shp_path, rpk_path, output_dir, attributes)
    
    if building_metrics:
        print("\n✅ 测试成功！")
        print("\n📊 建筑指标结果:")
        print(f"   建筑密度: {building_metrics.get('building_density', 'N/A')}")
        print(f"   容积率: {building_metrics.get('floor_area_ratio', 'N/A')}")
        print(f"   总建筑面积: {building_metrics.get('total_building_area', 'N/A')}")
        print(f"   总用地面积: {building_metrics.get('total_parcel_area', 'N/A')}")
        print(f"   平均建筑高度: {building_metrics.get('average_building_height', 'N/A')}")
        
        # 保存详细结果
        result_file = os.path.join(output_dir, "test_results.json")
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump({
                'attributes': attributes,
                'building_metrics': building_metrics
            }, f, ensure_ascii=False, indent=2)
        print(f"💾 详细结果已保存到: {result_file}")
        
        # 分析原始报告数据
        if 'raw_reports' in building_metrics:
            print("\n🔍 原始报告数据分析:")
            raw_reports = building_metrics['raw_reports']
            for model_name, report in raw_reports.items():
                print(f"\n   {model_name}:")
                for key, value in report.items():
                    print(f"     {key}: {value}")
    else:
        print("❌ 测试失败，未获取到建筑指标")

if __name__ == "__main__":
    test_building_metrics() 