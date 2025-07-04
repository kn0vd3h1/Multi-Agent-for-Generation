'''
Created on Jul 4, 2025

@author: 12407
'''

# scripts/export_topview_from_bookmark.py
from scripting import *

def export_topview(img_path, w=4096, h=4096):
    view = ce.get3DViews()[0]
    view.restoreBookmark("TopView", False)   # 不要动画，直接跳
    ce.waitForUIIdle()                      # 等 UI 更新
    view.snapshot(ce.toFSPath(img_path), w, h)  # 导出图片

if __name__ == "__main__":
    print("111")
    ce = CE()
    ce.export_topview("E:/HKUST/202505_Agent_Urban_Design/MetaGPT/workspace_ce/initial/images/top_view111.png")