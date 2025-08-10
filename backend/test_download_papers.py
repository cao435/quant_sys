#!/usr/bin/env python3
"""
独立测试脚本：直接下载arXiv论文到本地
不通过API，直接测试下载和数据库保存功能
"""

import asyncio
import os
import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone

# 添加app路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.config import settings
from app.core.database import AsyncSessionLocal, init_db
from app.services.arxiv_crawler import ArxivCrawler
from app.models.paper import Paper


async def test_direct_download():
    """直接测试下载功能，忽略日期过滤"""
    
    print("🚀 开始测试arXiv论文下载...")
    
    # 初始化数据库
    await init_db()
    print("✅ 数据库初始化完成")
    
    # 创建下载目录
    download_dir = Path(settings.PAPERS_DOWNLOAD_DIR)
    download_dir.mkdir(parents=True, exist_ok=True)
    print(f"✅ 下载目录创建完成: {download_dir}")
    
    # 初始化爬虫
    crawler = ArxivCrawler()
    
    try:
        # 1. 获取最新论文（不做日期过滤）
        print("\n📚 获取最新论文...")
        category = "q-fin.PM"
        papers = await crawler._fetch_papers_from_api(category, start=0, max_results=5)
        print(f"✅ 成功获取 {len(papers)} 篇论文")
        
        # 2. 显示论文信息
        print("\n📋 论文列表:")
        for i, paper in enumerate(papers[:3], 1):
            print(f"{i}. {paper.get('arxiv_id', 'N/A')}")
            print(f"   标题: {paper.get('title', 'N/A')[:80]}...")
            print(f"   发布日期: {paper.get('published_date', 'N/A')}")
            print(f"   分类: {paper.get('primary_category', 'N/A')}")
            print()
        
        # 3. 选择前3篇论文进行下载和保存
        selected_papers = papers[:3]
        print(f"\n⬇️ 开始下载前 {len(selected_papers)} 篇论文...")
        
        # 4. 保存到数据库并下载PDF
        async with AsyncSessionLocal() as session:
            for i, paper_data in enumerate(selected_papers, 1):
                try:
                    print(f"\n处理论文 {i}/{len(selected_papers)}: {paper_data.get('arxiv_id')}")
                    
                    # 检查是否已存在
                    existing = await session.get(Paper, paper_data.get('arxiv_id'))
                    if existing:
                        print(f"  ⚠️ 论文已存在，跳过")
                        continue
                    
                    # 创建Paper对象
                    paper = Paper(
                        arxiv_id=paper_data.get('arxiv_id'),
                        title=paper_data.get('title'),
                        abstract=paper_data.get('abstract'),
                        authors=paper_data.get('authors', []),
                        primary_category=paper_data.get('primary_category'),
                        categories=paper_data.get('categories', []),
                        published_date=paper_data.get('published_date'),
                        updated_date=paper_data.get('updated_date'),
                        arxiv_url=paper_data.get('arxiv_url'),
                        pdf_url=paper_data.get('pdf_url'),
                        paper_metadata=paper_data.get('metadata', {}),
                        is_downloaded=False,
                        is_processed=False,
                        is_embedded=False
                    )
                    
                    # 保存到数据库
                    session.add(paper)
                    await session.commit()
                    print(f"  ✅ 已保存到数据库")
                    
                    # 下载PDF
                    try:
                        pdf_path = await crawler.download_pdf(paper_data)
                        
                        if pdf_path and os.path.exists(pdf_path):
                            # 更新数据库中的路径信息
                            paper.pdf_path = pdf_path
                            paper.is_downloaded = True
                            await session.commit()
                            print(f"  ✅ PDF下载成功: {pdf_path}")
                        else:
                            print(f"  ❌ PDF下载失败")
                            
                    except Exception as e:
                        print(f"  ❌ PDF下载出错: {e}")
                        
                except Exception as e:
                    print(f"  ❌ 处理论文出错: {e}")
                    await session.rollback()
                    continue
        
        print(f"\n🎉 测试完成！")
        
        # 5. 验证结果
        print("\n📊 验证下载结果:")
        async with AsyncSessionLocal() as session:
            from sqlalchemy import select, func
            
            # 统计总论文数
            total_result = await session.execute(select(func.count(Paper.id)))
            total_papers = total_result.scalar()
            
            # 统计已下载论文数
            downloaded_result = await session.execute(
                select(func.count(Paper.id)).where(Paper.is_downloaded == True)
            )
            downloaded_papers = downloaded_result.scalar()
            
            print(f"  📚 数据库中总论文数: {total_papers}")
            print(f"  ⬇️ 已下载PDF的论文数: {downloaded_papers}")
            
            # 列出下载的文件
            if download_dir.exists():
                pdf_files = list(download_dir.glob("*.pdf"))
                print(f"  📁 下载目录中的PDF文件数: {len(pdf_files)}")
                for pdf_file in pdf_files:
                    size_mb = pdf_file.stat().st_size / (1024 * 1024)
                    print(f"    - {pdf_file.name} ({size_mb:.1f} MB)")
        
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    # 运行测试
    result = asyncio.run(test_direct_download())
    
    if result:
        print("\n✅ 测试成功！现在可以继续测试处理流水线。")
        print("\n🔄 下一步建议:")
        print("1. 运行 POST /api/v1/pipeline/process/unprocessed 处理论文")
        print("2. 测试文本分块和向量嵌入功能")
        print("3. 测试语义搜索功能")
    else:
        print("\n❌ 测试失败，请检查错误信息。")
    
    sys.exit(0 if result else 1)
