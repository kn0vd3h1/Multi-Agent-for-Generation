# Shapefile to CSV 转换器

这是一个用于将ESRI Shapefile文件转换为CSV格式的Python工具。

## 功能特性

- 支持读取各种几何类型的shapefile文件
- 可选择是否包含几何信息
- 支持多种几何格式输出（WKT、WKB、坐标点）
- 提供详细的文件信息显示
- 支持数据预览功能
- 完整的错误处理和日志记录

## 安装依赖

```bash
pip install -r requirements.txt
```

或者手动安装：

```bash
pip install pandas geopandas shapely fiona pyproj
```

## 使用方法

### 1. 直接运行（使用默认文件）

```bash
python shp_to_csv.py
```

这将使用默认的shapefile路径：`E:\HKUST\202505_Agent_Urban_Design\MetaGPT\workspace\shp_test\ce_export.shp`

### 2. 命令行参数

```bash
# 基本转换
python shp_to_csv.py "path/to/your/file.shp"

# 指定输出文件
python shp_to_csv.py "path/to/your/file.shp" -o "output.csv"

# 包含几何信息（WKT格式）
python shp_to_csv.py "path/to/your/file.shp" --include-geometry

# 包含坐标点
python shp_to_csv.py "path/to/your/file.shp" --include-geometry --geometry-format xy

# 显示文件信息
python shp_to_csv.py "path/to/your/file.shp" --info

# 预览数据
python shp_to_csv.py "path/to/your/file.shp" --preview 10
```

### 3. 在Python代码中使用

```python
from shp_to_csv import ShapefileToCSVConverter

# 创建转换器
converter = ShapefileToCSVConverter("path/to/your/file.shp")

# 加载shapefile
if converter.load_shapefile():
    # 显示信息
    info = converter.get_info()
    print(info)
    
    # 预览数据
    preview = converter.preview_data(5)
    print(preview)
    
    # 转换为CSV（不包含几何信息）
    success = converter.convert_to_csv(include_geometry=False)
    
    # 转换为CSV（包含几何信息）
    success = converter.convert_to_csv(
        output_path="output.csv",
        include_geometry=True,
        geometry_format='wkt'
    )
```

## 参数说明

### 命令行参数

- `shp_path`: 输入的shapefile文件路径
- `-o, --output`: 输出的CSV文件路径（可选）
- `--include-geometry`: 是否包含几何信息
- `--geometry-format`: 几何格式（wkt/wkb/xy）
- `--info`: 显示shapefile信息
- `--preview N`: 预览前N行数据

### 几何格式选项

- `wkt`: Well-Known Text格式（默认）
- `wkb`: Well-Known Binary格式
- `xy`: 提取X、Y坐标点

## 输出文件

转换后的CSV文件将包含：

1. **不包含几何信息时**：所有属性字段
2. **包含几何信息时**：
   - WKT格式：添加`geometry`列
   - WKB格式：添加`geometry`列（二进制）
   - XY格式：添加`x`和`y`列

## 示例

### 基本转换
```bash
python shp_to_csv.py "E:\HKUST\202505_Agent_Urban_Design\MetaGPT\workspace\shp_test\ce_export.shp"
```

### 包含几何信息的转换
```bash
python shp_to_csv.py "E:\HKUST\202505_Agent_Urban_Design\MetaGPT\workspace\shp_test\ce_export.shp" --include-geometry --geometry-format wkt
```

### 查看文件信息
```bash
python shp_to_csv.py "E:\HKUST\202505_Agent_Urban_Design\MetaGPT\workspace\shp_test\ce_export.shp" --info
```

## 日志文件

程序运行时会生成`shp_to_csv.log`日志文件，记录详细的执行信息。

## 注意事项

1. 确保shapefile文件完整（.shp, .shx, .dbf文件都存在）
2. 大文件转换可能需要较长时间
3. 包含几何信息时文件会更大
4. 确保有足够的磁盘空间存储输出文件

## 故障排除

### 常见错误

1. **文件不存在**：检查文件路径是否正确
2. **缺少依赖**：运行`pip install -r requirements.txt`
3. **编码问题**：确保文件路径使用正确的编码
4. **权限问题**：确保有读取输入文件和写入输出文件的权限

### 获取帮助

```bash
python shp_to_csv.py --help
```

## 运行示例

查看`example_usage.py`文件了解详细的使用示例。 