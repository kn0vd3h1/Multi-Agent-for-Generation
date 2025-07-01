#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CityEngine SDK Python处理器
使用PyPRT库处理SHP和RPK文件，生成3D模型并获取报告数据
参考: https://github.com/Esri/pyprt-examples.git
"""

import os
import sys
import json
import random
from pathlib import Path
import pyprt
import geopandas as gpd
from shapely.geometry import Polygon
import numpy as np

class CityEngineProcessor:
    def __init__(self):
        """初始化CityEngine处理器"""
        self.initialized = False
        try:
            # 新版本PyPRT会自动初始化
            self.initialized = True
            print("✅ PyPRT初始化成功")
        except Exception as e:
            print(f"❌ PyPRT初始化失败: {e}")
    
    def load_shp_file(self, shp_path):
        """
        加载SHP文件并转换为PyPRT初始形状
        
        Args:
            shp_path (str): SHP文件路径
            
        Returns:
            tuple: (初始形状列表, 地块信息列表)
        """
        try:
            # 检查SHP文件是否存在
            if not os.path.exists(shp_path):
                print(f"❌ SHP文件不存在: {shp_path}")
                return [], []
            
            # 检查是否缺少SHX文件
            shx_path = shp_path.replace('.shp', '.shx')
            if not os.path.exists(shx_path):
                print(f"❌ 缺少SHX文件: {shx_path}")
                print("   请确保SHP文件包含完整的Shapefile格式文件集(.shp, .shx, .dbf, .prj)")
                return [], []
            
            # 使用geopandas读取SHP文件
            gdf = gpd.read_file(shp_path)
            print(f"✅ 成功加载SHP文件: {shp_path}")
            print(f"   包含 {len(gdf)} 个要素")
            print(f"   坐标系统: {gdf.crs}")
            
            # 打印属性字段信息
            print(f"   属性字段: {list(gdf.columns)}")
            
            # 检查是否需要坐标转换
            if gdf.crs and 'EPSG:32649' in str(gdf.crs):
                print("🔄 检测到UTM坐标系，转换为局部坐标系...")
                # 获取边界框
                bounds = gdf.total_bounds
                min_x, min_y = bounds[0], bounds[1]
                print(f"   原始边界: {bounds}")
                print(f"   偏移量: X={min_x:.2f}, Y={min_y:.2f}")
                
                # 转换为局部坐标系（相对于边界框左下角）
                gdf_local = gdf.copy()
                gdf_local['geometry'] = gdf_local.translate(-min_x, -min_y)
                
                # 更新边界框
                bounds_local = gdf_local.total_bounds
                print(f"   转换后边界: {bounds_local}")
            else:
                gdf_local = gdf
                min_x, min_y = 0, 0
            
            initial_shapes = []
            parcel_info = []  # 存储地块信息
            
            for idx, row in gdf_local.iterrows():
                geom = row.geometry
                if geom.geom_type == 'Polygon':
                    coords = list(geom.exterior.coords)
                    if coords[0] == coords[-1]:
                        coords = coords[:-1]
                    coords_3d = []
                    for x, y in coords:
                        coords_3d.extend([x, y, 0.0])
                    try:
                        initial_shape = pyprt.InitialShape(coords_3d)
                        initial_shapes.append(initial_shape)
                        
                        # 保存地块信息
                        parcel_data = {
                            'parcel_id': idx,  # 地块ID
                            'original_index': idx,  # 原始索引
                            'area': geom.area,  # 地块面积
                            'centroid': (geom.centroid.x, geom.centroid.y),  # 地块中心点
                            'bounds': geom.bounds,  # 地块边界框
                            'attributes': {}  # 地块属性
                        }
                        
                        # 保存所有属性字段（除了geometry）
                        for col in gdf_local.columns:
                            if col != 'geometry':
                                parcel_data['attributes'][col] = row[col]
                        
                        parcel_info.append(parcel_data)
                        print(f"   ✅ 要素 {idx}: 转换成功 ({len(coords)} 个点, 面积: {geom.area:.2f})")
                    except Exception as e:
                        print(f"   ❌ 要素 {idx}: 转换失败 - {e}")
                        continue
                    
            print(f"✅ 成功转换了 {len(initial_shapes)} 个初始形状")
            if min_x != 0 or min_y != 0:
                print(f"   坐标已偏移: X-{min_x:.2f}, Y-{min_y:.2f}")
            return initial_shapes, parcel_info
            
        except Exception as e:
            print(f"❌ 加载SHP文件失败: {e}")
            import traceback
            traceback.print_exc()
            return [], []
    
    def generate_3d_model_with_reports(self, initial_shapes, parcel_info, rpk_path, output_dir, attributes=None):
        """
        生成3D模型并获取报告数据（建筑密度、容积率等）
        
        Args:
            initial_shapes (list): 初始形状列表
            parcel_info (list): 地块信息列表
            rpk_path (str): RPK文件路径
            output_dir (str): 输出目录
            attributes (dict): 属性参数，如果为None则使用默认属性
            
        Returns:
            tuple: (bool, dict, dict) - 是否成功，报告数据字典，模型-地块对应关系
        """
        if not self.initialized:
            print("❌ PyPRT未初始化")
            return False, {}, {}
        
        try:
            # 检查RPK文件是否存在
            if not os.path.exists(rpk_path):
                print(f"❌ RPK文件不存在: {rpk_path}")
                return False, {}, {}
            
            # 创建输出目录
            os.makedirs(output_dir, exist_ok=True)
            
            # 使用PyEncoder获取报告数据
            encoder_id = "com.esri.pyprt.PyEncoder"
            encoder_options = {
                'emitGeometry': True,
                'emitReport': True  # 启用报告数据输出
            }
            
            # 设置属性 - 根据CGA规则设置
            if attributes is None:
                # 使用CGA中定义的默认属性
                default_attributes = {
                    'height': 30.0  # 对应CGA中的 attr height = 30
                }
            else:
                default_attributes = attributes
            
            # 为每个初始形状创建属性字典
            shape_attributes = [default_attributes for _ in initial_shapes]
            
            print("🔄 正在生成3D模型并获取报告数据...")
            print(f"   RPK文件: {rpk_path}")
            print(f"   初始形状数量: {len(initial_shapes)}")
            print(f"   地块信息数量: {len(parcel_info)}")
            print(f"   编码器: {encoder_id}")
            print(f"   输出目录: {output_dir}")
            print(f"   使用属性: {default_attributes}")
            
            # 使用PyEncoder生成模型和报告
            model_generator = pyprt.ModelGenerator(initial_shapes)
            models = model_generator.generate_model(shape_attributes, rpk_path, encoder_id, encoder_options)
            print(f"✅ 生成了 {len(models)} 个模型")
            
            # 收集报告数据和模型-地块对应关系
            all_reports = {}
            model_parcel_mapping = {}
            
            for i, model in enumerate(models):
                if model:
                    try:
                        report = model.get_report()
                        print(f"📊 模型 {i} 报告数据:")
                        for key, value in report.items():
                            print(f"   {key}: {value}")
                        all_reports[f"model_{i}"] = report
                        
                        # 建立模型-地块对应关系
                        if i < len(parcel_info):
                            model_parcel_mapping[f"model_{i}"] = {
                                'parcel_id': parcel_info[i]['parcel_id'],
                                'parcel_info': parcel_info[i],
                                'model_index': i
                            }
                            print(f"   🏗️ 模型 {i} 对应地块 {parcel_info[i]['parcel_id']}")
                        else:
                            print(f"   ⚠️ 模型 {i} 没有对应的地块信息")
                            
                    except Exception as e:
                        print(f"❌ 获取模型 {i} 报告数据失败: {e}")
            
            # 使用OBJ编码器生成OBJ文件，并重命名以包含地块ID
            obj_encoder_id = "com.esri.prt.codecs.OBJEncoder"
            
            # 为每个地块生成单独的OBJ文件
            for i, (initial_shape, parcel_data) in enumerate(zip(initial_shapes, parcel_info)):
                parcel_id = parcel_data['parcel_id']
                obj_encoder_options = {
                    'outputPath': output_dir,
                    'baseName': f'parcel_{parcel_id}_model_{i}'
                }
                
                # 为单个地块生成模型
                single_model_generator = pyprt.ModelGenerator([initial_shape])
                single_attributes = [default_attributes]
                single_models = single_model_generator.generate_model(single_attributes, rpk_path, obj_encoder_id, obj_encoder_options)
                
                if single_models and single_models[0]:
                    print(f"✅ 生成地块 {parcel_id} 的OBJ文件")
            
            # 检查输出文件
            import glob
            obj_files = glob.glob(os.path.join(output_dir, "*.obj"))
            if obj_files:
                print(f"✅ 成功生成OBJ文件:")
                for obj_file in obj_files:
                    file_size = os.path.getsize(obj_file)
                    print(f"   - {os.path.basename(obj_file)} ({file_size} 字节)")
                
                # 保存模型-地块对应关系到JSON文件
                mapping_file = os.path.join(output_dir, "model_parcel_mapping.json")
                with open(mapping_file, 'w', encoding='utf-8') as f:
                    json.dump(model_parcel_mapping, f, ensure_ascii=False, indent=2, default=str)
                print(f"💾 模型-地块对应关系已保存到: {mapping_file}")
                
                return True, all_reports, model_parcel_mapping
            else:
                print("❌ 没有找到生成的OBJ文件")
                return False, all_reports, model_parcel_mapping
            
        except Exception as e:
            print(f"❌ 生成3D模型失败: {e}")
            import traceback
            traceback.print_exc()
            return False, {}, {}
    
    def generate_3d_model(self, initial_shapes, rpk_path, output_dir, attributes=None):
        """
        生成3D模型（保持向后兼容）
        
        Args:
            initial_shapes (list): 初始形状列表
            rpk_path (str): RPK文件路径
            output_dir (str): 输出目录
            attributes (dict): 属性参数，如果为None则使用默认属性
            
        Returns:
            bool: 是否成功
        """
        # 创建空的parcel_info用于向后兼容
        parcel_info = [{'parcel_id': i, 'attributes': {}} for i in range(len(initial_shapes))]
        success, _, _ = self.generate_3d_model_with_reports(initial_shapes, parcel_info, rpk_path, output_dir, attributes)
        return success
    
    def extract_building_metrics(self, reports):
        """
        从报告数据中提取建筑密度和容积率
        
        Args:
            reports (dict): 报告数据字典
            
        Returns:
            dict: 包含建筑密度和容积率的字典
        """
        metrics = {
            'building_density': None,  # 建筑密度
            'floor_area_ratio': None,  # 容积率
            'total_building_area': None,  # 总建筑面积
            'total_parcel_area': None,  # 总用地面积
            'average_building_height': None,  # 平均建筑高度
            'raw_reports': reports  # 原始报告数据
        }
        
        try:
            # 合并所有模型的报告数据
            combined_report = {}
            model_count = len(reports)
            
            for model_name, report in reports.items():
                for key, value in report.items():
                    if key.endswith('_sum'):
                        base_key = key[:-4]  # 移除 '_sum' 后缀
                        if base_key not in combined_report:
                            combined_report[base_key] = 0
                        combined_report[base_key] += value
                    elif key.endswith('_avg'):
                        base_key = key[:-4]  # 移除 '_avg' 后缀
                        if base_key not in combined_report:
                            combined_report[base_key] = 0
                        combined_report[base_key] += value
            
            print("📊 合并后的报告数据:")
            for key, value in combined_report.items():
                print(f"   {key}: {value}")
            
            # 提取建筑密度 (根据您的CGA规则中的字段名)
            # 假设您的CGA规则中有以下report字段：
            # report("建筑密度", JZMD)
            # report("建筑底面积", sum(comp(f) { isTagged("LayoutBD_1"): geometry.area }))
            # report("总用地面积", ZYDMJ)
            
            # 尝试不同的可能的字段名
            building_density_keys = ['建筑密度', 'Building Density', 'building_density', 'JZMD']
            building_area_keys = ['建筑底面积', 'Building Area', 'building_area', 'LayoutBD_1_sum']
            parcel_area_keys = ['总用地面积', 'Parcel Area', 'parcel_area', 'ZYDMJ', 'Parcel Area.0_sum']
            building_height_keys = ['Building Height', 'building_height', 'Building Height.0_sum']
            
            # 查找建筑密度 - 优先使用平均值
            for key in building_density_keys:
                if key in combined_report:
                    # 如果是累计值，计算平均值
                    if model_count > 1:
                        metrics['building_density'] = combined_report[key] / model_count
                        print(f"✅ 找到建筑密度(平均值): {key} = {metrics['building_density']} (累计值: {combined_report[key]}, 模型数: {model_count})")
                    else:
                        metrics['building_density'] = combined_report[key]
                        print(f"✅ 找到建筑密度: {key} = {metrics['building_density']}")
                    break
            
            # 查找建筑面积
            for key in building_area_keys:
                if key in combined_report:
                    metrics['total_building_area'] = combined_report[key]
                    print(f"✅ 找到建筑面积: {key} = {metrics['total_building_area']}")
                    break
            
            # 查找用地面积
            for key in parcel_area_keys:
                if key in combined_report:
                    metrics['total_parcel_area'] = combined_report[key]
                    print(f"✅ 找到用地面积: {key} = {metrics['total_parcel_area']}")
                    break
            
            # 查找建筑高度
            for key in building_height_keys:
                if key in combined_report:
                    metrics['average_building_height'] = combined_report[key]
                    print(f"✅ 找到建筑高度: {key} = {metrics['average_building_height']}")
                    break
            
            # 计算容积率 (建筑面积 * 平均层数 / 用地面积)
            # 假设平均层数为3层，您可以根据实际情况调整
            if (metrics['total_building_area'] is not None and 
                metrics['total_parcel_area'] is not None and 
                metrics['total_parcel_area'] > 0):
                
                # 如果有建筑高度数据，可以估算层数
                if metrics['average_building_height'] is not None:
                    # 假设每层3米
                    avg_floors = metrics['average_building_height'] / 3.0
                else:
                    # 默认3层
                    avg_floors = 3.0
                
                metrics['floor_area_ratio'] = (metrics['total_building_area'] * avg_floors) / metrics['total_parcel_area']
                print(f"✅ 计算容积率: {metrics['floor_area_ratio']:.4f}")
            
            # 如果没有直接找到建筑密度，尝试计算
            if (metrics['building_density'] is None and 
                metrics['total_building_area'] is not None and 
                metrics['total_parcel_area'] is not None and 
                metrics['total_parcel_area'] > 0):
                
                metrics['building_density'] = metrics['total_building_area'] / metrics['total_parcel_area']
                print(f"✅ 计算建筑密度: {metrics['building_density']:.4f}")
            
            return metrics
            
        except Exception as e:
            print(f"❌ 提取建筑指标失败: {e}")
            import traceback
            traceback.print_exc()
            return metrics
    
    def process_files(self, shp_path, rpk_path, output_dir, attributes=None):
        """
        处理SHP和RPK文件
        
        Args:
            shp_path (str): SHP文件路径
            rpk_path (str): RPK文件路径
            output_dir (str): 输出目录
            attributes (dict): 属性参数
            
        Returns:
            dict: 包含建筑指标和模型-地块对应关系的字典
        """
        print("🚀 开始处理CityEngine文件...")
        
        # 加载SHP文件
        initial_shapes, parcel_info = self.load_shp_file(shp_path)
        if not initial_shapes:
            print("❌ 没有可用的初始形状")
            return {}
        
        # 生成3D模型并获取报告数据
        success, reports, model_parcel_mapping = self.generate_3d_model_with_reports(initial_shapes, parcel_info, rpk_path, output_dir, attributes)
        
        if success:
            print("🎉 处理完成！")
            
            # 提取建筑指标
            metrics = self.extract_building_metrics(reports)
            
            # 添加模型-地块对应关系到返回结果
            metrics['model_parcel_mapping'] = model_parcel_mapping
            metrics['parcel_info'] = parcel_info
            
            # 打印结果
            print("\n📊 建筑指标统计:")
            print(f"   建筑密度: {metrics['building_density']:.4f}" if metrics['building_density'] is not None else "   建筑密度: 未获取")
            print(f"   容积率: {metrics['floor_area_ratio']:.4f}" if metrics['floor_area_ratio'] is not None else "   容积率: 未获取")
            print(f"   总建筑面积: {metrics['total_building_area']:.2f}" if metrics['total_building_area'] is not None else "   总建筑面积: 未获取")
            print(f"   总用地面积: {metrics['total_parcel_area']:.2f}" if metrics['total_parcel_area'] is not None else "   总用地面积: 未获取")
            print(f"   平均建筑高度: {metrics['average_building_height']:.2f}" if metrics['average_building_height'] is not None else "   平均建筑高度: 未获取")
            
            # 打印模型-地块对应关系
            print("\n🏗️ 模型-地块对应关系:")
            for model_key, mapping in model_parcel_mapping.items():
                parcel_id = mapping['parcel_id']
                parcel_data = mapping['parcel_info']
                print(f"   {model_key} -> 地块 {parcel_id} (面积: {parcel_data['area']:.2f}, 中心点: {parcel_data['centroid']})")
            
            # 保存指标到JSON文件
            metrics_file = os.path.join(output_dir, "building_metrics.json")
            with open(metrics_file, 'w', encoding='utf-8') as f:
                json.dump(metrics, f, ensure_ascii=False, indent=2, default=str)
            print(f"💾 建筑指标已保存到: {metrics_file}")
            
            return metrics
        else:
            print("❌ 处理失败")
            return {}

def create_simple_rpk_from_cga(cga_path, output_rpk_path):
    """
    从CGA文件创建简单的RPK文件（临时解决方案）
    注意：这只是一个示例，实际使用中应该用CityEngine GUI导出RPK
    """
    print(f"⚠️  注意：CGA文件需要转换为RPK格式")
    print(f"   请使用CityEngine GUI将 {cga_path} 导出为RPK文件")
    print(f"   或者使用示例数据中的RPK文件")
    return False

def main():
    """主函数"""
    print("🏙️ CityEngine SDK Python处理器")
    print("=" * 50)
    
    # 创建处理器
    processor = CityEngineProcessor()
    
    if not processor.initialized:
        print("❌ 无法初始化PyPRT，请检查安装")
        return
    
    # 给定路径
    shp_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/data_shp/site01_utm_final/site01_utm_final.shp"
    
    # 使用官方示例的RPK文件进行测试
    # rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/cityengine-sdk/data/candler.rpk"
    rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/data/shangye.rpk"
    # rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/data/shangye.cga"
    output_dir = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images"
    

    #  动态参数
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


    # 使用简化的属性（只保留必要的）todo
    attributes = {
        'height': 30.0,  # 对应CGA中的 attr height = 30
        'Mode': 'Visualization',

        # 'jiejiao_color': '#000000',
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
    
    print("🔄 开始处理文件...")
    print(f"   使用官方示例RPK: {rpk_path}")
    print(f"   使用简化属性: {attributes}")
    # print("   ⚠️  注意：这是测试版本，使用candler.rpk的规则")
    # print("   要使用你的CGA规则，请在CityEngine中正确导出RPK文件")
    print("   ⚠️  注意: 使用shangye.rpk的规则")
    
    # 处理文件
    processor.process_files(shp_path, rpk_path, output_dir, attributes)

if __name__ == "__main__":
    main() 