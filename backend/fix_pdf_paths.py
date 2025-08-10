#!/usr/bin/env python3
"""
修复数据库中的PDF路径
"""

import asyncio
import os
import sys
from pathlib import Path

# 添加app路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import AsyncSessionLocal, init_db
from app.models.paper import Paper
from sqlalchemy import select, update


async def fix_pdf_paths():
    """修复数据库中的PDF路径"""
    
    print("🔧 修复PDF路径...")
    
    # PDF文件目录 - 使用绝对路径
    pdf_dir = Path("C:/Users/Lenovo/Desktop/quant_sys/data/papers")
    
    if not pdf_dir.exists():
        print(f"❌ PDF目录不存在: {pdf_dir}")
        return False
    
    # 获取所有PDF文件
    pdf_files = list(pdf_dir.glob("*.pdf"))
    print(f"📁 找到 {len(pdf_files)} 个PDF文件")
    
    async with AsyncSessionLocal() as session:
        # 获取所有论文
        papers_query = select(Paper)
        result = await session.execute(papers_query)
        papers = result.scalars().all()
        
        print(f"📚 数据库中有 {len(papers)} 篇论文")
        
        updated_count = 0
        
        for paper in papers:
            # 查找对应的PDF文件
            expected_filename = f"{paper.arxiv_id}.pdf"
            pdf_path = pdf_dir / expected_filename
            
            if pdf_path.exists():
                print(f"✅ 找到PDF: {paper.arxiv_id} -> {pdf_path}")
                
                # 更新数据库记录
                paper.pdf_path = str(pdf_path)
                paper.is_downloaded = True
                updated_count += 1
            else:
                print(f"❌ 未找到PDF: {paper.arxiv_id}")
        
        # 提交更改
        await session.commit()
        print(f"🎉 更新了 {updated_count} 篇论文的PDF路径")
        
        return updated_count > 0


async def verify_paths():
    """验证PDF路径"""
    
    print("\n📊 验证PDF路径...")
    
    async with AsyncSessionLocal() as session:
        # 统计下载情况
        papers_query = select(Paper)
        result = await session.execute(papers_query)
        papers = result.scalars().all()
        
        total_papers = len(papers)
        downloaded_papers = 0
        
        for paper in papers:
            if paper.pdf_path and Path(paper.pdf_path).exists():
                downloaded_papers += 1
            
        print(f"📈 统计结果:")
        print(f"  - 总论文数: {total_papers}")
        print(f"  - 已下载PDF: {downloaded_papers}")
        print(f"  - 下载率: {downloaded_papers/max(total_papers,1)*100:.1f}%")
        
        return downloaded_papers > 0


async def main():
    """主函数"""
    print("🔧 PDF路径修复工具")
    print("=" * 40)
    
    # 初始化数据库
    await init_db()
    
    # 修复路径
    success = await fix_pdf_paths()
    
    if success:
        # 验证结果
        await verify_paths()
        print("\n✅ PDF路径修复完成！现在可以测试文本处理流水线了。")
    else:
        print("\n❌ PDF路径修复失败")


if __name__ == "__main__":
    asyncio.run(main())
