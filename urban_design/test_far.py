    # 测试不同的Far值（可选）
    def test_far_values(rpk_path, result_dir, shp_path):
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
        

    ## 在main里面测试结果
        # 保存测试结果
        test_results_file = os.path.join(result_dir, "far_test_results.json")
        with open(test_results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2, default=str)
        print(f"\n💾 Far参数测试结果已保存到: {test_results_file}")
        
        # 打印汇总表格
        print("\n📊 Far参数测试汇总:")
        print("输入Far | 实际容积率 | 建筑密度 | 总建筑面积 | 容积率比例 | 状态")
        print("-" * 75)
        for i, result in enumerate(results):
            far_ratio = result['calculated_far'] / result['input_far'] if result['input_far'] != 0 else 0
            status = "✅ 正常" if abs(far_ratio - 1.0) > 0.01 else "⚠️ 异常"
            print(f"{result['input_far']:7.0f} | {result['calculated_far']:10.4f} | {result['building_density']:8.4f} | {result['total_building_area']:12.0f} | {far_ratio:8.2%} | {status}")
        
        # 分析结果
        if len(results) > 1:
            first_far = results[0]['calculated_far']
            last_far = results[-1]['calculated_far']
            if abs(first_far - last_far) < 0.001:
                print(f"\n❌ 问题确认: 所有Far值测试的容积率都相同 ({first_far:.4f})")
                print("   这说明CGA规则没有使用Far参数，或者Far参数被其他因素覆盖")
                print("   建议检查:")
                print("   1. RPK中的CGA是否是最新版本")
                print("   2. CGA中是否有硬编码的值覆盖Far")
                print("   3. CGA中的其他变量(ZYDMJ, GCYDMJ等)是否正确")
            else:
                print(f"\n✅ Far参数测试正常: 容积率从 {first_far:.4f} 变化到 {last_far:.4f}")
        
        return results
    
    # 如果需要测试多个Far值，取消下面的注释
    # far_test_results = test_far_values()

    # 测试Far参数
    print("\n" + "="*60)
    print("🧪 开始Far参数测试")
    print("="*60)
    far_test_results = test_far_values(rpk_path, result_dir, shp_path)
    
    print("\n" + "="*60)
    print("✅ Far参数测试完成")
    print("="*60)
    
    # 分析测试结果
    if far_test_results:
        print("\n📊 Far参数测试结果分析:")
        first_far = far_test_results[0]['calculated_far']
        last_far = far_test_results[-1]['calculated_far']
        
        if abs(first_far - last_far) < 0.001:
            print("❌ 问题确认: Far参数没有生效")
            print("   建议解决方案:")
            print("   1. 重新导出RPK文件，确保包含最新的CGA规则")
            print("   2. 检查CGA中是否正确使用了Far参数")
            print("   3. 确认CGA中的变量定义是否正确")
            
            # 如果Far参数没有生效，建议用户重新导出RPK
            print("\n🔄 建议重新导出RPK文件:")
            print("   1. 在CityEngine中打开CGA文件")
            print("   2. 确认CGA中使用了Far参数")
            print("   3. 使用 File → Export → Export Rule Package 导出新的RPK")
            print("   4. 使用新的RPK文件路径重新测试")
            
            # 继续运行主程序，但使用测试中成功的参数
            print("\n🔄 使用测试中成功的参数继续运行主程序...")
            print("   注意: Far参数可能不会生效，但其他参数（如height、setback_dis等）可能有效")
        else:
            print("✅ Far参数测试正常，继续运行主程序...")
    else:
        print("❌ Far参数测试失败，检查RPK文件")
        import sys
        sys.exit(1)



    
    # 计算容积率差异
    if calculated_far and input_far:
        far_difference = calculated_far - input_far
        far_ratio = calculated_far / input_far if input_far != 0 else 0
        print(f"   容积率差异: {far_difference:+.4f}")
        print(f"   容积率比例: {far_ratio:.2%}")
        
        # 检查Far参数是否生效
        if abs(far_ratio - 1.0) < 0.01:
            print(f"   ⚠️ 警告: 容积率比例接近1，Far参数可能没有在CGA中生效")
        else:
            print(f"   ✅ Far参数生效: 容积率比例与输入值有明显差异")
    
    # 验证计算
    if total_building_area and total_parcel_area and total_parcel_area > 0:
        manual_far = total_building_area / total_parcel_area
        print(f"   手动验证容积率: {manual_far:.4f}")
        if calculated_far:
            print(f"   计算差异: {abs(manual_far - calculated_far):.6f}")
    
