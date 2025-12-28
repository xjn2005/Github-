"""报告生成器模块。

该模块负责生成GitHub年度报告，遵循Google Python Style Guide。
分析数据并生成Markdown格式的报告。
"""
import datetime
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from chart_generator import ChartGenerator
from exceptions import ReportGenerationError
from github_client import GitHubClient

# 配置日志记录器
import logging
logger = logging.getLogger(__name__)


class ReportGenerator:
    """报告生成器类。
    
    该类负责分析GitHub数据并生成年度报告。
    """
    
    def __init__(self, github_client: GitHubClient):
        """初始化报告生成器。
        
        Args:
            github_client: GitHub API客户端实例。
        """
        self.github_client = github_client
        self.current_year = datetime.datetime.now().year
    
    def _analyze_languages(
        self, repos: List[Dict[str, Any]]
    ) -> Dict[str, int]:
        """分析编程语言使用情况。
        
        Args:
            repos: 仓库信息列表。
            
        Returns:
            编程语言及其使用次数的字典。
        """
        languages = [repo.get("language") for repo in repos if repo.get("language")]
        if not languages:
            return {}
        
        language_counts = pd.Series(languages).value_counts()
        return language_counts.to_dict()
    
    def _calculate_repo_statistics(
        self, repos: List[Dict[str, Any]]
    ) -> Tuple[int, int, Dict[str, int]]:
        """计算仓库统计信息。
        
        Args:
            repos: 仓库信息列表。
            
        Returns:
            包含总star数、总fork数和仓库类型分布的元组。
        """
        total_stars = sum(repo.get("stargazers_count", 0) for repo in repos)
        total_forks = sum(repo.get("forks_count", 0) for repo in repos)
        
        repo_types = {"public": 0, "private": 0}
        for repo in repos:
            if repo.get("private", False):
                repo_types["private"] += 1
            else:
                repo_types["public"] += 1
        
        return total_stars, total_forks, repo_types
    
    def _calculate_commit_statistics(
        self, events: List[Dict[str, Any]]
    ) -> Tuple[int, Dict[int, int], Dict[int, int]]:
        """计算提交统计信息。
        
        Args:
            events: 提交事件列表。
            
        Returns:
            包含总提交数、按月统计、按周几统计的元组。
        """
        total_commits = 0
        monthly_commits: Dict[int, int] = {i: 0 for i in range(1, 13)}
        weekly_commits: Dict[int, int] = {i: 0 for i in range(7)}
        
        for event in events:
            # 计算提交数
            # GitHub API的payload.size字段包含实际的提交总数
            # payload.commits数组可能被截断（最多20个）
            payload = event.get("payload", {})
            
            # 优先使用size字段（包含实际的提交总数）
            if "size" in payload and payload["size"] is not None:
                commit_count = int(payload["size"])
                if commit_count <= 0:
                    # 如果size为0或负数，尝试使用commits数组
                    if "commits" in payload and payload["commits"]:
                        commit_count = len(payload["commits"])
                    else:
                        commit_count = 1
            elif "commits" in payload and payload["commits"]:
                # 降级方案：使用commits数组的长度
                commit_count = len(payload["commits"])
            else:
                # 最后的降级方案：假设至少有1个提交
                commit_count = 1
            
            # 添加调试日志
            repo_name = event.get("repo", {}).get("name", "unknown")
            logger.debug(
                f"PushEvent: {repo_name}, size={payload.get('size')}, "
                f"commits数组长度={len(payload.get('commits', []))}, "
                f"计算出的提交数={commit_count}"
            )
            
            total_commits += commit_count
            
            # 按月份统计
            try:
                commit_date = datetime.datetime.strptime(
                    event.get("created_at", ""), "%Y-%m-%dT%H:%M:%SZ"
                )
                monthly_commits[commit_date.month] += commit_count
                
                # 按周几统计（0为周一，6为周日）
                weekday = commit_date.weekday()
                weekly_commits[weekday] += commit_count
            except (ValueError, KeyError) as e:
                logger.warning(f"解析日期失败: {e}")
        
        return total_commits, monthly_commits, weekly_commits
    
    def _analyze_repo_creation_years(
        self, repos: List[Dict[str, Any]]
    ) -> Dict[int, int]:
        """分析仓库创建时间分布。
        
        Args:
            repos: 仓库信息列表。
            
        Returns:
            年份及其创建仓库数量的字典。
        """
        year_created: Dict[int, int] = {}
        for repo in repos:
            try:
                created_at = repo.get("created_at", "")
                if created_at:
                    created_year = datetime.datetime.strptime(
                        created_at, "%Y-%m-%dT%H:%M:%SZ"
                    ).year
                    year_created[created_year] = year_created.get(created_year, 0) + 1
            except (ValueError, KeyError) as e:
                logger.warning(f"解析创建时间失败: {e}")
        
        return year_created
    
    def _generate_markdown_report(
        self,
        repos: List[Dict[str, Any]],
        language_counts: Dict[str, int],
        total_stars: int,
        total_forks: int,
        total_commits: int,
        repo_types: Dict[str, int],
        most_popular_repo: Optional[Dict[str, Any]],
        monthly_commits: Dict[int, int],
        weekly_commits: Dict[int, int],
        year_created: Dict[int, int],
    ) -> str:
        """生成Markdown格式的报告。
        
        Args:
            repos: 仓库信息列表。
            language_counts: 编程语言及其使用次数的字典。
            total_stars: 总star数。
            total_forks: 总fork数。
            total_commits: 总提交数。
            repo_types: 仓库类型分布。
            most_popular_repo: 最受欢迎的仓库信息。
            monthly_commits: 月度提交统计。
            weekly_commits: 周几提交统计。
            year_created: 仓库创建年份分布。
            
        Returns:
            Markdown格式的报告字符串。
        """
        username = self.github_client.username
        year = self.current_year
        
        report = f"# GitHub 年度报告 - {username} ({year})\n\n"
        report += f"## 概览\n"
        report += (
            f"总共有 {len(repos)} 个仓库，"
            f"其中 {repo_types['public']} 个公开，"
            f"{repo_types['private']} 个私有。\n"
        )
        
        if language_counts:
            report += f"使用了 {len(language_counts)} 种编程语言。\n"
        else:
            report += f"未检测到使用特定编程语言的仓库。\n"
        
        report += f"总获得 {total_stars} 个Star和 {total_forks} 个Fork。\n"
        report += f"本年度共提交 {total_commits} 次代码。\n\n"
        
        if language_counts:
            report += f"## 编程语言使用情况\n"
            report += f"最常用的编程语言：\n"
            for lang, count in language_counts.items():
                report += f"- {lang}: {count} 个仓库\n"
            report += "\n"
        
        if most_popular_repo:
            report += f"## 最受欢迎的仓库\n"
            report += f"**{most_popular_repo['name']}**\n"
            report += f"Star数：{most_popular_repo['stargazers_count']}\n"
            report += f"Fork数：{most_popular_repo['forks_count']}\n"
            description = most_popular_repo.get("description") or "无描述"
            report += f"描述：{description}\n"
            
            try:
                created_at = datetime.datetime.strptime(
                    most_popular_repo["created_at"], "%Y-%m-%dT%H:%M:%SZ"
                ).strftime("%Y-%m-%d")
                updated_at = datetime.datetime.strptime(
                    most_popular_repo["updated_at"], "%Y-%m-%dT%H:%M:%SZ"
                ).strftime("%Y-%m-%d")
                report += f"创建时间：{created_at}\n"
                report += f"最后更新：{updated_at}\n"
            except (ValueError, KeyError):
                pass
            report += "\n"
        
        report += f"## 提交活动统计\n"
        report += f"### 月度提交\n"
        for month in sorted(monthly_commits.keys()):
            month_name = datetime.datetime(year, month, 1).strftime("%B")
            report += f"- {month_name}: {monthly_commits[month]} 次提交\n"
        
        report += "\n### 周几提交活跃度\n"
        day_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
        for day in range(7):
            report += f"- {day_names[day]}: {weekly_commits[day]} 次提交\n"
        
        report += f"\n## 仓库创建时间分布\n"
        for year_val in sorted(year_created.keys()):
            report += f"- {year_val}年: 创建 {year_created[year_val]} 个仓库\n"
        
        return report
    
    def generate_report(
        self, year: Optional[int] = None
    ) -> Tuple[str, List[Dict[str, Any]]]:
        """生成完整的年度报告。
        
        Args:
            year: 年份（可选），如果未指定则使用当前年份。
            
        Returns:
            包含报告文本和图表配置列表的元组。
            
        Raises:
            ReportGenerationError: 当报告生成失败时。
        """
        if year is None:
            year = self.current_year
        
        try:
            # 获取数据
            logger.info(f"开始生成 {year} 年度报告")
            repos = self.github_client.fetch_repositories()
            if not repos:
                error_msg = "未能获取到数据，请检查GitHub用户名是否正确或网络连接是否正常"
                logger.warning(error_msg)
                return error_msg, []
            
            # 优先使用GraphQL API获取贡献统计数据（与GitHub贡献图表一致）
            try:
                # 使用GraphQL API获取贡献统计数据（与GitHub贡献图表一致）
                contributions_data = self.github_client.fetch_contributions(year)
                total_commits = contributions_data.get("total_contributions", 0)
                monthly_commits = contributions_data.get("contributions_by_month", {})
                weekly_commits = contributions_data.get("contributions_by_weekday", {})
                
                # 从贡献数据中获取提交贡献数（更准确）
                total_commit_contributions = contributions_data.get(
                    "total_commit_contributions", total_commits
                )
                if total_commit_contributions > 0:
                    total_commits = total_commit_contributions
                
                logger.info(f"使用GraphQL API获取贡献数据: 总提交次数 = {total_commits}")
                
            except Exception as e:
                # 如果GraphQL API失败，回退到使用Events API
                logger.warning(f"GraphQL API获取贡献数据失败，回退到Events API: {e}")
                events = self.github_client.fetch_user_commits(year)
                (
                    total_commits,
                    monthly_commits,
                    weekly_commits,
                ) = self._calculate_commit_statistics(events)
                logger.info(f"使用Events API: 共获取到 {len(events)} 个PushEvent，总提交次数 = {total_commits}")
            
            # 分析数据
            language_counts = self._analyze_languages(repos)
            total_stars, total_forks, repo_types = self._calculate_repo_statistics(
                repos
            )
            
            # 找出最受欢迎的仓库
            most_popular_repo = (
                max(repos, key=lambda x: x.get("stargazers_count", 0), default=None)
                if repos
                else None
            )
            
            # 分析仓库创建时间分布
            year_created = self._analyze_repo_creation_years(repos)
            
            # 生成报告
            report = self._generate_markdown_report(
                repos,
                language_counts,
                total_stars,
                total_forks,
                total_commits,
                repo_types,
                most_popular_repo,
                monthly_commits,
                weekly_commits,
                year_created,
            )
            
            # 生成图表
            charts = ChartGenerator.generate_all_charts(
                language_counts,
                monthly_commits,
                repo_types,
                weekly_commits,
                year,
            )
            
            logger.info(f"报告生成完成，图表数量: {len(charts)}")
            return report, charts
            
        except Exception as e:
            logger.error(f"数据分析错误: {e}", exc_info=True)
            raise ReportGenerationError(f"数据分析过程中发生错误：{str(e)}") from e

