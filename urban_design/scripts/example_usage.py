#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
使用示例：如何将shapefile转换为CSV
"""

from shp_to_csv import ShapefileToCSVConverter
import os

def example_basic_conversion():
    """基本转换示例"""
    print("=== 基本转换示例 ===")
    
    # 指定shapefile路径
    shp_path = r"E:\HKUST\202505_Agent_Urban_Design\MetaGPT\workspace\shp_test\ce_export.shp"
    
    # 创建转换器
    converter = ShapefileToCSVConverter(shp_path)
    
    # 加载shapefile
    if converter.load_shapefile():
        # 显示文件信息
        info = converter.get_info()
        print("文件信息:")
        for key, value in info.items():
            print(f"  {key}: {value}")
        
        # 预览数据
        print("\n预览前3行数据:")
        preview = converter.preview_data(3)
        print(preview.to_string())
        
        # 转换为CSV（不包含几何信息）
        success = converter.convert_to_csv(include_geometry=False)
        if success:
            print("\n基本转换完成！")
        else:
            print("\n基本转换失败！")
    else:
        print("加载shapefile失败！")

def example_with_geometry():
    """包含几何信息的转换示例"""
    print("\n=== 包含几何信息的转换示例 ===")
    
    shp_path = r"E:\HKUST\202505_Agent_Urban_Design\MetaGPT\workspace\shp_test\ce_export.shp"
    converter = ShapefileToCSVConverter(shp_path)
    
    if converter.load_shapefile():
        # 转换为CSV，包含WKT格式的几何信息
        success = converter.convert_to_csv(
            output_path="output_with_geometry_wkt.csv",
            include_geometry=True,
            geometry_format='wkt'
        )
        if success:
            print("包含WKT几何信息的转换完成！")
        
        # 转换为CSV，包含坐标点
        success = converter.convert_to_csv(
            output_path="output_with_xy.csv",
            include_geometry=True,
            geometry_format='xy'
        )
        if success:
            print("包含坐标点的转换完成！")
    else:
        print("加载shapefile失败！")

def example_custom_output():
    """自定义输出路径示例"""
    print("\n=== 自定义输出路径示例 ===")
    
    shp_path = r"E:\HKUST\202505_Agent_Urban_Design\MetaGPT\workspace\shp_test\ce_export.shp"
    converter = ShapefileToCSVConverter(shp_path)
    
    if converter.load_shapefile():
        # 指定自定义输出路径
        custom_output = r"E:\HKUST\202505_Agent_Urban_Design\MetaGPT\workspace\shp_test\custom_output.csv"
        
        success = converter.convert_to_csv(
            output_path=custom_output,
            include_geometry=False
        )
        if success:
            print(f"自定义输出路径转换完成：{custom_output}")
        else:
            print("自定义输出路径转换失败！")
    else:
        print("加载shapefile失败！")

if __name__ == "__main__":
    # 运行所有示例
    example_basic_conversion()
    example_with_geometry()
    example_custom_output()
    
    print("\n=== 所有示例运行完成 ===") 