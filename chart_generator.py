"""图表生成器模块。

该模块负责生成各种可视化图表，遵循Google Python Style Guide。
使用Pyecharts库生成交互式图表，使用Seaborn库生成静态美化图表。
"""
import base64
import datetime
import io
from typing import Any, Dict, List, Optional

import matplotlib.pyplot as plt
import plotly.graph_objects as go
import seaborn as sns
from pyecharts.charts import Line, Pie, Bar
from pyecharts import options as opts

# 设置Seaborn的风格
sns.set_theme(style="whitegrid", palette="husl")

# 设置中文字体支持
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Arial Unicode MS']  # 设置中文显示字体
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

from config import CHART_HEIGHT, WEEKDAY_NAMES


class ChartGenerator:
    """图表生成器类。
    
    该类负责生成各种类型的图表，包括柱状图、折线图、饼图等。
    """
    
    @staticmethod
    def generate_language_chart(
        language_counts: Dict[str, int]
    ) -> Dict[str, Any]:
        """生成编程语言使用情况柱状图（使用Seaborn美化）。
        
        Args:
            language_counts: 编程语言及其使用次数的字典。
            
        Returns:
            包含base64编码图片的字典。
        """
        if not language_counts:
            return None
        
        languages = list(language_counts.keys())
        counts = list(language_counts.values())
        
        # 创建Seaborn图表
        plt.figure(figsize=(12, 8))
        sns.barplot(x=counts, y=languages, palette="viridis")
        plt.title("GitHub 项目按编程语言分类", fontsize=18, fontweight='bold')
        plt.xlabel("项目数量", fontsize=14)
        plt.ylabel("编程语言", fontsize=14)
        plt.xticks(fontsize=12)
        plt.yticks(fontsize=12)
        plt.tight_layout(pad=2.0)
        
        # 将图表转换为base64编码
        buffer = io.BytesIO()
        plt.savefig(buffer, format="png", dpi=150)
        buffer.seek(0)
        image_base64 = base64.b64encode(buffer.getvalue()).decode("utf-8")
        plt.close()
        
        return {"type": "image", "data": image_base64}
    
    @staticmethod
    def generate_monthly_commits_chart(
        monthly_commits: Dict[int, int], year: int
    ) -> Dict[str, Any]:
        """生成月度提交统计折线图（使用Pyecharts交互式图表）。
        
        Args:
            monthly_commits: 月份（1-12）及其提交次数的字典。
            year: 年份。
            
        Returns:
            Pyecharts图表配置字典。
        """
        # 设置中文月份名称
        chinese_month_names = [
            '一月', '二月', '三月', '四月', '五月', '六月',
            '七月', '八月', '九月', '十月', '十一月', '十二月'
        ]
        month_names = [
            chinese_month_names[month - 1]
            for month in sorted(monthly_commits.keys())
        ]
        month_counts = [
            monthly_commits[month] for month in sorted(monthly_commits.keys())
        ]
        
        # 创建Pyecharts折线图
        line_chart = Line()
        line_chart.add_xaxis(month_names)
        line_chart.add_yaxis(
            "提交次数", 
            month_counts, 
            is_smooth=True,  # 平滑曲线
            itemstyle_opts=opts.ItemStyleOpts(color="#FF6347"),
            linestyle_opts=opts.LineStyleOpts(width=3)
        )
        
        # 设置图表配置
        line_chart.set_global_opts(
            title_opts=opts.TitleOpts(
                title=f"{year} 年度月度提交统计", 
                title_textstyle_opts=opts.TextStyleOpts(font_size=18)
            ),
            xaxis_opts=opts.AxisOpts(
                name="月份", 
                name_textstyle_opts=opts.TextStyleOpts(font_size=14),
                axislabel_opts=opts.LabelOpts(rotate=30, margin=10)
            ),
            yaxis_opts=opts.AxisOpts(
                name="提交次数", 
                name_textstyle_opts=opts.TextStyleOpts(font_size=14),
                axislabel_opts=opts.LabelOpts(margin=10)
            ),
            tooltip_opts=opts.TooltipOpts(
                trigger="axis", 
                formatter="{b}: {c} 次提交"
            ),
            legend_opts=opts.LegendOpts(pos_top=30)
        )
        
        return {"type": "pyecharts", "data": line_chart.dump_options()}
    
    @staticmethod
    def generate_repo_type_chart(
        repo_types: Dict[str, int]
    ) -> Optional[Dict[str, Any]]:
        """生成仓库类型分布饼图（使用Pyecharts交互式饼图）。
        
        Args:
            repo_types: 仓库类型及其数量的字典，键为'public'和'private'。
            
        Returns:
            Pyecharts图表配置字典，如果没有数据则返回None。
        """
        if repo_types.get("public", 0) == 0 and repo_types.get("private", 0) == 0:
            return None
        
        # 创建Pyecharts饼图
        pie_chart = Pie()
        pie_chart.add(
            "",
            [
                ("公开仓库", repo_types.get("public", 0)),
                ("私有仓库", repo_types.get("private", 0))
            ],
            radius=["40%", "70%"],  # 环形图
            itemstyle_opts=opts.ItemStyleOpts(
                border_color="#fff",
                border_width=2
            ),
            label_opts=opts.LabelOpts(
                formatter="{b}: {c} ({d}%)"
            )
        )
        
        # 设置图表配置
        pie_chart.set_global_opts(
            title_opts=opts.TitleOpts(
                title="仓库类型分布",
                title_textstyle_opts=opts.TextStyleOpts(font_size=18),
                pos_top="5%"
            ),
            legend_opts=opts.LegendOpts(
                pos_top="20%",
                orient="horizontal",
                pos_left="center"
            )
        )
        
        return {"type": "pyecharts", "data": pie_chart.dump_options()}
    
    @staticmethod
    def generate_weekly_commits_chart(
        weekly_commits: Dict[int, int]
    ) -> Dict[str, Any]:
        """生成周几提交活跃度柱状图（使用Seaborn美化）。
        
        Args:
            weekly_commits: 星期几（0-6，0为周一）及其提交次数的字典。
            
        Returns:
            包含base64编码图片的字典。
        """
        day_names = WEEKDAY_NAMES
        commit_counts = [weekly_commits.get(day, 0) for day in range(7)]
        
        # 创建Seaborn图表
        plt.figure(figsize=(12, 8))
        sns.barplot(x=day_names, y=commit_counts, palette="rocket")
        plt.title("周几提交活跃度", fontsize=18, fontweight='bold')
        plt.xlabel("星期", fontsize=14)
        plt.ylabel("提交次数", fontsize=14)
        plt.xticks(fontsize=12)
        plt.yticks(fontsize=12)
        plt.tight_layout(pad=2.0)
        
        # 将图表转换为base64编码
        buffer = io.BytesIO()
        plt.savefig(buffer, format="png", dpi=150)
        buffer.seek(0)
        image_base64 = base64.b64encode(buffer.getvalue()).decode("utf-8")
        plt.close()
        
        return {"type": "image", "data": image_base64}
    
    @staticmethod
    def generate_all_charts(
        language_counts: Dict[str, int],
        monthly_commits: Dict[int, int],
        repo_types: Dict[str, int],
        weekly_commits: Dict[int, int],
        year: int,
    ) -> List[Dict[str, Any]]:
        """生成所有图表。
        
        Args:
            language_counts: 编程语言及其使用次数的字典。
            monthly_commits: 月份及其提交次数的字典。
            repo_types: 仓库类型及其数量的字典。
            weekly_commits: 星期几及其提交次数的字典。
            year: 年份。
            
        Returns:
            图表配置字典列表。
        """
        charts = []
        
        # 1. 编程语言使用情况图表
        language_chart = ChartGenerator.generate_language_chart(language_counts)
        if language_chart:
            charts.append(language_chart)
        
        # 2. 月度提交统计图表
        monthly_chart = ChartGenerator.generate_monthly_commits_chart(
            monthly_commits, year
        )
        if monthly_chart:
            charts.append(monthly_chart)
        
        # 3. 仓库类型分布饼图
        repo_type_chart = ChartGenerator.generate_repo_type_chart(repo_types)
        if repo_type_chart:
            charts.append(repo_type_chart)
        
        # 4. 周几提交活跃度图表
        weekly_chart = ChartGenerator.generate_weekly_commits_chart(
            weekly_commits
        )
        if weekly_chart:
            charts.append(weekly_chart)
        
        return charts