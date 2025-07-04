#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shapefile to CSV Converter
将shapefile文件转换为CSV格式
"""

import os
import sys
import logging
import pandas as pd
import geopandas as gpd
from pathlib import Path
import argparse
from typing import Optional, Union

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('shp_to_csv.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class ShapefileToCSVConverter:
    """Shapefile转CSV转换器"""
    
    def __init__(self, shp_path: str):
        """
        初始化转换器
        
        Args:
            shp_path: shapefile文件路径
        """
        self.shp_path = Path(shp_path)
        self.gdf = None
        
    def load_shapefile(self) -> bool:
        """
        加载shapefile文件
        
        Returns:
            bool: 是否成功加载
        """
        try:
            if not self.shp_path.exists():
                logger.error(f"文件不存在: {self.shp_path}")
                return False
                
            logger.info(f"正在加载shapefile: {self.shp_path}")
            self.gdf = gpd.read_file(self.shp_path)
            
            logger.info(f"成功加载shapefile，包含 {len(self.gdf)} 条记录")
            logger.info(f"列名: {list(self.gdf.columns)}")
            logger.info(f"几何类型: {self.gdf.geometry.geom_type.unique()}")
            
            return True
            
        except Exception as e:
            logger.error(f"加载shapefile失败: {str(e)}")
            return False
    
    def convert_to_csv(self, 
                      output_path: Optional[str] = None,
                      include_geometry: bool = False,
                      geometry_format: str = 'wkt') -> bool:
        """
        转换为CSV文件
        
        Args:
            output_path: 输出CSV文件路径，如果为None则自动生成
            include_geometry: 是否包含几何信息
            geometry_format: 几何格式 ('wkt', 'wkb', 'xy')
            
        Returns:
            bool: 是否成功转换
        """
        try:
            if self.gdf is None:
                logger.error("请先加载shapefile文件")
                return False
            
            # 准备输出路径
            if output_path is None:
                output_path = self.shp_path.parent / f"{self.shp_path.stem}.csv"
            else:
                output_path = Path(output_path)
            
            # 创建输出目录
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 处理几何列
            if include_geometry:
                if geometry_format == 'wkt':
                    # 转换为WKT格式
                    df = self.gdf.copy()
                    df['geometry'] = df.geometry.astype(str)
                elif geometry_format == 'wkb':
                    # 转换为WKB格式
                    df = self.gdf.copy()
                    df['geometry'] = df.geometry.to_wkb()
                elif geometry_format == 'xy':
                    # 提取坐标点
                    df = self.gdf.copy()
                    df['x'] = df.geometry.x
                    df['y'] = df.geometry.y
                    df = df.drop(columns=['geometry'])
                else:
                    logger.error(f"不支持的几何格式: {geometry_format}")
                    return False
            else:
                # 不包含几何信息
                df = self.gdf.drop(columns=['geometry'])
            
            # 保存为CSV
            df.to_csv(output_path, index=False, encoding='utf-8')
            
            logger.info(f"成功转换为CSV: {output_path}")
            logger.info(f"CSV文件包含 {len(df)} 行，{len(df.columns)} 列")
            logger.info(f"列名: {list(df.columns)}")
            
            return True
            
        except Exception as e:
            logger.error(f"转换为CSV失败: {str(e)}")
            return False
    
    def get_info(self) -> dict:
        """
        获取shapefile信息
        
        Returns:
            dict: 包含文件信息的字典
        """
        if self.gdf is None:
            return {"error": "未加载shapefile"}
        
        info = {
            "文件路径": str(self.shp_path),
            "记录数量": len(self.gdf),
            "列数量": len(self.gdf.columns),
            "列名": list(self.gdf.columns),
            "几何类型": list(self.gdf.geometry.geom_type.unique()),
            "坐标系统": str(self.gdf.crs) if self.gdf.crs else "未知",
            "边界框": self.gdf.total_bounds.tolist() if len(self.gdf) > 0 else None
        }
        
        return info
    
    def preview_data(self, n_rows: int = 5) -> pd.DataFrame:
        """
        预览数据
        
        Args:
            n_rows: 预览行数
            
        Returns:
            pd.DataFrame: 预览数据
        """
        if self.gdf is None:
            logger.error("请先加载shapefile文件")
            return pd.DataFrame()
        
        return self.gdf.head(n_rows)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='将shapefile转换为CSV文件')
    parser.add_argument('shp_path', help='输入的shapefile文件路径')
    parser.add_argument('-o', '--output', help='输出的CSV文件路径')
    parser.add_argument('--include-geometry', action='store_true', 
                       help='是否包含几何信息')
    parser.add_argument('--geometry-format', choices=['wkt', 'wkb', 'xy'], 
                       default='wkt', help='几何格式')
    parser.add_argument('--info', action='store_true', 
                       help='显示shapefile信息')
    parser.add_argument('--preview', type=int, metavar='N', 
                       help='预览前N行数据')
    
    args = parser.parse_args()
    
    # 创建转换器
    converter = ShapefileToCSVConverter(args.shp_path)
    
    # 加载shapefile
    if not converter.load_shapefile():
        sys.exit(1)
    
    # 显示信息
    if args.info:
        info = converter.get_info()
        print("\n=== Shapefile信息 ===")
        for key, value in info.items():
            print(f"{key}: {value}")
        print()
    
    # 预览数据
    if args.preview:
        print(f"\n=== 预览前{args.preview}行数据 ===")
        preview_df = converter.preview_data(args.preview)
        print(preview_df.to_string())
        print()
    
    # 转换为CSV
    success = converter.convert_to_csv(
        output_path=args.output,
        include_geometry=args.include_geometry,
        geometry_format=args.geometry_format
    )
    
    if success:
        logger.info("转换完成！")
    else:
        logger.error("转换失败！")
        sys.exit(1)


if __name__ == "__main__":
    # 如果没有命令行参数，使用默认的shp文件路径
    if len(sys.argv) == 1:
        # 使用您提供的默认路径
        default_shp_path = r"E:\HKUST\202505_Agent_Urban_Design\MetaGPT\workspace\shp_test\ce_export.shp"
        
        print(f"使用默认shapefile路径: {default_shp_path}")
        
        # 创建转换器
        converter = ShapefileToCSVConverter(default_shp_path)
        
        # 加载并转换
        if converter.load_shapefile():
            # 显示信息
            info = converter.get_info()
            print("\n=== Shapefile信息 ===")
            for key, value in info.items():
                print(f"{key}: {value}")
            
            # 预览数据
            print(f"\n=== 预览前5行数据 ===")
            preview_df = converter.preview_data(5)
            print(preview_df.to_string())
            
            # 转换为CSV（不包含几何信息）
            success = converter.convert_to_csv(include_geometry=False)
            
            if success:
                print("\n转换完成！")
            else:
                print("\n转换失败！")
        else:
            print("加载shapefile失败！")
    else:
        main()
