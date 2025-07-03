import os
import re
import zipfile
import struct

# 检查RPK文件内容
rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/rules/shangye.rpk"

print("🔍 深入检查RPK文件内容")
print("=" * 60)

if os.path.exists(rpk_path):
    with open(rpk_path, 'rb') as f:
        content = f.read()
        
    print(f"文件大小: {len(content)} 字节")
    
    # 方法1: 尝试作为zip文件解压
    print("\n🔍 方法1: 尝试作为zip文件解压")
    try:
        with zipfile.ZipFile(rpk_path, 'r') as z:
            print("✅ RPK是有效的zip文件")
            print("文件列表:")
            for file_info in z.filelist:
                print(f"  - {file_info.filename} ({file_info.file_size} 字节)")
                
            # 查找.cga文件
            cga_files = [f for f in z.namelist() if f.endswith('.cga')]
            if cga_files:
                print(f"\n找到CGA文件: {cga_files}")
                for cga_file in cga_files:
                    print(f"\n=== {cga_file} 内容 ===")
                    with z.open(cga_file) as f:
                        cga_content = f.read().decode('utf-8', errors='ignore')
                        print(cga_content)
                        
                        # 检查是否包含Far
                        if 'Far' in cga_content:
                            print(f"✅ {cga_file} 包含Far定义")
                        else:
                            print(f"❌ {cga_file} 不包含Far定义")
            else:
                print("❌ 未找到.cga文件")
                
    except zipfile.BadZipFile:
        print("❌ RPK不是有效的zip文件")
        
        # 方法2: 查找二进制模式
        print("\n🔍 方法2: 查找二进制模式")
        
        # 查找可能的文本片段
        text_patterns = [
            b'Far', b'extrude', b'@StartRule', b'attr', 
            b'ZYDMJ', b'GCYDMJ', b'DCYDMJ', b'ZCYDMJ',
            b'gao_per', b'zhong_per', b'di_per'
        ]
        
        for pattern in text_patterns:
            if pattern in content:
                print(f"✅ 找到二进制模式: {pattern}")
                # 显示上下文
                pos = content.find(pattern)
                start = max(0, pos - 50)
                end = min(len(content), pos + 50)
                context = content[start:end]
                try:
                    print(f"   上下文: {context.decode('utf-8', errors='ignore')}")
                except:
                    print(f"   上下文: {context}")
            else:
                print(f"❌ 未找到二进制模式: {pattern}")
        
        # 方法3: 尝试不同的编码
        print("\n🔍 方法3: 尝试不同编码")
        encodings = ['utf-8', 'utf-16', 'utf-16le', 'utf-16be', 'latin1', 'cp1252']
        
        for encoding in encodings:
            try:
                text_content = content.decode(encoding, errors='ignore')
                if 'Far' in text_content:
                    print(f"✅ 使用 {encoding} 编码找到Far")
                    # 显示Far相关内容
                    far_lines = [line for line in text_content.split('\n') if 'Far' in line]
                    for line in far_lines[:5]:  # 显示前5行
                        print(f"   {line}")
                    break
                elif 'extrude' in text_content:
                    print(f"✅ 使用 {encoding} 编码找到extrude")
                    break
            except Exception as e:
                continue
        
        # 方法4: 查找文件头
        print("\n🔍 方法4: 检查文件头")
        header = content[:100]
        print(f"文件头(hex): {header.hex()}")
        
        # 检查是否是7z格式
        if header.startswith(b'7z'):
            print("✅ 文件头显示这是7z压缩格式")
        elif header.startswith(b'PK'):
            print("✅ 文件头显示这是zip格式")
        else:
            print("❌ 未知文件格式")
else:
    print(f"❌ RPK文件不存在: {rpk_path}")

print("\n" + "=" * 60)
print("💡 分析结果:")
print("如果RPK是压缩格式但无法解压，可能需要:")
print("1. 使用CityEngine的专用工具解压RPK")
print("2. 检查RPK是否损坏")
print("3. 重新导出RPK时选择不同的压缩选项") 