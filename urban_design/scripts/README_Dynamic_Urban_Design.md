# 动态城市设计功能使用说明

## 概述

动态城市设计功能集成了增强版CityEngine处理器、Blender渲染和Diffusion生成，支持动态调节地块属性并重新生成整个设计流程。

## 主要功能

### 1. 完整的城市设计流程
- **CityEngine处理**: 从SHP和RPK文件生成3D建筑模型
- **指标计算**: 自动计算建筑密度、容积率等关键指标
- **Blender渲染**: 生成布局图片
- **Diffusion生成**: 基于布局生成渲染图片

### 2. 动态调节功能
- **全局调节**: 修改所有地块的基础属性
- **局部调节**: 修改特定地块的属性
- **实时重新生成**: 每次调节后自动重新生成模型、布局和渲染

### 3. 状态管理
- **迭代追踪**: 记录每次调节的迭代次数
- **状态报告**: 导出详细的状态信息
- **指标对比**: 对比调节前后的建筑指标

## 使用方法

### 基本使用

```python
from urban_design_4agents_read_image_quantitative import DynamicUrbanDesignController

# 创建控制器
controller = DynamicUrbanDesignController(
    shp_path="path/to/shapefile.shp",
    rpk_path="path/to/rulepackage.rpk",
    output_dir="path/to/output"
)

# 生成初始模型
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

initial_metrics = controller.generate_initial_model(base_attributes)

# 渲染布局
layout_path = controller.render_layout_with_blender()

# 生成渲染图片
rendered_path = controller.generate_rendered_image(layout_path)
```

### 动态调节

#### 1. 修改所有地块
```python
# 修改所有地块的基础属性
new_base_attributes = {
    'height': 40.0,  # 增加高度
    'Mode': 'Visualization',
    'setback_dis': 15.0,  # 增加退线
    'street_jiao': 60.0,  # 增加街道角度
    'Far': 10.0,  # 增加容积率
    'BD_kuandu': 70.0,  # 增加宽度
    'BD_kaikou': 0.85,  # 调整开口
    'gao_per': 0.6,  # 增加高层比例
    'zhong_per': 0.25,  # 调整中层比例
    'di_per': 0.15  # 调整低层比例
}

updated_metrics = controller.update_all_parcels_and_regenerate(new_base_attributes)
```

#### 2. 修改特定地块
```python
# 修改地块0的属性
parcel0_attributes = {
    'height': 50.0,  # 增加高度
    'BD_kuandu': 80.0,  # 增加宽度
    'gao_per': 0.7  # 增加高层比例
}

final_metrics = controller.update_specific_parcels_and_regenerate(0, parcel0_attributes)

# 修改多个地块
parcel_attributes = {
    'height': 45.0,
    'BD_kuandu': 75.0,
    'gao_per': 0.65
}

final_metrics = controller.update_specific_parcels_and_regenerate([1, 2, 3], parcel_attributes)
```

### 状态管理

```python
# 获取当前状态
current_state = controller.get_current_state()
print(f"当前迭代次数: {current_state['iteration_count']}")
print(f"当前建筑密度: {current_state['current_metrics'].get('building_density', 'N/A')}")

# 导出状态报告
report_path = controller.export_state_report()
```

## 输出文件

每次运行会生成以下文件：

1. **3D模型**: `complete_model.obj` - 包含所有地块的完整3D模型
2. **布局图片**: `layout_render_{iteration}.png` - Blender渲染的布局图片
3. **渲染图片**: `rendered_image_{iteration}.png` - Diffusion生成的渲染图片
4. **状态报告**: `state_report_{iteration}.json` - 详细的状态信息
5. **建筑指标**: `building_metrics.json` - 建筑密度、容积率等指标

## 关键特性

### 1. 单个OBJ文件
- 生成一个包含所有地块的完整OBJ文件
- 避免多个OBJ文件的管理复杂性
- 便于后续处理和渲染

### 2. 地块对应关系
- 保持模型与地块的稳定对应关系
- 支持按地块ID进行精确调节
- 提供地块信息查询功能

### 3. 实时指标计算
- 每次调节后自动重新计算建筑指标
- 支持指标变化对比
- 提供详细的指标报告

### 4. 完整流程集成
- CityEngine → Blender → Diffusion 完整流程
- 每次调节后自动重新生成所有输出
- 支持自定义提示词和参数

## 注意事项

1. **PyPRT依赖**: 需要正确安装PyPRT和CityEngine SDK
2. **Blender路径**: 确保Blender可执行文件路径正确
3. **WebUI服务**: 确保Stable Diffusion WebUI服务正在运行
4. **文件路径**: 使用绝对路径避免路径问题
5. **内存管理**: 大型模型可能需要较多内存

## 示例运行

```bash
# 运行完整的动态城市设计演示
python urban_design_4agents_read_image_quantitative.py
```

这将执行完整的动态城市设计流程，包括：
1. 生成初始模型
2. 渲染布局
3. 生成渲染图片
4. 演示动态调节功能
5. 导出状态报告

## 扩展功能

### 集成评估Agent
可以将动态调节功能与评估Agent集成：

```python
# 根据评估结果动态调节
evaluation_result = evaluate_design(rendered_image)
if evaluation_result['score'] < 7.0:
    # 根据评估建议调节参数
    adjustment = generate_adjustment(evaluation_result['suggestion'])
    updated_metrics = controller.update_all_parcels_and_regenerate(adjustment)
```

### 批量调节
```python
# 批量调节多个参数组合
parameter_combinations = [
    {'height': 30.0, 'Far': 8.0},
    {'height': 40.0, 'Far': 10.0},
    {'height': 50.0, 'Far': 12.0}
]

for params in parameter_combinations:
    metrics = controller.update_all_parcels_and_regenerate(params)
    print(f"参数 {params}: 建筑密度 {metrics.get('building_density', 'N/A')}")
```

这个动态城市设计功能为您提供了一个完整的、可调节的城市设计工作流程，支持从初始设计到最终优化的全过程管理。 