#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强版CityEngine SDK Python处理器
支持按地块修改属性并重新计算建筑指标
"""

import os
import sys
import json
import random
import copy
from pathlib import Path
import pyprt
import geopandas as gpd
from shapely.geometry import Polygon
import numpy as np
from typing import Dict, List, Tuple, Optional, Union

class EnhancedCityEngineProcessor:
    def __init__(self):
        """初始化增强版CityEngine处理器"""
        self.initialized = False
        self.parcel_info = []  # 地块信息
        self.initial_shapes = []  # 初始形状
        self.base_attributes = {}  # 基础属性
        self.parcel_attributes = {}  # 地块特定属性
        self.current_metrics = {}  # 当前指标
        self.history_metrics = []  # 历史指标记录
        
        try:
            self.initialized = True
            print("✅ 增强版PyPRT初始化成功")
        except Exception as e:
            print(f"❌ PyPRT初始化失败: {e}")
    
    def check_rpk_reports(self, rpk_path: str) -> None:
        """
        检查RPK文件中的报告配置
        
        Args:
            rpk_path (str): RPK文件路径
        """
        try:
            print(f"🔍 检查RPK文件报告配置: {rpk_path}")
            
            # 创建一个简单的测试形状
            test_shape = pyprt.InitialShape([0, 0, 0, 10, 0, 0, 10, 10, 0, 0, 10, 0])
            test_attributes = [{'height': 30.0, 'Mode': 'Visualization'}]
            
            # 使用PyEncoder测试报告
            encoder_id = "com.esri.pyprt.PyEncoder"
            encoder_options = {
                'emitGeometry': True,
                'emitReport': True
            }
            
            print("🔄 测试PyEncoder报告生成...")
            model_generator = pyprt.ModelGenerator([test_shape])
            models = model_generator.generate_model(test_attributes, rpk_path, encoder_id, encoder_options)
            
            if models and models[0]:
                test_report = models[0].get_report()
                if test_report:
                    print(f"✅ PyEncoder报告测试成功，报告内容: {test_report}")
                    print(f"   报告字段: {list(test_report.keys())}")
                else:
                    print("⚠️ PyEncoder报告为空")
            else:
                print("❌ PyEncoder模型生成失败")
            
            # 使用OBJEncoder测试报告
            print("🔄 测试OBJEncoder报告生成...")
            obj_encoder_id = "com.esri.prt.codecs.OBJEncoder"
            obj_encoder_options = {
                'emitReport': True
            }
            
            obj_model_generator = pyprt.ModelGenerator([test_shape])
            obj_models = obj_model_generator.generate_model(test_attributes, rpk_path, obj_encoder_id, obj_encoder_options)
            
            if obj_models and obj_models[0]:
                obj_test_report = obj_models[0].get_report()
                if obj_test_report:
                    print(f"✅ OBJEncoder报告测试成功，报告内容: {obj_test_report}")
                    print(f"   报告字段: {list(obj_test_report.keys())}")
                else:
                    print("⚠️ OBJEncoder报告为空")
            else:
                print("❌ OBJEncoder模型生成失败")
                
        except Exception as e:
            print(f"❌ RPK报告检查失败: {e}")
            import traceback
            traceback.print_exc()
    
    def load_shp_file(self, shp_path: str) -> Tuple[List, List]:
        """
        加载SHP文件并转换为PyPRT初始形状
        
        Args:
            shp_path (str): SHP文件路径
            
        Returns:
            tuple: (初始形状列表, 地块信息列表)
        """
        try:
            if not os.path.exists(shp_path):
                print(f"❌ SHP文件不存在: {shp_path}")
                return [], []
            
            shx_path = shp_path.replace('.shp', '.shx')
            if not os.path.exists(shx_path):
                print(f"❌ 缺少SHX文件: {shx_path}")
                return [], []
            
            gdf = gpd.read_file(shp_path)
            print(f"✅ 成功加载SHP文件: {shp_path}")
            print(f"   包含 {len(gdf)} 个要素")
            print(f"   坐标系统: {gdf.crs}")
            print(f"   属性字段: {list(gdf.columns)}")
            
            # 坐标转换处理
            if gdf.crs and 'EPSG:32649' in str(gdf.crs):
                print("🔄 检测到UTM坐标系，转换为局部坐标系...")
                bounds = gdf.total_bounds
                min_x, min_y = bounds[0], bounds[1]
                gdf_local = gdf.copy()
                gdf_local['geometry'] = gdf_local.translate(-min_x, -min_y)
            else:
                gdf_local = gdf
                min_x, min_y = 0, 0
            
            initial_shapes = []
            parcel_info = []
            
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
                            'parcel_id': idx,
                            'original_index': idx,
                            'area': geom.area,
                            'centroid': (geom.centroid.x, geom.centroid.y),
                            'bounds': geom.bounds,
                            'attributes': {}
                        }
                        
                        # 保存所有属性字段
                        for col in gdf_local.columns:
                            if col != 'geometry':
                                parcel_data['attributes'][col] = row[col]
                        
                        parcel_info.append(parcel_data)
                        # print(f"   ✅ 要素 {idx}: 转换成功 ({len(coords)} 个点, 面积: {geom.area:.2f})")
                    except Exception as e:
                        print(f"   ❌ 要素 {idx}: 转换失败 - {e}")
                        continue
                    
            print(f"✅ 成功转换了 {len(initial_shapes)} 个初始形状")
            if min_x != 0 or min_y != 0:
                print(f"   坐标已偏移: X-{min_x:.2f}, Y-{min_y:.2f}")
            
            # 保存到实例变量
            self.initial_shapes = initial_shapes
            self.parcel_info = parcel_info
            
            return initial_shapes, parcel_info
            
        except Exception as e:
            print(f"❌ 加载SHP文件失败: {e}")
            import traceback
            traceback.print_exc()
            return [], []
    
    def set_base_attributes(self, attributes: Dict) -> None:
        """
        设置基础属性（应用于所有地块）
        
        Args:
            attributes (dict): 基础属性字典
        """
        self.base_attributes = copy.deepcopy(attributes)
        print(f"✅ 设置基础属性: {attributes}")
    
    def set_parcel_attributes(self, parcel_id: Union[int, List[int]], attributes: Dict) -> None:
        """
        为特定地块设置属性
        
        Args:
            parcel_id (int or list): 地块ID或地块ID列表
            attributes (dict): 地块特定属性
        """
        if isinstance(parcel_id, int):
            parcel_ids = [parcel_id]
        else:
            parcel_ids = parcel_id
        
        for pid in parcel_ids:
            if pid not in self.parcel_attributes:
                self.parcel_attributes[pid] = {}
            self.parcel_attributes[pid].update(copy.deepcopy(attributes))
            print(f"✅ 为地块 {pid} 设置属性: {attributes}")
    
    def get_parcel_attributes(self, parcel_id: int) -> Dict:
        """
        获取特定地块的完整属性（基础属性 + 地块特定属性）
        
        Args:
            parcel_id (int): 地块ID
            
        Returns:
            dict: 合并后的属性字典
        """
        # 从基础属性开始
        combined_attributes = copy.deepcopy(self.base_attributes)
        
        # 添加地块特定属性
        if parcel_id in self.parcel_attributes:
            combined_attributes.update(self.parcel_attributes[parcel_id])
        
        return combined_attributes
    
    def get_all_parcel_attributes(self) -> List[Dict]:
        """
        获取所有地块的属性列表
        
        Returns:
            list: 所有地块的属性列表
        """
        attributes_list = []
        for i, parcel_data in enumerate(self.parcel_info):
            parcel_id = parcel_data['parcel_id']
            attributes = self.get_parcel_attributes(parcel_id)
            attributes_list.append(attributes)
        return attributes_list
    
    def generate_3d_model_with_reports(self, rpk_path: str, output_dir: str) -> Tuple[bool, Dict, Dict]:
        """
        生成3D模型并获取报告数据
        
        Args:
            rpk_path (str): RPK文件路径
            output_dir (str): 输出目录
            
        Returns:
            tuple: (是否成功, 报告数据, 模型-地块对应关系)
        """
        if not self.initialized:
            print("❌ PyPRT未初始化")
            return False, {}, {}
        
        if not self.initial_shapes:
            print("❌ 没有可用的初始形状")
            return False, {}, {}
        
        try:
            if not os.path.exists(rpk_path):
                print(f"❌ RPK文件不存在: {rpk_path}")
                return False, {}, {}
            
            os.makedirs(output_dir, exist_ok=True)
            
            # 获取所有地块的属性
            shape_attributes = self.get_all_parcel_attributes()
            
            # 使用PyEncoder获取报告数据
            encoder_id = "com.esri.pyprt.PyEncoder"
            encoder_options = {
                'emitGeometry': True,
                'emitReport': True
            }
            
            print("🔄 正在生成3D模型并获取报告数据...")
            print(f"   RPK文件: {rpk_path}")
            print(f"   初始形状数量: {len(self.initial_shapes)}")
            print(f"   地块信息数量: {len(self.parcel_info)}")
            
            # 生成模型和报告
            model_generator = pyprt.ModelGenerator(self.initial_shapes)
            models = model_generator.generate_model(shape_attributes, rpk_path, encoder_id, encoder_options)
            print(f"✅ 生成了 {len(models)} 个模型")
            
            # 收集报告数据和模型-地块对应关系
            all_reports = {}
            model_parcel_mapping = {}
            
            print(f"🔍 开始收集报告数据，共 {len(models)} 个模型..., pass")
            
            for i, model in enumerate(models):
                if model:
                    try:
                        report = model.get_report()
                        if report:
                            all_reports[f"model_{i}"] = report
                            # print(f"✅ 模型 {i} 报告数据: {report}")
                            print(f"✅ 模型 {i} 报告数据: pass")
                        else:
                            print(f"⚠️ 模型 {i} 没有报告数据")
                        

                        # 建立模型-地块对应关系
                        if i < len(self.parcel_info):
                            model_parcel_mapping[f"model_{i}"] = {
                                'parcel_id': self.parcel_info[i]['parcel_id'],
                                'parcel_info': self.parcel_info[i],
                                'model_index': i,
                                'attributes': shape_attributes[i]
                            }
                            # print(f"   🏗️ 模型 {i} 对应地块 {self.parcel_info[i]['parcel_id']}")
                            
                    except Exception as e:
                        print(f"❌ 获取模型 {i} 报告数据失败: {e}")
            
            print(f"📊 总共收集到 {len(all_reports)} 个报告")
            if all_reports:
                print("📋 报告数据概览: pass")
                # for key, report in all_reports.items():
                #     print(f"   {key}: {list(report.keys()) if isinstance(report, dict) else '非字典格式'}")
            else:
                print("⚠️ 没有收集到任何报告数据")
            
            # 生成单个完整的OBJ文件（包含所有地块）
            obj_encoder_id = "com.esri.prt.codecs.OBJEncoder"
            obj_encoder_options = {
                'outputPath': output_dir,
                'baseName': 'generated',  # 生成一个完整的模型文件
                'generateMtl': True  # 生成MTL文件
            }
            
            # 使用所有初始形状和属性生成一个完整的模型
            complete_model_generator = pyprt.ModelGenerator(self.initial_shapes)
            complete_models = complete_model_generator.generate_model(shape_attributes, rpk_path, obj_encoder_id, obj_encoder_options)
            
            if complete_models and complete_models[0]:
                print("✅ 生成包含所有地块的完整OBJ文件")
                
                # 尝试从OBJ模型中获取报告数据
                try:
                    obj_report = complete_models[0].get_report()
                    if obj_report:
                        print(f"📊 从OBJ模型获取到报告数据: {obj_report}")
                        # 将OBJ模型的报告数据合并到总报告中
                        all_reports['complete_obj_model'] = obj_report
                except Exception as e:
                    print(f"⚠️ 无法从OBJ模型获取报告数据: {e}")
            else:
                print("❌ 生成完整OBJ文件失败")
            
            # 检查输出文件
            import glob
            obj_files = glob.glob(os.path.join(output_dir, "*.obj"))
            if obj_files:
                print(f"✅ 成功生成OBJ文件:")
                for obj_file in obj_files:
                    file_size = os.path.getsize(obj_file)
                    print(f"   - {os.path.basename(obj_file)} ({file_size} 字节)")
                
                return True, all_reports, model_parcel_mapping
            else:
                print("❌ 没有找到生成的OBJ文件")
                return False, all_reports, model_parcel_mapping
                
        except Exception as e:
            print(f"❌ 生成3D模型失败: {e}")
            import traceback
            traceback.print_exc()
            return False, {}, {}
    
    def extract_building_metrics(self, reports: Dict) -> Dict:
        """
        从报告数据中提取建筑指标
        
        Args:
            reports (dict): 报告数据字典
            
        Returns:
            dict: 建筑指标字典
        """
        metrics = {
            'building_density': None,
            'floor_area_ratio': None,
            'total_building_area': None,
            'total_parcel_area': None,
            'average_building_height': None
        }
        
        try:
            # 合并所有报告数据
            combined_report = {}
            for model_key, report in reports.items():
                for key, value in report.items():
                    if key in combined_report:
                        # 如果是数值，累加
                        try:
                            combined_report[key] += float(value)
                        except (ValueError, TypeError):
                            # 如果不是数值，保留最后一个
                            combined_report[key] = value
                    else:
                        combined_report[key] = value
            
            print(f"📊 合并后的报告数据: {combined_report}")
            
            # 查找建筑密度（支持中英文，优先使用_avg后缀的总体数据）
            building_density_keys = ['建筑密度_avg', '建筑密度_sum', 'building_density_avg', 'building_density_sum', 'building_density', 'BuildingDensity', 'buildingDensity', 'density', '建筑密度']
            for key in building_density_keys:
                if key in combined_report:
                    metrics['building_density'] = combined_report[key]
                    print(f"✅ 找到建筑密度: {key} = {metrics['building_density']}")
                    break
            
            # 查找建筑面积（支持中英文，优先使用_avg后缀的总体数据）
            building_area_keys = ['建筑底面积_avg', '建筑底面积_sum', 'building_area_avg', 'building_area_sum', 'building_area', 'BuildingArea', 'buildingArea', 'area', 'total_area', '建筑面积', '建筑底面积']
            for key in building_area_keys:
                if key in combined_report:
                    metrics['total_building_area'] = combined_report[key]
                    print(f"✅ 找到建筑面积: {key} = {metrics['total_building_area']}")
                    break
            
            # 查找用地面积（支持中英文，优先使用_avg后缀的总体数据）
            parcel_area_keys = ['总用地面积_avg', '总用地面积_sum', 'parcel_area_avg', 'parcel_area_sum', 'parcel_area', 'ParcelArea', 'parcelArea', 'site_area', 'land_area', '用地面积', '总用地面积', '地块面积']
            for key in parcel_area_keys:
                if key in combined_report:
                    metrics['total_parcel_area'] = combined_report[key]
                    print(f"✅ 找到用地面积: {key} = {metrics['total_parcel_area']}")
                    break
            
            # 查找建筑高度（支持中英文，优先使用_avg后缀的总体数据）
            building_height_keys = ['建筑高度_avg', '建筑高度_sum', 'building_height_avg', 'building_height_sum', 'building_height', 'BuildingHeight', 'buildingHeight', 'height', 'avg_height', '建筑高度', '平均建筑高度']
            for key in building_height_keys:
                if key in combined_report:
                    metrics['average_building_height'] = combined_report[key]
                    print(f"✅ 找到建筑高度: {key} = {metrics['average_building_height']}")
                    break
            
            # 计算容积率
            if (metrics['total_building_area'] is not None and 
                metrics['total_parcel_area'] is not None and 
                metrics['total_parcel_area'] > 0):
                
                if metrics['average_building_height'] is not None:
                    avg_floors = metrics['average_building_height'] / 3.0
                else:
                    avg_floors = 3.0
                
                metrics['floor_area_ratio'] = (metrics['total_building_area'] * avg_floors) / metrics['total_parcel_area']
                print(f"✅ 计算容积率: {metrics['floor_area_ratio']:.4f}")
            
            # 计算建筑密度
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
    
    def process_files(self, shp_path: str, rpk_path: str, output_dir: str, base_attributes: Dict = None) -> Dict:
        """
        处理SHP和RPK文件
        
        Args:
            shp_path (str): SHP文件路径
            rpk_path (str): RPK文件路径
            output_dir (str): 输出目录
            base_attributes (dict): 基础属性参数
            
        Returns:
            dict: 包含建筑指标和模型-地块对应关系的字典
        """
        print("🚀 开始处理CityEngine文件...")
        
        # 首先检查RPK文件的报告配置
        self.check_rpk_reports(rpk_path)
        
        # 加载SHP文件
        initial_shapes, parcel_info = self.load_shp_file(shp_path)
        if not initial_shapes:
            print("❌ 没有可用的初始形状")
            return {}
        
        # 设置基础属性
        if base_attributes:
            self.set_base_attributes(base_attributes)
        else:
            # 使用默认属性
            self.set_base_attributes({
                'height': 30.0,
                'Mode': 'Visualization'
            })
        
        # 生成3D模型并获取报告数据
        success, reports, model_parcel_mapping = self.generate_3d_model_with_reports(rpk_path, output_dir)
        
        if success:
            print("🎉 处理完成！")
            
            # 提取建筑指标
            metrics = self.extract_building_metrics(reports)
            
            # 添加模型-地块对应关系到返回结果
            metrics['model_parcel_mapping'] = model_parcel_mapping
            metrics['parcel_info'] = self.parcel_info
            metrics['base_attributes'] = self.base_attributes
            metrics['parcel_attributes'] = self.parcel_attributes
            
            # 保存当前指标
            self.current_metrics = copy.deepcopy(metrics)
            
            # 打印结果
            self.print_metrics(metrics)
            
            # 保存指标到JSON文件
            metrics_file = os.path.join(output_dir, "building_metrics.json")
            with open(metrics_file, 'w', encoding='utf-8') as f:
                json.dump(metrics, f, ensure_ascii=False, indent=2, default=str)
            print(f"💾 建筑指标已保存到: {metrics_file}")
            
            return metrics
        else:
            print("❌ 处理失败")
            return {}
    
    def update_parcel_and_recalculate(self, parcel_id: Union[int, List[int]], 
                                    new_attributes: Dict, rpk_path: str, 
                                    output_dir: str) -> Dict:
        """
        更新地块属性并重新计算指标
        
        Args:
            parcel_id (int or list): 地块ID或地块ID列表
            new_attributes (dict): 新的属性
            rpk_path (str): RPK文件路径
            output_dir (str): 输出目录
            
        Returns:
            dict: 新的建筑指标
        """
        print(f"🔄 更新地块 {parcel_id} 属性并重新计算...")
        
        # 保存当前指标到历史记录
        if self.current_metrics:
            self.history_metrics.append({
                'timestamp': self.get_timestamp(),
                'metrics': copy.deepcopy(self.current_metrics),
                'parcel_attributes': copy.deepcopy(self.parcel_attributes)
            })
        
        # 设置新的地块属性
        self.set_parcel_attributes(parcel_id, new_attributes)
        
        # 重新生成模型和计算指标
        success, reports, model_parcel_mapping = self.generate_3d_model_with_reports(rpk_path, output_dir)
        
        if success:
            # 提取新的建筑指标
            new_metrics = self.extract_building_metrics(reports)
            new_metrics['model_parcel_mapping'] = model_parcel_mapping
            new_metrics['parcel_info'] = self.parcel_info
            new_metrics['base_attributes'] = self.base_attributes
            new_metrics['parcel_attributes'] = self.parcel_attributes
            
            # 更新当前指标
            self.current_metrics = copy.deepcopy(new_metrics)
            
            # 打印对比结果
            self.print_metrics_comparison(new_metrics)
            
            # 保存新的指标
            metrics_file = os.path.join(output_dir, f"building_metrics_updated_{self.get_timestamp()}.json")
            with open(metrics_file, 'w', encoding='utf-8') as f:
                json.dump(new_metrics, f, ensure_ascii=False, indent=2, default=str)
            print(f"💾 更新后的建筑指标已保存到: {metrics_file}")
            
            return new_metrics
        else:
            print("❌ 重新计算失败")
            return {}
    
    def update_all_parcels_and_recalculate(self, new_base_attributes: Dict, 
                                         rpk_path: str, output_dir: str) -> Dict:
        """
        更新所有地块的基础属性并重新计算指标
        
        Args:
            new_base_attributes (dict): 新的基础属性
            rpk_path (str): RPK文件路径
            output_dir (str): 输出目录
            
        Returns:
            dict: 新的建筑指标
        """
        print("🔄 更新所有地块属性并重新计算...")
        
        # 保存当前指标到历史记录
        if self.current_metrics:
            self.history_metrics.append({
                'timestamp': self.get_timestamp(),
                'metrics': copy.deepcopy(self.current_metrics),
                'parcel_attributes': copy.deepcopy(self.parcel_attributes)
            })
        
        # 设置新的基础属性
        self.set_base_attributes(new_base_attributes)
        
        # 清空地块特定属性（因为现在使用新的基础属性）
        self.parcel_attributes = {}
        
        # 重新生成模型和计算指标
        success, reports, model_parcel_mapping = self.generate_3d_model_with_reports(rpk_path, output_dir)
        
        if success:
            # 提取新的建筑指标
            new_metrics = self.extract_building_metrics(reports)
            new_metrics['model_parcel_mapping'] = model_parcel_mapping
            new_metrics['parcel_info'] = self.parcel_info
            new_metrics['base_attributes'] = self.base_attributes
            new_metrics['parcel_attributes'] = self.parcel_attributes
            
            # 更新当前指标
            self.current_metrics = copy.deepcopy(new_metrics)
            
            # 打印对比结果
            self.print_metrics_comparison(new_metrics)
            
            # 保存新的指标
            metrics_file = os.path.join(output_dir, f"building_metrics_all_updated_{self.get_timestamp()}.json")
            with open(metrics_file, 'w', encoding='utf-8') as f:
                json.dump(new_metrics, f, ensure_ascii=False, indent=2, default=str)
            print(f"💾 更新后的建筑指标已保存到: {metrics_file}")
            
            return new_metrics
        else:
            print("❌ 重新计算失败")
            return {}
    
    def print_metrics(self, metrics: Dict) -> None:
        """打印建筑指标"""
        print("\n📊 建筑指标统计:")
        
        # 优先显示中文指标，如果没有则显示英文指标
        building_density = metrics.get('建筑密度', metrics.get('building_density', None))
        floor_area_ratio = metrics.get('容积率', metrics.get('floor_area_ratio', None))
        total_building_area = metrics.get('建筑底面积', metrics.get('total_building_area', None))
        total_parcel_area = metrics.get('总用地面积', metrics.get('total_parcel_area', None))
        average_building_height = metrics.get('建筑高度', metrics.get('average_building_height', None))
        
        print(f"   建筑密度: {building_density:.4f}" if building_density is not None else "   建筑密度: 未获取")
        print(f"   容积率: {floor_area_ratio:.4f}" if floor_area_ratio is not None else "   容积率: 未获取")
        print(f"   总建筑面积: {total_building_area:.2f}" if total_building_area is not None else "   总建筑面积: 未获取")
        print(f"   总用地面积: {total_parcel_area:.2f}" if total_parcel_area is not None else "   总用地面积: 未获取")
        print(f"   平均建筑高度: {average_building_height:.2f}" if average_building_height is not None else "   平均建筑高度: 未获取")
        
        # 打印模型-地块对应关系
        if 'model_parcel_mapping' in metrics:
            # print("\n🏗️ 模型-地块对应关系:")
            for model_key, mapping in metrics['model_parcel_mapping'].items():
                parcel_id = mapping['parcel_id']
                parcel_data = mapping['parcel_info']
                # print(f"   {model_key} -> 地块 {parcel_id} (面积: {parcel_data['area']:.2f}, 中心点: {parcel_data['centroid']})")
    
    def print_metrics_comparison(self, new_metrics: Dict) -> None:
        """打印指标对比"""
        if not self.history_metrics:
            self.print_metrics(new_metrics)
            return
        
        old_metrics = self.history_metrics[-1]['metrics']
        
        print("\n📊 指标对比 (更新前 vs 更新后):")
        
        # 建筑密度对比 - 优先使用中文指标
        old_density = old_metrics.get('建筑密度', old_metrics.get('building_density', None))
        new_density = new_metrics.get('建筑密度', new_metrics.get('building_density', None))
        if old_density is not None and new_density is not None:
            change = new_density - old_density
            change_pct = (change / old_density * 100) if old_density != 0 else 0
            print(f"   建筑密度: {old_density:.4f} → {new_density:.4f} ({change:+.4f}, {change_pct:+.2f}%)")
        
        # 容积率对比 - 优先使用中文指标
        old_ratio = old_metrics.get('容积率', old_metrics.get('floor_area_ratio', None))
        new_ratio = new_metrics.get('容积率', new_metrics.get('floor_area_ratio', None))
        if old_ratio is not None and new_ratio is not None:
            change = new_ratio - old_ratio
            change_pct = (change / old_ratio * 100) if old_ratio != 0 else 0
            print(f"   容积率: {old_ratio:.4f} → {new_ratio:.4f} ({change:+.4f}, {change_pct:+.2f}%)")
        
        # 建筑面积对比 - 优先使用中文指标
        old_area = old_metrics.get('建筑底面积', old_metrics.get('total_building_area', None))
        new_area = new_metrics.get('建筑底面积', new_metrics.get('total_building_area', None))
        if old_area is not None and new_area is not None:
            change = new_area - old_area
            change_pct = (change / old_area * 100) if old_area != 0 else 0
            print(f"   总建筑面积: {old_area:.2f} → {new_area:.2f} ({change:+.2f}, {change_pct:+.2f}%)")
        
        # 建筑高度对比 - 优先使用中文指标
        old_height = old_metrics.get('建筑高度', old_metrics.get('average_building_height', None))
        new_height = new_metrics.get('建筑高度', new_metrics.get('average_building_height', None))
        if old_height is not None and new_height is not None:
            change = new_height - old_height
            change_pct = (change / old_height * 100) if old_height != 0 else 0
            print(f"   平均建筑高度: {old_height:.2f} → {new_height:.2f} ({change:+.2f}, {change_pct:+.2f}%)")
    
    def get_timestamp(self) -> str:
        """获取当前时间戳"""
        import datetime
        return datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    
    def get_parcel_list(self) -> List[Dict]:
        """获取地块列表"""
        return self.parcel_info
    
    def get_current_metrics(self) -> Dict:
        """获取当前指标"""
        return copy.deepcopy(self.current_metrics)
    
    def get_history_metrics(self) -> List[Dict]:
        """获取历史指标记录"""
        return copy.deepcopy(self.history_metrics)
    
    def reset_parcel_attributes(self) -> None:
        """重置地块特定属性"""
        self.parcel_attributes = {}
        print("✅ 已重置地块特定属性")
    
    def export_history_report(self, output_path: str) -> None:
        """导出历史报告"""
        if not self.history_metrics:
            print("⚠️ 没有历史记录可导出")
            return
        
        report_data = {
            'parcel_info': self.parcel_info,
            'base_attributes': self.base_attributes,
            'history': self.history_metrics,
            'current_metrics': self.current_metrics
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"💾 历史报告已导出到: {output_path}")


def main():
    """主函数 - 演示增强版处理器的使用"""
    print("🏙️ 增强版CityEngine SDK Python处理器")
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
    
    if metrics1:
        print("\n" + "="*60)
        print("🔄 第二次处理 - 修改地块0的属性...")
        
        # 修改地块0的属性
        parcel0_attributes = {
            'height': 50.0,  # 增加高度
            'BD_kuandu': 80.0,  # 增加宽度
            'gao_per': 0.7  # 增加高层比例
        }
        
        metrics2 = processor.update_parcel_and_recalculate(0, parcel0_attributes, rpk_path, output_dir)
        
        if metrics2:
            print("\n" + "="*60)
            print("🔄 第三次处理 - 修改所有地块的基础属性...")
            
            # 修改所有地块的基础属性
            new_base_attributes = {
                'height': 40.0,
                'Mode': 'Visualization',
                'setback_dis': 15.0,
                'street_jiao': 60.0,
                'Far': 10.0,
                'BD_kuandu': 70.0,
                'BD_kaikou': 0.85,
                'gao_per': 0.6,
                'zhong_per': 0.25,
                'di_per': 0.15
            }
            
            metrics3 = processor.update_all_parcels_and_recalculate(new_base_attributes, rpk_path, output_dir)
            
            if metrics3:
                print("\n" + "="*60)
                print("📊 导出历史报告...")
                history_report_path = os.path.join(output_dir, "history_report.json")
                processor.export_history_report(history_report_path)
                
                print("\n🎉 演示完成！")
                print("您可以查看生成的文件和报告来了解指标变化情况。")


if __name__ == "__main__":
    main() 