import os
import json
import random
from scripts.enhanced_cityengine_processor import EnhancedCityEngineProcessor

# 设置路径
shp_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/data_shp/site01_utm_final/site01_utm_final.shp"
rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/rules/shangye.rpk"
output_dir = "E:/HKUST/202505_Agent_Urban_Design/test_all_parameters"

print("🔍 检查所有参数是否正确传递到CGA中")
print("=" * 60)

# 创建测试目录
os.makedirs(output_dir, exist_ok=True)

# 设置随机种子
random.seed(42)

# 生成测试参数
test_attributes = {
    'height': 50.0,  # 明显不同的值
    'Mode': 'Visualization',
    'setback_dis': 25.0,  # 明显不同的值
    'street_jiao': 80.0,  # 明显不同的值
    'street_jiao_1': 80.0,
    'Far': 15.0,  # 明显不同的值
    'BD_set_dis_min': 50.0,  # 明显不同的值
    'BD_set_dis_max': 120.0,  # 明显不同的值
    'BD_kuandu': 80.0,  # 明显不同的值
    'BD_kaikou': 0.95,  # 明显不同的值
    'BD_gaocen_kaundu': 80.0,  # 明显不同的值
    'BD_gaocen_shengdu': 80.0,  # 明显不同的值
    'BD_gaocen_site': 1000.0,  # 明显不同的值
    'gao_per': 0.7,  # 明显不同的值
    'zhong_per': 0.2,  # 明显不同的值
    'di_per': 0.1,  # 明显不同的值
    'BD_dicen_chang': 200.0,  # 明显不同的值
    'BD_dicen_kuan': 200.0,  # 明显不同的值
}

print("📋 测试参数设置:")
for key, value in test_attributes.items():
    print(f"   {key}: {value}")

print("\n🔄 开始测试参数传递...")

# 创建处理器实例
processor = EnhancedCityEngineProcessor()

# 加载SHP文件
initial_shapes, parcel_info = processor.load_shp_file(shp_path)
if not initial_shapes:
    print("❌ 无法加载SHP文件")
    exit(1)

# 设置基础属性
processor.set_base_attributes(test_attributes)

# 验证属性设置
print("\n🔍 验证参数设置:")
print(f"   处理器base_attributes: {processor.base_attributes}")

# 获取第一个地块的属性
if processor.parcel_info:
    first_parcel_attrs = processor.get_parcel_attributes(processor.parcel_info[0]['parcel_id'])
    print(f"   第一个地块所有属性: {first_parcel_attrs}")
    
    # 检查每个参数是否正确传递
    print("\n📊 参数传递检查:")
    for key, expected_value in test_attributes.items():
        actual_value = first_parcel_attrs.get(key, 'Not found')
        if actual_value == expected_value:
            print(f"   ✅ {key}: {actual_value}")
        else:
            print(f"   ❌ {key}: 期望 {expected_value}, 实际 {actual_value}")

# 生成3D模型
print("\n🔄 生成3D模型...")
metrics = processor.process_files(shp_path, rpk_path, output_dir, test_attributes)

if metrics:
    print("\n📊 生成的指标:")
    for key, value in metrics.items():
        print(f"   {key}: {value}")
    
    # 检查关键指标是否有变化
    print("\n🔍 关键指标分析:")
    floor_area_ratio = metrics.get('floor_area_ratio', None)
    building_density = metrics.get('building_density', None)
    total_building_area = metrics.get('total_building_area', None)
    
    print(f"   容积率: {floor_area_ratio}")
    print(f"   建筑密度: {building_density}")
    print(f"   总建筑面积: {total_building_area}")
    
    # 检查是否有异常
    if floor_area_ratio and abs(floor_area_ratio - 1.2427) < 0.001:
        print("   ⚠️ 警告: 容积率仍然是1.2427，说明参数可能没有生效")
    
    # 保存详细报告
    report = {
        'test_attributes': test_attributes,
        'processor_base_attributes': processor.base_attributes,
        'first_parcel_attributes': first_parcel_attrs if processor.parcel_info else None,
        'generated_metrics': metrics,
        'parameter_check': {
            key: {
                'expected': test_attributes[key],
                'actual': first_parcel_attrs.get(key, 'Not found'),
                'status': '✅' if first_parcel_attrs.get(key) == test_attributes[key] else '❌'
            }
            for key in test_attributes.keys()
        }
    }
    
    report_path = os.path.join(output_dir, "parameter_test_report.json")
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)
    
    print(f"\n💾 详细报告已保存到: {report_path}")
    
    # 总结
    print("\n📋 总结:")
    passed_params = sum(1 for key in test_attributes.keys() 
                       if first_parcel_attrs.get(key) == test_attributes[key])
    total_params = len(test_attributes)
    
    print(f"   参数传递成功率: {passed_params}/{total_params} ({passed_params/total_params*100:.1f}%)")
    
    if passed_params == total_params:
        print("   ✅ 所有参数都正确传递了")
    else:
        print("   ❌ 部分参数没有正确传递")
        print("   💡 建议检查RPK中的CGA是否使用了这些参数")
        
else:
    print("❌ 3D模型生成失败")

print("\n" + "=" * 60)
print("💡 建议:")
print("1. 如果所有参数都没有传递成功，说明RPK中的CGA没有使用这些参数")
print("2. 需要检查CGA文件中是否定义了这些attr变量")
print("3. 如果CGA中定义了这些变量，需要重新导出RPK")
print("4. 如果CGA中没有定义这些变量，需要在CGA中添加相应的attr定义") 