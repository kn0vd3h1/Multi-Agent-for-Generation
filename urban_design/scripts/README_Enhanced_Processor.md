# 增强版CityEngine处理器使用说明

## 概述

增强版CityEngine处理器 (`EnhancedCityEngineProcessor`) 是对原有 `CityEngineProcessor` 的扩展，支持按地块修改属性并重新计算建筑指标。主要功能包括：

- ✅ 按地块修改属性
- ✅ 批量修改多个地块属性
- ✅ 修改所有地块的基础属性
- ✅ 重新计算建筑密度、容积率等指标
- ✅ 对比修改前后的指标变化
- ✅ 保存历史修改记录
- ✅ 导出详细报告

## 主要特性

### 1. 单个完整OBJ文件
- 生成一个包含所有地块的完整OBJ文件
- 支持按地块修改属性，但保持单个文件输出
- 便于后续的渲染和处理

### 2. 地块级别的属性控制
- 可以为每个地块设置不同的属性
- 支持批量设置多个地块的属性
- 属性继承机制：地块特定属性会覆盖基础属性

### 3. 实时指标计算
- 修改属性后自动重新生成3D模型
- 实时计算建筑密度、容积率等指标
- 支持指标变化对比分析

### 4. 历史记录管理
- 自动保存每次修改的历史记录
- 支持导出完整的历史报告
- 可以查看指标变化趋势

## 使用方法

### 1. 基础用法

```python
from enhanced_cityengine_processor import EnhancedCityEngineProcessor

# 创建处理器
processor = EnhancedCityEngineProcessor()

# 文件路径
shp_path = "path/to/your/shapefile.shp"
rpk_path = "path/to/your/rpk.rpk"
output_dir = "path/to/output"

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

# 第一次处理
metrics = processor.process_files(shp_path, rpk_path, output_dir, base_attributes)
print(f"建筑密度: {metrics.get('building_density')}")
print(f"容积率: {metrics.get('floor_area_ratio')}")
```

### 2. 修改单个地块属性

```python
# 修改地块0的属性
parcel0_attributes = {
    'height': 50.0,  # 增加高度
    'BD_kuandu': 80.0,  # 增加宽度
    'gao_per': 0.7  # 增加高层比例
}

# 重新计算
updated_metrics = processor.update_parcel_and_recalculate(
    0, parcel0_attributes, rpk_path, output_dir
)

print(f"修改后建筑密度: {updated_metrics.get('building_density')}")
```

### 3. 批量修改多个地块

```python
# 为多个地块设置统一属性
processor.set_parcel_attributes([1, 2, 3], {
    'height': 45.0,
    'BD_kaikou': 0.85
})

# 为特定地块设置特殊属性
processor.set_parcel_attributes(1, {
    'height': 60.0,
    'gao_per': 0.8
})

# 重新计算
updated_metrics = processor.update_parcel_and_recalculate(
    [1, 2, 3], {}, rpk_path, output_dir
)
```

### 4. 修改所有地块的基础属性

```python
# 修改所有地块的基础属性
new_base_attributes = {
    'height': 40.0,
    'setback_dis': 15.0,
    'street_jiao': 60.0,
    'Far': 10.0,
    'BD_kuandu': 70.0,
    'gao_per': 0.6
}

updated_metrics = processor.update_all_parcels_and_recalculate(
    new_base_attributes, rpk_path, output_dir
)
```

### 5. 获取地块信息和指标

```python
# 获取地块列表
parcel_list = processor.get_parcel_list()
for parcel in parcel_list:
    print(f"地块 {parcel['parcel_id']}: 面积={parcel['area']:.2f}")

# 获取当前指标
current_metrics = processor.get_current_metrics()
print(f"当前建筑密度: {current_metrics.get('building_density')}")

# 获取历史记录
history = processor.get_history_metrics()
print(f"历史记录数量: {len(history)}")
```

### 6. 导出报告

```python
# 导出历史报告
history_report_path = "path/to/history_report.json"
processor.export_history_report(history_report_path)
```

## 集成到现有代码

要将增强版处理器集成到您现有的 `urban_design_4agents_read_image_quantitative.py` 中，可以这样修改：

```python
# 替换原有的 CityEngineProcessor
from scripts.enhanced_cityengine_processor import EnhancedCityEngineProcessor

# 创建增强版处理器
processor = EnhancedCityEngineProcessor()

# 使用动态参数
setback_dis = random.uniform(7,20)
street_jiao = random.uniform(30,70)
# ... 其他参数

attributes = {
    'height': 30.0,
    'Mode': 'Visualization',
    'setback_dis': setback_dis,
    'street_jiao': street_jiao,
    # ... 其他属性
}

# 第一次处理
building_metrics = processor.process_files(shp_path, rpk_path, obj_output_path, attributes)

# 修改特定地块
if building_metrics:
    # 修改地块0的属性
    parcel0_attributes = {
        'height': 50.0,
        'BD_kuandu': 100.0,
        'gao_per': 0.8
    }
    
    updated_metrics = processor.update_parcel_and_recalculate(
        0, parcel0_attributes, rpk_path, obj_output_path
    )
    
    # 保存结果
    if updated_metrics:
        metrics_file = os.path.join(obj_output_path, "building_metrics_enhanced.json")
        with open(metrics_file, 'w', encoding='utf-8') as f:
            json.dump(updated_metrics, f, ensure_ascii=False, indent=2, default=str)
```

## 主要方法说明

### 核心方法

| 方法 | 说明 |
|------|------|
| `process_files()` | 第一次处理SHP和RPK文件 |
| `set_base_attributes()` | 设置基础属性（应用于所有地块） |
| `set_parcel_attributes()` | 为特定地块设置属性 |
| `update_parcel_and_recalculate()` | 修改地块属性并重新计算 |
| `update_all_parcels_and_recalculate()` | 修改所有地块基础属性并重新计算 |

### 查询方法

| 方法 | 说明 |
|------|------|
| `get_parcel_list()` | 获取地块列表 |
| `get_current_metrics()` | 获取当前建筑指标 |
| `get_history_metrics()` | 获取历史记录 |
| `get_parcel_attributes()` | 获取特定地块的属性 |

### 工具方法

| 方法 | 说明 |
|------|------|
| `reset_parcel_attributes()` | 重置地块特定属性 |
| `export_history_report()` | 导出历史报告 |
| `print_metrics()` | 打印建筑指标 |
| `print_metrics_comparison()` | 打印指标对比 |

## 输出文件

处理器会生成以下文件：

1. **完整OBJ模型文件**: `complete_model.obj` (包含所有地块的单个文件)
2. **建筑指标文件**: `building_metrics.json`
3. **模型-地块对应关系**: `model_parcel_mapping.json`
4. **历史报告**: `history_report.json`

## 注意事项

1. **地块ID**: 地块ID与SHP文件中的要素索引对应
2. **属性继承**: 地块特定属性会覆盖基础属性
3. **历史记录**: 每次修改都会保存到历史记录中
4. **文件路径**: 确保所有文件路径正确且文件存在
5. **内存使用**: 大量地块处理时注意内存使用情况

## 示例脚本

- `parcel_attributes_demo.py`: 完整功能演示
- `simple_parcel_modification_example.py`: 简化使用示例

运行示例：
```bash
cd MetaGPT/urban_design/scripts
python simple_parcel_modification_example.py
```

## 技术支持

如果遇到问题，请检查：

1. PyPRT是否正确安装
2. 文件路径是否正确
3. SHP文件是否完整（包含.shp, .shx, .dbf, .prj）
4. RPK文件是否有效
5. 输出目录是否有写入权限 