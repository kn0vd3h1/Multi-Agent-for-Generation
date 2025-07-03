import os
import re

# 检查RPK文件内容
rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/rules/shangye.rpk"

print("🔍 详细检查RPK文件内容")
print("=" * 60)

if os.path.exists(rpk_path):
    with open(rpk_path, 'rb') as f:
        content = f.read()
        
    print(f"文件大小: {len(content)} 字节")
    
    # 尝试解码为文本
    try:
        text_content = content.decode('utf-8', errors='ignore')
        print(f"\n文本内容长度: {len(text_content)} 字符")
        
        # 查找关键内容
        print("\n🔍 查找关键内容:")
        
        # 查找Far相关
        far_matches = re.findall(r'Far[^a-zA-Z0-9_]*[=:][^;\n]*', text_content, re.IGNORECASE)
        if far_matches:
            print(f"✅ 找到Far相关定义: {far_matches}")
        else:
            print("❌ 未找到Far相关定义")
        
        # 查找extrude相关
        extrude_matches = re.findall(r'extrude[^;]*', text_content, re.IGNORECASE)
        if extrude_matches:
            print(f"✅ 找到extrude调用: {extrude_matches}")
        else:
            print("❌ 未找到extrude调用")
        
        # 查找attr定义
        attr_matches = re.findall(r'attr\s+[^=]+=[^;\n]*', text_content, re.IGNORECASE)
        if attr_matches:
            print(f"✅ 找到attr定义: {attr_matches}")
        else:
            print("❌ 未找到attr定义")
        
        # 查找@StartRule
        if '@StartRule' in text_content:
            print("✅ 找到@StartRule")
        else:
            print("❌ 未找到@StartRule")
        
        # 查找你提到的变量
        variables = ['ZYDMJ', 'GCYDMJ', 'DCYDMJ', 'ZCYDMJ', 'gao_per', 'zhong_per', 'di_per']
        for var in variables:
            if var in text_content:
                print(f"✅ 找到变量: {var}")
            else:
                print(f"❌ 未找到变量: {var}")
        
        # 显示前1000个字符
        print(f"\n📄 RPK文件前1000个字符:")
        print(text_content[:1000])
        
    except Exception as e:
        print(f"❌ 解码失败: {e}")
        
        # 直接搜索二进制内容
        print("\n🔍 在二进制内容中搜索:")
        if b'Far' in content:
            print("✅ 二进制内容中包含'Far'")
        else:
            print("❌ 二进制内容中不包含'Far'")
            
        if b'extrude' in content:
            print("✅ 二进制内容中包含'extrude'")
        else:
            print("❌ 二进制内容中不包含'extrude'")
            
        if b'@StartRule' in content:
            print("✅ 二进制内容中包含'@StartRule'")
        else:
            print("❌ 二进制内容中不包含'@StartRule'")
else:
    print(f"❌ RPK文件不存在: {rpk_path}")

print("\n" + "=" * 60)
print("💡 建议:")
print("1. 如果RPK中没有找到Far相关定义，说明RPK打包的CGA版本不对")
print("2. 需要在CityEngine中重新导出RPK，确保包含最新的CGA规则")
print("3. 导出时选择包含Far参数的CGA文件作为主规则文件") 