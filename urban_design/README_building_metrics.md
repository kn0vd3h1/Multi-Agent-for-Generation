# 建筑指标获取功能说明

## 概述

本功能通过PyPRT库从CityEngine CGA规则中获取建筑密度、容积率等关键建筑指标。

## 工作原理

### 1. CGA规则中的报告数据

在您的CGA规则中，您已经定义了以下报告：

```cga
ChooseLayout_BD_1-->
set(JZMD ,  sum(comp(f) { isTagged("LayoutBD_1"): geometry.area })/ZYDMJ) 
print("建筑密度"+JZMD)
report("建筑密度",JZMD)
report("建筑底面积",sum(comp(f) { isTagged("LayoutBD_1"): geometry.area }))
```

### 2. PyPRT报告数据获取

使用`com.esri.pyprt.PyEncoder`编码器并设置`emitReport: True`来获取CGA规则中的报告数据：

```python
encoder_id = "com.esri.pyprt.PyEncoder"
encoder_options = {
    'emitGeometry': True,
    'emitReport': True  # 启用报告数据输出
}
```

### 3. 数据提取和处理

从生成的模型中提取报告数据：

```python
for model in models:
    if model:
        report = model.get_report()
        # 处理报告数据
```

## 使用方法

### 1. 基本使用

```python
from scripts.cityengine_processor import CityEngineProcessor

# 创建处理器
processor = CityEngineProcessor()

# 处理文件并获取建筑指标
building_metrics = processor.process_files(
    shp_path="path/to/your.shp",
    rpk_path="path/to/your.rpk", 
    output_dir="path/to/output",
    attributes=your_attributes
)

# 获取建筑指标
if building_metrics:
    print(f"建筑密度: {building_metrics.get('building_density')}")
    print(f"容积率: {building_metrics.get('floor_area_ratio')}")
    print(f"总建筑面积: {building_metrics.get('total_building_area')}")
    print(f"总用地面积: {building_metrics.get('total_parcel_area')}")
    print(f"平均建筑高度: {building_metrics.get('average_building_height')}")
```

### 2. 在主程序中使用

在主程序`urban_design_4agents_read_image_quantitative.py`中，建筑指标获取已经集成：

```python
## 生成3D模型并获取建筑指标
building_metrics = processor.process_files(shp_path, rpk_path, obj_output_path, attributes)

# 打印建筑指标
if building_metrics:
    print("\n🏗️ 建筑指标统计:")
    print(f"   建筑密度: {building_metrics.get('building_density', 'N/A')}")
    print(f"   容积率: {building_metrics.get('floor_area_ratio', 'N/A')}")
    # ... 其他指标
```

## 支持的指标

### 1. 建筑密度 (Building Density)
- **定义**: 建筑底面积与用地面积的比值
- **计算公式**: 建筑底面积 / 用地面积
- **CGA字段**: `建筑密度`, `Building Density`, `building_density`, `JZMD`

### 2. 容积率 (Floor Area Ratio)
- **定义**: 建筑面积与用地面积的比值
- **计算公式**: (建筑底面积 × 平均层数) / 用地面积
- **估算方法**: 使用建筑高度除以3米/层来估算层数

### 3. 建筑面积 (Building Area)
- **定义**: 建筑底面积总和
- **CGA字段**: `建筑底面积`, `Building Area`, `building_area`, `LayoutBD_1_sum`

### 4. 用地面积 (Parcel Area)
- **定义**: 总用地面积
- **CGA字段**: `总用地面积`, `Parcel Area`, `parcel_area`, `ZYDMJ`

### 5. 建筑高度 (Building Height)
- **定义**: 平均建筑高度
- **CGA字段**: `Building Height`, `building_height`, `Building Height.0_sum`

## 数据输出

### 1. JSON文件输出

建筑指标会保存到以下文件：
- `building_metrics.json`: 包含所有建筑指标的JSON文件
- `test_results.json`: 测试结果文件（包含属性和指标）

### 2. 控制台输出

程序会在控制台显示：
- 原始报告数据
- 合并后的报告数据
- 提取的建筑指标
- 计算过程

## 测试

运行测试脚本：

```bash
cd MetaGPT/urban_design
python test_building_metrics.py
```

## 故障排除

### 1. 无法获取报告数据
- 检查CGA规则中是否正确使用了`report()`函数
- 确认RPK文件包含正确的CGA规则
- 验证编码器设置为`emitReport: True`

### 2. 字段名不匹配
- 检查CGA规则中的字段名
- 在`extract_building_metrics()`方法中添加新的字段名匹配

### 3. 数据计算错误
- 检查用地面积是否为0
- 验证建筑高度数据的合理性
- 调整层数估算参数

## 扩展功能

### 1. 添加新的指标

在`extract_building_metrics()`方法中添加新的指标提取逻辑：

```python
# 添加新的字段名匹配
new_metric_keys = ['新指标名', 'New Metric', 'new_metric']

# 查找新指标
for key in new_metric_keys:
    if key in combined_report:
        metrics['new_metric'] = combined_report[key]
        break
```

### 2. 自定义计算逻辑

修改容积率或其他指标的计算方法：

```python
# 自定义容积率计算
if (metrics['total_building_area'] and metrics['total_parcel_area']):
    # 使用自定义的层数估算
    custom_floors = your_custom_calculation()
    metrics['floor_area_ratio'] = (metrics['total_building_area'] * custom_floors) / metrics['total_parcel_area']
```

## 注意事项

1. **字段名匹配**: 确保CGA规则中的字段名与代码中的匹配列表一致
2. **数据精度**: 注意浮点数计算的精度问题
3. **单位一致性**: 确保所有面积和高度数据使用相同的单位
4. **错误处理**: 程序包含完整的错误处理机制，会显示详细的错误信息

## 相关文件

- `scripts/cityengine_processor.py`: 主要的处理器类
- `test_building_metrics.py`: 测试脚本
- `urban_design_4agents_read_image_quantitative.py`: 主程序集成 