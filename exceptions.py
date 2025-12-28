"""自定义异常类模块。

该模块定义了应用程序使用的自定义异常类，遵循Google Python Style Guide。
"""


class GitHubAPIError(Exception):
    """GitHub API请求异常基类。
    
    当GitHub API请求失败时抛出此异常。
    """
    pass


class GitHubAuthenticationError(GitHubAPIError):
    """GitHub API认证失败异常。
    
    当API令牌无效或认证失败时抛出此异常。
    """
    pass


class GitHubRateLimitError(GitHubAPIError):
    """GitHub API速率限制异常。
    
    当达到API速率限制时抛出此异常。
    """
    pass


class GitHubNotFoundError(GitHubAPIError):
    """GitHub资源未找到异常。
    
    当请求的GitHub用户或资源不存在时抛出此异常。
    """
    pass


class GitHubTimeoutError(GitHubAPIError):
    """GitHub API请求超时异常。
    
    当API请求超时时抛出此异常。
    """
    pass


class ReportGenerationError(Exception):
    """报告生成异常。
    
    当报告生成过程中发生错误时抛出此异常。
    """
    pass


class ValidationError(Exception):
    """参数验证异常。
    
    当输入参数无效时抛出此异常。
    """
    pass

