"""GitHub年度报告生成器主应用。

该模块是Flask Web应用的主入口，遵循Google Python Style Guide。
提供Web界面和API接口用于生成GitHub用户的年度报告。
"""
import logging

from flask import Flask, Response, render_template, jsonify, request

from config import Config
from exceptions import (
    GitHubAPIError,
    GitHubAuthenticationError,
    GitHubNotFoundError,
    GitHubRateLimitError,
    ReportGenerationError,
    ValidationError,
)
from github_client import GitHubClient
from report_generator import ReportGenerator

# 配置日志记录
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# 创建Flask应用
app = Flask(__name__)

# 初始化配置
config = Config()


@app.route("/")
def index() -> str:
    """首页路由。
    
    返回报告生成页面的HTML模板。
    
    Returns:
        渲染后的HTML页面。
    """
    return render_template("index.html")


@app.route("/generate_report")
def generate_report_route() -> Response:
    """生成报告API路由。
    
    从请求参数中获取GitHub用户名和可选的API令牌，生成年度报告。
    
    请求参数:
        username: GitHub用户名（必需）。
        token: GitHub API令牌（可选）。
    
    Returns:
        JSON响应，包含报告文本和图表数据。
        
        成功时:
        {
            "report": "报告文本（Markdown格式）",
            "charts": [图表配置列表]
        }
        
        失败时:
        {
            "report": "错误信息",
            "charts": []
        }
    """
    # 获取请求参数
    username = request.args.get("username")
    token = request.args.get("token")
    
    logger.info(
        f"收到报告生成请求，用户名为: {username}, "
        + f"令牌: {'已提供' if token else '未提供'}"
    )
    
    try:
        # 参数验证
        if not username or not username.strip():
            error_msg = "请提供有效的GitHub用户名"
            logger.warning(f"[参数验证失败] {error_msg}")
            return jsonify({"report": error_msg, "charts": []})
        
        # 清理用户名
        username = username.strip()
        
        # 如果没有提供令牌，使用默认令牌
        if not token:
            token = config.get_github_token()
        
        # 创建GitHub客户端和报告生成器
        github_client = GitHubClient(username=username, token=token)
        report_generator = ReportGenerator(github_client)
        
        # 生成报告
        logger.info(f"开始生成报告，用户名为: {username}")
        report, charts_data = report_generator.generate_report()
        
        # 验证结果
        if not report:
            report = "未能生成报告，请稍后再试"
            logger.warning("报告生成结果为空")
        
        logger.info(f"报告生成完成，图表数量: {len(charts_data)}")
        return jsonify({"report": report, "charts": charts_data})
        
    except ValidationError as e:
        logger.error(f"[参数验证错误] {e}")
        return jsonify({"report": f"参数错误: {str(e)}", "charts": []})
        
    except GitHubAuthenticationError as e:
        logger.error(f"[认证错误] {e}")
        return jsonify({"report": str(e), "charts": []})
        
    except GitHubNotFoundError as e:
        logger.error(f"[资源未找到] {e}")
        return jsonify({"report": str(e), "charts": []})
        
    except GitHubRateLimitError as e:
        logger.error(f"[速率限制] {e}")
        return jsonify({"report": str(e), "charts": []})
        
    except GitHubAPIError as e:
        logger.error(f"[API错误] {e}")
        return jsonify({"report": f"GitHub API错误: {str(e)}", "charts": []})
        
    except ReportGenerationError as e:
        logger.error(f"[报告生成错误] {e}")
        return jsonify({"report": str(e), "charts": []})
        
    except Exception as e:
        logger.error(f"[未捕获错误] 生成报告时发生错误: {e}", exc_info=True)
        return jsonify(
            {
                "report": f"生成报告时发生未预期的错误: {str(e)}",
                "charts": [],
            }
        )


if __name__ == "__main__":
    # 在生产环境中，应该移除debug=True
    # 并使用环境变量或配置文件来管理设置
    app.run(debug=True)
