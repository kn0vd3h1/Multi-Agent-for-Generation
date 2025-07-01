#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
地块-模型对应关系可视化工具
"""

import os
import json
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Polygon
import numpy as np
import geopandas as gpd
from pathlib import Path

def visualize_parcel_mapping(shp_path, mapping_file, output_dir):
    """
    可视化地块-模型对应关系
    
    Args:
        shp_path (str): SHP文件路径
        mapping_file (str): 模型-地块对应关系JSON文件路径
        output_dir (str): 输出目录
    """
    print("🎨 开始可视化地块-模型对应关系...")
    
    # 设置matplotlib字体，避免中文字符问题
    plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans', 'Arial Unicode MS']
    plt.rcParams['axes.unicode_minus'] = False
    
    # 读取SHP文件
    gdf = gpd.read_file(shp_path)
    print(f"✅ 加载SHP文件: {len(gdf)} 个地块")
    
    # 读取模型-地块对应关系
    with open(mapping_file, 'r', encoding='utf-8') as f:
        mapping_data = json.load(f)
    print(f"✅ 加载对应关系: {len(mapping_data)} 个模型")
    
    # 创建单个图形，避免复杂的子图布局
    fig, ax = plt.subplots(1, 1, figsize=(12, 8))
    
    # 设置标题
    ax.set_title('Model-Parcel Mapping', fontsize=16, fontweight='bold')
    
    # 为每个模型分配不同颜色
    colors = plt.cm.Set3(np.linspace(0, 1, len(mapping_data)))
    
    # 设置坐标轴范围，防止超大像素
    minx, miny, maxx, maxy = gdf.total_bounds
    ax.set_xlim(minx, maxx)
    ax.set_ylim(miny, maxy)
    ax.set_aspect('auto')  # 允许自适应比例
    
    # 绘制所有地块和模型对应关系
    for i, (model_key, mapping) in enumerate(mapping_data.items()):
        parcel_id = mapping['parcel_id']
        parcel_data = mapping['parcel_info']
        
        # 找到对应的地块几何
        if parcel_id < len(gdf):
            geom = gdf.iloc[parcel_id].geometry
            if geom.geom_type == 'Polygon':
                coords = list(geom.exterior.coords)
                polygon = Polygon(coords, facecolor=colors[i], edgecolor='black', alpha=0.7)
                ax.add_patch(polygon)
                
                # 添加模型标签
                centroid = geom.centroid
                ax.text(centroid.x, centroid.y, f"M{model_key.split('_')[1]}\nP{parcel_id}", 
                        ha='center', va='center', fontsize=8, fontweight='bold',
                        bbox=dict(boxstyle="round,pad=0.2", facecolor='white', alpha=0.9))
    
    ax.set_aspect('equal')
    ax.grid(True, alpha=0.3)
    ax.set_xlabel('X Coordinate')
    ax.set_ylabel('Y Coordinate')
    
    # 添加简化的图例
    legend_elements = []
    for i, (model_key, mapping) in enumerate(mapping_data.items()):
        model_num = model_key.split('_')[1]
        legend_elements.append(patches.Patch(color=colors[i], label=f"M{model_num} -> P{mapping['parcel_id']}"))
    
    ax.legend(handles=legend_elements, loc='upper right', fontsize=8, ncol=2)
    
    # 保存图片
    output_file = os.path.join(output_dir, "parcel_model_mapping.png")
    plt.savefig(output_file, dpi=100, bbox_inches='tight', facecolor='white')
    print(f"💾 可视化图片已保存到: {output_file}")
    
    # plt.show()

def create_parcel_summary_table(mapping_file, output_dir):
    """
    创建地块汇总表格
    
    Args:
        mapping_file (str): 模型-地块对应关系JSON文件路径
        output_dir (str): 输出目录
    """
    print("📊 创建地块汇总表格...")
    
    # 读取模型-地块对应关系
    with open(mapping_file, 'r', encoding='utf-8') as f:
        mapping_data = json.load(f)
    
    # 创建汇总表格
    summary_data = []
    for model_key, mapping in mapping_data.items():
        parcel_data = mapping['parcel_info']
        summary_data.append({
            '模型ID': model_key,
            '地块ID': mapping['parcel_id'],
            '地块面积': f"{parcel_data['area']:.2f}",
            '中心点X': f"{parcel_data['centroid'][0]:.2f}",
            '中心点Y': f"{parcel_data['centroid'][1]:.2f}",
            '边界框': f"({parcel_data['bounds'][0]:.1f}, {parcel_data['bounds'][1]:.1f}, {parcel_data['bounds'][2]:.1f}, {parcel_data['bounds'][3]:.1f})"
        })
    
    # 保存为CSV文件
    import pandas as pd
    df = pd.DataFrame(summary_data)
    csv_file = os.path.join(output_dir, "parcel_summary.csv")
    df.to_csv(csv_file, index=False, encoding='utf-8-sig')
    print(f"💾 汇总表格已保存到: {csv_file}")
    
    # 打印表格
    print("\n📋 地块汇总表格:")
    print(df.to_string(index=False))
    
    return df

def main():
    """主函数"""
    # 设置路径
    shp_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/data_shp/site01_utm_final/site01_utm_final.shp"
    output_dir = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images/test_metrics"
    mapping_file = os.path.join(output_dir, "model_parcel_mapping.json")
    
    # 检查文件是否存在
    if not os.path.exists(mapping_file):
        print(f"❌ 找不到对应关系文件: {mapping_file}")
        print("请先运行CityEngine处理器生成模型-地块对应关系")
        return
    
    if not os.path.exists(shp_path):
        print(f"❌ 找不到SHP文件: {shp_path}")
        return
    
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)
    
    # 可视化对应关系
    visualize_parcel_mapping(shp_path, mapping_file, output_dir)
    
    # 创建汇总表格
    # create_parcel_summary_table(mapping_file, output_dir)
    
    print("\n✅ 可视化完成！")
    print(f"📁 输出目录: {output_dir}")
    print("📄 生成的文件:")
    print(f"   - parcel_model_mapping.png (可视化图片)")
    # print(f"   - parcel_summary.csv (汇总表格)")

if __name__ == "__main__":
    main() 