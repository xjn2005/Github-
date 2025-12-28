"""配置模块 - 管理应用程序的配置和常量。

该模块遵循Google Python Style Guide，集中管理所有配置项和常量。
"""
import os
from typing import List

# GitHub API配置
GITHUB_API_URL: str = "https://api.github.com"
GITHUB_GRAPHQL_URL: str = "https://api.github.com/graphql"  # GraphQL API端点
GITHUB_API_TIMEOUT: int = 10  # 请求超时时间（秒）
GITHUB_API_PER_PAGE: int = 100  # 每页获取的仓库数量
GITHUB_API_MAX_PAGES: int = 10  # 最大请求页数限制

# 默认配置值
DEFAULT_GITHUB_USERNAME: str = "xjn2005"
DEFAULT_GITHUB_TOKEN: str = ""

# 环境变量键名
ENV_GITHUB_USERNAME: str = "GITHUB_USERNAME"
ENV_GITHUB_TOKEN: str = "GITHUB_TOKEN"

# 请求头配置
USER_AGENT: str = "GitHubAnnualReport/1.0"

# 时间相关配置
DAYS_IN_YEAR: int = 365  # 年度报告统计的天数
RATE_LIMIT_SLEEP_INTERVAL: int = 5  # 每5页请求后等待的页数
RATE_LIMIT_SLEEP_TIME: float = 1.0  # 等待时间（秒）

# 图表配置
CHART_HEIGHT: int = 400
TOP_REPOS_COUNT: int = 10  # 显示前N个仓库

# 周几名称
WEEKDAY_NAMES: List[str] = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


class Config:
    """应用程序配置类。
    
    该类管理应用程序的所有配置项，支持从环境变量读取配置。
    
    Attributes:
        github_username: GitHub用户名，优先从环境变量获取。
        github_token: GitHub API令牌，优先从环境变量获取。
    """
    
    def __init__(self):
        """初始化配置，从环境变量读取值。"""
        self.github_username: str = os.environ.get(
            ENV_GITHUB_USERNAME, DEFAULT_GITHUB_USERNAME
        )
        self.github_token: str = os.environ.get(
            ENV_GITHUB_TOKEN, DEFAULT_GITHUB_TOKEN
        )
    
    def get_github_username(self) -> str:
        """获取GitHub用户名。
        
        Returns:
            GitHub用户名字符串。
        """
        return self.github_username
    
    def get_github_token(self) -> str:
        """获取GitHub API令牌。
        
        Returns:
            GitHub API令牌字符串，如果未设置则返回空字符串。
        """
        return self.github_token

