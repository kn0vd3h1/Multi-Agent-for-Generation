#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Far参数验证脚本
用于确认Far参数是否正确传递到CGA中并生效
"""

import os
import json
import random
from scripts.enhanced_cityengine_processor import EnhancedCityEngineProcessor

def verify_far_parameter():
    """验证Far参数是否正确生效"""
    
    # 设置路径
    shp_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/data_shp/site01_utm_final/site01_utm_final.shp"
    rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/rules/shangye.rpk"
    output_dir = "E:/HKUST/202505_Agent_Urban_Design/far_verification"
    
    print("🔍 Far参数验证脚本")
    print("=" * 60)
    
    # 检查RPK文件
    print(f"📁 检查RPK文件: {rpk_path}")
    if not os.path.exists(rpk_path):
        print(f"❌ RPK文件不存在: {rpk_path}")
        return False
    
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
    
    # 创建测试目录
    os.makedirs(output_dir, exist_ok=True)
    
    # 设置随机种子
    random.seed(42)
    
    # 测试不同的Far值
    far_values = [5.0, 10.0, 15.0, 20.0]
    results = []
    
    print(f"\n🔄 开始测试 {len(far_values)} 个不同的Far值...")
    
    for i, far_val in enumerate(far_values):
        print(f"\n📊 测试 {i+1}/{len(far_values)}: Far = {far_val}")
        
        # 为每个测试创建独立的输出目录
        test_output_dir = os.path.join(output_dir, f"far_{far_val}")
        os.makedirs(test_output_dir, exist_ok=True)
        
        # 创建全新的处理器实例
        processor = EnhancedCityEngineProcessor()
        
        # 重新加载SHP文件
        initial_shapes, parcel_info = processor.load_shp_file(shp_path)
        if not initial_shapes:
            print(f"   ❌ 无法加载SHP文件")
            continue
        
        # 设置基础属性 - 只改变Far值，其他参数固定
        test_attributes = {
            'height': 50.0,
            'Mode': 'Visualization',
            'setback_dis': 25.0,
            'street_jiao': 80.0,
            'street_jiao_1': 80.0,
            'Far': far_val,  # 只改变Far值
            'BD_set_dis_min': 50.0,
            'BD_set_dis_max': 120.0,
            'BD_kuandu': 80.0,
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
        
        # 设置基础属性
        processor.set_base_attributes(test_attributes)
        
        # 验证属性是否正确设置
        print(f"   🔍 验证Far参数设置:")
        print(f"      输入Far值: {far_val}")
        print(f"      处理器base_attributes: {processor.base_attributes.get('Far', 'Not found')}")
        
        # 获取第一个地块的属性进行验证
        if processor.parcel_info:
            first_parcel_attrs = processor.get_parcel_attributes(processor.parcel_info[0]['parcel_id'])
            print(f"      第一个地块Far值: {first_parcel_attrs.get('Far', 'Not found')}")
            
            # 检查所有参数是否正确传递
            all_params_correct = True
            for key, expected_value in test_attributes.items():
                actual_value = first_parcel_attrs.get(key, 'Not found')
                if actual_value != expected_value:
                    print(f"      ❌ {key}: 期望 {expected_value}, 实际 {actual_value}")
                    all_params_correct = False
            
            if all_params_correct:
                print(f"      ✅ 所有参数都正确传递了")
        
        # 生成3D模型并获取报告
        test_metrics = processor.process_files(shp_path, rpk_path, test_output_dir, test_attributes)
        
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
            
            print(f"   📊 结果:")
            print(f"      输入Far: {far_val}")
            print(f"      实际容积率: {calculated_far}")
            print(f"      建筑密度: {building_density}")
            print(f"      总建筑面积: {total_building_area}")
            print(f"      总用地面积: {total_parcel_area}")
            
            # 验证Far参数是否正确生效
            if calculated_far:
                far_ratio = calculated_far / far_val if far_val != 0 else 0
                print(f"      容积率比例: {far_ratio:.2%}")
                
                # 检查是否有异常
                if abs(far_ratio - 1.0) < 0.01:
                    print(f"      ⚠️ 警告: 容积率比例接近1，Far参数可能没有在CGA中生效")
                else:
                    print(f"      ✅ Far参数生效: 容积率比例与输入值有明显差异")
        else:
            print(f"   ❌ 3D模型生成失败")
    
    # 保存测试结果
    test_results_file = os.path.join(output_dir, "far_verification_results.json")
    with open(test_results_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n💾 验证结果已保存到: {test_results_file}")
    
    # 分析结果
    print("\n📊 Far参数验证结果分析:")
    print("输入Far | 实际容积率 | 建筑密度 | 总建筑面积 | 容积率比例 | 状态")
    print("-" * 75)
    
    far_changes = []
    for i, result in enumerate(results):
        far_ratio = result['calculated_far'] / result['input_far'] if result['input_far'] != 0 else 0
        status = "✅ 正常" if abs(far_ratio - 1.0) > 0.01 else "⚠️ 异常"
        print(f"{result['input_far']:7.0f} | {result['calculated_far']:10.4f} | {result['building_density']:8.4f} | {result['total_building_area']:12.0f} | {far_ratio:8.2%} | {status}")
        
        if i > 0:
            prev_far = results[i-1]['calculated_far']
            curr_far = result['calculated_far']
            if abs(curr_far - prev_far) > 0.001:
                far_changes.append(True)
            else:
                far_changes.append(False)
    
    # 总结
    print("\n📋 验证总结:")
    if len(results) > 1:
        first_far = results[0]['calculated_far']
        last_far = results[-1]['calculated_far']
        
        if abs(first_far - last_far) < 0.001:
            print("❌ 问题确认: Far参数没有生效")
            print("   所有测试的容积率都相同，说明CGA规则没有使用Far参数")
            print("\n💡 解决方案:")
            print("   1. 重新导出RPK文件，确保包含最新的CGA规则")
            print("   2. 检查CGA中是否正确使用了Far参数")
            print("   3. 确认CGA中的变量定义是否正确")
            print("   4. 在CityEngine中手动测试Far参数是否有效")
            return False
        else:
            print("✅ Far参数验证通过")
            print(f"   容积率从 {first_far:.4f} 变化到 {last_far:.4f}")
            print("   Far参数在CGA中正确生效")
            return True
    else:
        print("❌ 测试数据不足，无法验证")
        return False

if __name__ == "__main__":
    success = verify_far_parameter()
    if success:
        print("\n🎉 Far参数验证成功！可以继续使用当前RPK文件。")
    else:
        print("\n⚠️ Far参数验证失败！建议重新导出RPK文件。") 