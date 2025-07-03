import os

# 检查RPK文件内容
rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/data/shangye.rpk"

if os.path.exists(rpk_path):
    with open(rpk_path, 'rb') as f:
        # 读取前100个字节
        header = f.read(100)
        print("RPK file header (hex):")
        print(header.hex())
        
        # 尝试读取整个文件
        f.seek(0)
        content = f.read()
        print(f"\nFile size: {len(content)} bytes")
        
        # 尝试解码为文本
        try:
            text_content = content.decode('utf-8', errors='ignore')
            print("\nText content (first 500 chars):")
            print(text_content[:500])
        except:
            print("Cannot decode as text")
            
        # 查找可能的CGA内容
        if b'@StartRule' in content:
            print("\nFound @StartRule in binary content!")
        if b'Far' in content:
            print("Found 'Far' in binary content!")
        if b'extrude' in content:
            print("Found 'extrude' in binary content!")
else:
    print(f"RPK file not found: {rpk_path}") 