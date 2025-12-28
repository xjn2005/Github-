"""GitHub API客户端模块。

该模块负责与GitHub API进行交互，遵循Google Python Style Guide。
提供获取仓库数据、提交活动等功能。
"""
import datetime
import json
import logging
import time
from typing import Any, Dict, List, Optional

import requests

from config import (
    GITHUB_API_MAX_PAGES,
    GITHUB_API_PER_PAGE,
    GITHUB_API_TIMEOUT,
    GITHUB_API_URL,
    GITHUB_GRAPHQL_URL,
    RATE_LIMIT_SLEEP_INTERVAL,
    RATE_LIMIT_SLEEP_TIME,
    USER_AGENT,
    DAYS_IN_YEAR,
)
from exceptions import (
    GitHubAPIError,
    GitHubAuthenticationError,
    GitHubNotFoundError,
    GitHubRateLimitError,
    GitHubTimeoutError,
)

# 配置日志记录器
logger = logging.getLogger(__name__)


class GitHubClient:
    """GitHub API客户端类。
    
    该类封装了与GitHub API的交互逻辑，提供获取仓库、提交活动等功能。
    
    Attributes:
        username: GitHub用户名。
        token: GitHub API令牌（可选）。
        base_url: GitHub API基础URL。
        timeout: 请求超时时间（秒）。
    """
    
    def __init__(
        self,
        username: str,
        token: Optional[str] = None,
        base_url: str = GITHUB_API_URL,
        timeout: int = GITHUB_API_TIMEOUT,
    ):
        """初始化GitHub客户端。
        
        Args:
            username: GitHub用户名。
            token: GitHub API令牌（可选）。
            base_url: GitHub API基础URL，默认为config中的值。
            timeout: 请求超时时间（秒），默认为config中的值。
        """
        self.username = username
        self.token = token
        self.base_url = base_url
        self.timeout = timeout
        self._headers = self._build_headers()
    
    def _build_headers(self) -> Dict[str, str]:
        """构建HTTP请求头。
        
        Returns:
            包含User-Agent和可选Authorization的请求头字典。
        """
        headers = {"User-Agent": USER_AGENT}
        if self.token:
            headers["Authorization"] = f"token {self.token}"
        return headers
    
    def _handle_api_error(self, response: requests.Response) -> None:
        """处理API错误响应。
        
        Args:
            response: HTTP响应对象。
            
        Raises:
            GitHubAuthenticationError: 当状态码为401时。
            GitHubNotFoundError: 当状态码为404时。
            GitHubRateLimitError: 当状态码为403且为速率限制时。
            GitHubAPIError: 其他API错误。
        """
        status_code = response.status_code
        
        if status_code == 401:
            raise GitHubAuthenticationError(
                "GitHub API认证失败，请检查API令牌是否有效"
            )
        elif status_code == 404:
            raise GitHubNotFoundError(
                f"GitHub用户 '{self.username}' 不存在或不可访问"
            )
        elif status_code == 403:
            try:
                error_data = response.json()
                message = error_data.get("message", "")
                if "API rate limit exceeded" in message:
                    raise GitHubRateLimitError(
                        "GitHub API速率限制已达上限！请提供有效的API令牌以获得更高的速率限制。"
                    )
                else:
                    raise GitHubAPIError(
                        f"GitHub API请求限制: {message}"
                    )
            except (ValueError, KeyError):
                raise GitHubAPIError(
                    "GitHub API请求限制，请稍后再试或提供有效的API令牌"
                )
        else:
            raise GitHubAPIError(
                f"GitHub API请求失败，状态码: {status_code}"
            )
    
    def fetch_repositories(self) -> List[Dict[str, Any]]:
        """获取用户的所有公共仓库。
        
        Returns:
            仓库信息列表，每个元素是一个包含仓库信息的字典。
            
        Raises:
            GitHubTimeoutError: 当请求超时时。
            GitHubAPIError: 当API请求失败时。
        """
        repos: List[Dict[str, Any]] = []
        page = 1
        per_page = GITHUB_API_PER_PAGE
        
        logger.info(f"开始获取 {self.username} 的仓库数据")
        logger.info(f"使用令牌: {'是' if self.token else '否'}")
        
        while True:
            url = f"{self.base_url}/users/{self.username}/repos"
            params = {"page": page, "per_page": per_page}
            
            try:
                logger.debug(f"请求URL: {url}, 参数: {params}")
                response = requests.get(
                    url, headers=self._headers, params=params, timeout=self.timeout
                )
                logger.debug(f"响应状态码: {response.status_code}")
                
                if not response.ok:
                    self._handle_api_error(response)
                
                page_repos = response.json()
                logger.info(f"第 {page} 页获取到 {len(page_repos)} 个仓库")
                
                if not page_repos:
                    break
                
                repos.extend(page_repos)
                page += 1
                
            except requests.exceptions.Timeout as e:
                logger.error(f"请求超时: {e}")
                raise GitHubTimeoutError(f"请求GitHub API超时: {e}") from e
            except requests.exceptions.RequestException as e:
                logger.error(f"获取GitHub数据失败: {e}")
                if hasattr(e, "response") and e.response is not None:
                    self._handle_api_error(e.response)
                raise GitHubAPIError(f"获取GitHub数据失败: {e}") from e
        
        logger.info(f"总共获取到 {len(repos)} 个仓库")
        return repos
    
    def fetch_user_commits(
        self, year: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """获取用户的年度提交活动。
        
        Args:
            year: 年份（可选），如果未指定则获取过去365天的数据。
            
        Returns:
            提交事件列表，每个元素是一个PushEvent字典。
            
        Raises:
            GitHubTimeoutError: 当请求超时时。
            GitHubAPIError: 当API请求失败时。
        """
        logger.info(f"开始获取 {self.username} 的提交活动")
        
        # 计算时间范围
        if year:
            # 如果指定了年份，获取该年份的完整数据（1月1日到12月31日）
            start_date = datetime.datetime(year, 1, 1).isoformat() + "Z"
            end_date = datetime.datetime(year, 12, 31, 23, 59, 59).isoformat() + "Z"
        else:
            # 如果未指定年份，获取过去365天的数据
            end_date = datetime.datetime.now().isoformat() + "Z"
            start_date = (
                datetime.datetime.now() - datetime.timedelta(days=DAYS_IN_YEAR)
            ).isoformat() + "Z"
        
        logger.info(f"时间范围: {start_date} 至 {end_date}")
        
        events: List[Dict[str, Any]] = []
        page = 1
        per_page = GITHUB_API_PER_PAGE
        max_pages = GITHUB_API_MAX_PAGES
        
        try:
            while page <= max_pages:
                url = f"{self.base_url}/users/{self.username}/events"
                params = {"page": page, "per_page": per_page}
                
                try:
                    response = requests.get(
                        url,
                        headers=self._headers,
                        params=params,
                        timeout=self.timeout,
                    )
                    
                    if not response.ok:
                        self._handle_api_error(response)
                    
                    page_events = response.json()
                    if not page_events:
                        logger.info(f"第 {page} 页没有事件，结束获取")
                        break
                    
                    logger.info(f"第 {page} 页获取到 {len(page_events)} 个事件")
                    
                    # 过滤出在时间范围内的PushEvent
                    filtered_events = []
                    for event in page_events:
                        if event.get("type") == "PushEvent":
                            event_date = event.get("created_at", "")
                            if start_date <= event_date <= end_date:
                                filtered_events.append(event)
                    
                    logger.info(
                        f"第 {page} 页过滤出 {len(filtered_events)} 个有效PushEvent"
                    )
                    
                    if filtered_events:
                        events.extend(filtered_events)
                    
                    # 检查是否所有事件都早于开始日期
                    all_events_before_start = all(
                        event.get("created_at", "") < start_date
                        for event in page_events
                    )
                    if all_events_before_start:
                        logger.info(
                            f"第 {page} 页所有事件都早于开始日期，结束获取"
                        )
                        break
                    
                    page += 1
                    
                    # 避免请求过于频繁
                    if page % RATE_LIMIT_SLEEP_INTERVAL == 0:
                        logger.debug("请求频率控制：等待1秒")
                        time.sleep(RATE_LIMIT_SLEEP_TIME)
                        
                except requests.exceptions.Timeout:
                    logger.warning(f"请求超时，尝试下一页")
                    page += 1
                    continue
                except requests.exceptions.RequestException as e:
                    logger.warning(f"第 {page} 页请求失败: {e}")
                    if (
                        hasattr(e, "response")
                        and e.response is not None
                        and e.response.status_code == 403
                    ):
                        logger.warning(
                            "403错误，可能是API速率限制，请检查令牌权限"
                        )
                    page += 1
                    continue
            
            logger.info(f"完成获取，共获取到 {len(events)} 个PushEvent")
            
            # 打印统计信息用于调试
            if events:
                logger.debug(
                    f"最早事件日期: {events[-1].get('created_at', 'N/A')}"
                )
                logger.debug(
                    f"最晚事件日期: {events[0].get('created_at', 'N/A')}"
                )
            
            return events
            
        except Exception as e:
            logger.error(f"处理提交活动时发生意外错误: {e}", exc_info=True)
            raise GitHubAPIError(f"获取提交活动失败: {e}") from e
    
    def fetch_contributions(
        self, year: Optional[int] = None
    ) -> Dict[str, Any]:
        """使用GraphQL API获取用户的贡献统计数据。
        
        这个方法获取GitHub贡献图表中显示的准确提交次数，与GitHub个人主页显示的贡献图表一致。
        
        Args:
            year: 年份（可选），如果未指定则获取当前年份的数据。
            
        Returns:
            包含贡献统计数据的字典，包括：
            - total_contributions: 总贡献数（提交次数）
            - contributions_by_month: 按月份统计的贡献数
            - contributions_by_weekday: 按周几统计的贡献数
            
        Raises:
            GitHubAPIError: 当API请求失败时。
            GitHubAuthenticationError: 当需要认证但令牌无效时。
        """
        if not self.token:
            raise GitHubAuthenticationError(
                "获取贡献统计数据需要GitHub API令牌，请提供有效的令牌"
            )
        
        if year is None:
            year = datetime.datetime.now().year
        
        # 计算时间范围（该年份的1月1日到12月31日）
        from_date = f"{year}-01-01T00:00:00Z"
        to_date = f"{year}-12-31T23:59:59Z"
        
        logger.info(f"开始获取 {self.username} 在 {year} 年的贡献统计数据")
        
        # GraphQL查询
        query = """
        query($username: String!, $from: DateTime!, $to: DateTime!) {
            user(login: $username) {
                contributionsCollection(from: $from, to: $to) {
                    totalCommitContributions
                    totalIssueContributions
                    totalPullRequestContributions
                    totalPullRequestReviewContributions
                    contributionCalendar {
                        totalContributions
                        weeks {
                            contributionDays {
                                date
                                contributionCount
                                weekday
                            }
                        }
                    }
                }
            }
        }
        """
        
        variables = {
            "username": self.username,
            "from": from_date,
            "to": to_date,
        }
        
        headers = self._headers.copy()
        headers["Content-Type"] = "application/json"
        
        try:
            response = requests.post(
                GITHUB_GRAPHQL_URL,
                headers=headers,
                json={"query": query, "variables": variables},
                timeout=self.timeout,
            )
            
            if not response.ok:
                self._handle_api_error(response)
            
            data = response.json()
            
            # 检查GraphQL错误
            if "errors" in data:
                error_messages = [error.get("message", "") for error in data["errors"]]
                raise GitHubAPIError(f"GraphQL查询错误: {', '.join(error_messages)}")
            
            user_data = data.get("data", {}).get("user")
            if not user_data:
                raise GitHubNotFoundError(f"用户 '{self.username}' 不存在")
            
            contributions_collection = user_data.get("contributionsCollection", {})
            contribution_calendar = contributions_collection.get("contributionCalendar", {})
            
            # 提取总贡献数（提交次数）
            total_contributions = contribution_calendar.get("totalContributions", 0)
            
            # 按月份和周几统计
            contributions_by_month: Dict[int, int] = {i: 0 for i in range(1, 13)}
            contributions_by_weekday: Dict[int, int] = {i: 0 for i in range(7)}
            
            weeks = contribution_calendar.get("weeks", [])
            for week in weeks:
                days = week.get("contributionDays", [])
                for day in days:
                    date_str = day.get("date", "")
                    count = day.get("contributionCount", 0)
                    weekday = day.get("weekday", 0)  # 0=Sunday, 6=Saturday
                    
                    if date_str:
                        try:
                            date_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d")
                            month = date_obj.month
                            # 转换为Python的weekday格式（0=Monday, 6=Sunday）
                            python_weekday = (weekday + 1) % 7
                            contributions_by_month[month] += count
                            contributions_by_weekday[python_weekday] += count
                        except ValueError:
                            logger.warning(f"无法解析日期: {date_str}")
            
            logger.info(f"获取到 {year} 年的总贡献数: {total_contributions}")
            
            return {
                "total_contributions": total_contributions,
                "total_commit_contributions": contributions_collection.get(
                    "totalCommitContributions", 0
                ),
                "contributions_by_month": contributions_by_month,
                "contributions_by_weekday": contributions_by_weekday,
            }
            
        except requests.exceptions.Timeout as e:
            logger.error(f"请求超时: {e}")
            raise GitHubTimeoutError(f"请求GitHub GraphQL API超时: {e}") from e
        except requests.exceptions.RequestException as e:
            logger.error(f"获取贡献统计数据失败: {e}")
            if hasattr(e, "response") and e.response is not None:
                self._handle_api_error(e.response)
            raise GitHubAPIError(f"获取贡献统计数据失败: {e}") from e

