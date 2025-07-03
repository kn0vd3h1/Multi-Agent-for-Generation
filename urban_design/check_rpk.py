import zipfile
import os

# 检查RPK文件内容
rpk_path = "E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/data/shangye.rpk"

if os.path.exists(rpk_path):
    with zipfile.ZipFile(rpk_path, 'r') as z:
        print("Files in RPK:")
        for f in z.namelist():
            print(f"  - {f}")
            
        # 查找CGA文件
        cga_files = [f for f in z.namelist() if f.endswith('.cga')]
        if cga_files:
            print(f"\nFound CGA files: {cga_files}")
            for cga_file in cga_files:
                print(f"\n=== Content of {cga_file} ===")
                with z.open(cga_file) as f:
                    content = f.read().decode('utf-8', errors='ignore')
                    print(content)
        else:
            print("No CGA files found in RPK")
else:
    print(f"RPK file not found: {rpk_path}") 