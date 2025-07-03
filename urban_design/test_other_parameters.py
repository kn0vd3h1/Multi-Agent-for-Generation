#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试其他参数是否生效
验证除了Far之外的其他参数（如height、setback_dis等）是否正确工作
"""

import os
import json
import random
from scripts.enhanced_cityengine_processor import EnhancedCityEngineProcessor

def test_other_parameters():
    """测试其他参数是否生效"""
    
    # 设置路径
    shp_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/data_shp/site01_utm_final/site01_utm_final.shp"
    rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/rules/shangye.rpk"
    output_dir = "E:/HKUST/202505_Agent_Urban_Design/other_parameters_test"
    
    print("🔍 测试其他参数是否生效")
    print("=" * 60)
    
    # 创建测试目录
    os.makedirs(output_dir, exist_ok=True)
    
    # 设置随机种子
    random.seed(42)
    
    # 测试不同的参数组合
    test_cases = [
        {
            'name': '基准参数',
            'params': {
                'height': 30.0,
                'Mode': 'Visualization',
                'setback_dis': 15.0,
                'street_jiao': 50.0,
                'Far': 8.0,  # 这个可能不会生效
                'BD_kuandu': 60.0,
                'BD_kaikou': 0.9,
                'gao_per': 0.5,
                'zhong_per': 0.3,
                'di_per': 0.2
            }
        },
        {
            'name': '高建筑',
            'params': {
                'height': 60.0,  # 增加高度
                'Mode': 'Visualization',
                'setback_dis': 15.0,
                'street_jiao': 50.0,
                'Far': 8.0,
                'BD_kuandu': 60.0,
                'BD_kaikou': 0.9,
                'gao_per': 0.5,
                'zhong_per': 0.3,
                'di_per': 0.2
            }
        },
        {
            'name': '大退线',
            'params': {
                'height': 30.0,
                'Mode': 'Visualization',
                'setback_dis': 30.0,  # 增加退线
                'street_jiao': 50.0,
                'Far': 8.0,
                'BD_kuandu': 60.0,
                'BD_kaikou': 0.9,
                'gao_per': 0.5,
                'zhong_per': 0.3,
                'di_per': 0.2
            }
        },
        {
            'name': '高层比例',
            'params': {
                'height': 30.0,
                'Mode': 'Visualization',
                'setback_dis': 15.0,
                'street_jiao': 50.0,
                'Far': 8.0,
                'BD_kuandu': 60.0,
                'BD_kaikou': 0.9,
                'gao_per': 0.8,  # 增加高层比例
                'zhong_per': 0.15,
                'di_per': 0.05
            }
        }
    ]
    
    results = []
    
    for i, test_case in enumerate(test_cases):
        print(f"\n📊 测试 {i+1}/{len(test_cases)}: {test_case['name']}")
        
        # 为每个测试创建独立的输出目录
        test_output_dir = os.path.join(output_dir, f"test_{i+1}_{test_case['name']}")
        os.makedirs(test_output_dir, exist_ok=True)
        
        # 创建全新的处理器实例
        processor = EnhancedCityEngineProcessor()
        
        # 重新加载SHP文件
        initial_shapes, parcel_info = processor.load_shp_file(shp_path)
        if not initial_shapes:
            print(f"   ❌ 无法加载SHP文件")
            continue
        
        # 设置基础属性
        processor.set_base_attributes(test_case['params'])
        
        # 验证属性是否正确设置
        print(f"   🔍 验证参数设置:")
        for key, value in test_case['params'].items():
            actual_value = processor.base_attributes.get(key, 'Not found')
            if actual_value == value:
                print(f"      ✅ {key}: {actual_value}")
            else:
                print(f"      ❌ {key}: 期望 {value}, 实际 {actual_value}")
        
        # 生成3D模型并获取报告
        test_metrics = processor.process_files(shp_path, rpk_path, test_output_dir, test_case['params'])
        
        if test_metrics:
            calculated_far = test_metrics.get('floor_area_ratio', None)
            building_density = test_metrics.get('building_density', None)
            total_building_area = test_metrics.get('total_building_area', None)
            total_parcel_area = test_metrics.get('total_parcel_area', None)
            
            results.append({
                'test_name': test_case['name'],
                'params': test_case['params'],
                'calculated_far': calculated_far,
                'building_density': building_density,
                'total_building_area': total_building_area,
                'total_parcel_area': total_parcel_area
            })
            
            print(f"   📊 结果:")
            print(f"      容积率: {calculated_far}")
            print(f"      建筑密度: {building_density}")
            print(f"      总建筑面积: {total_building_area}")
            print(f"      总用地面积: {total_parcel_area}")
        else:
            print(f"   ❌ 3D模型生成失败")
    
    # 保存测试结果
    test_results_file = os.path.join(output_dir, "other_parameters_test_results.json")
    with open(test_results_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n💾 测试结果已保存到: {test_results_file}")
    
    # 分析结果
    print("\n📊 其他参数测试结果分析:")
    print("测试名称 | 容积率 | 建筑密度 | 总建筑面积 | 状态")
    print("-" * 65)
    
    for i, result in enumerate(results):
        if i > 0:
            prev_far = results[i-1]['calculated_far']
            curr_far = result['calculated_far']
            prev_area = results[i-1]['total_building_area']
            curr_area = result['total_building_area']
            
            # 检查是否有变化
            far_changed = abs(curr_far - prev_far) > 0.001
            area_changed = abs(curr_area - prev_area) > 1
            
            if far_changed or area_changed:
                status = "✅ 有变化"
            else:
                status = "⚠️ 无变化"
        else:
            status = "基准"
        
        print(f"{result['test_name']:8} | {result['calculated_far']:6.4f} | {result['building_density']:8.4f} | {result['total_building_area']:12.0f} | {status}")
    
    # 总结
    print("\n📋 总结:")
    if len(results) > 1:
        # 检查建筑面积是否有变化
        first_area = results[0]['total_building_area']
        last_area = results[-1]['total_building_area']
        
        if abs(first_area - last_area) > 1:
            print("✅ 其他参数测试通过")
            print("   建筑面积有变化，说明某些参数在CGA中生效了")
            print("   建议:")
            print("   1. 继续使用当前RPK文件进行其他参数的调节")
            print("   2. 如果需要调节Far参数，需要重新导出RPK")
        else:
            print("❌ 其他参数测试失败")
            print("   所有测试的建筑面积都相同，说明CGA可能没有使用这些参数")
            print("   建议:")
            print("   1. 检查CGA文件是否正确")
            print("   2. 重新导出RPK文件")
    else:
        print("❌ 测试数据不足，无法验证")

if __name__ == "__main__":
    test_other_parameters() 